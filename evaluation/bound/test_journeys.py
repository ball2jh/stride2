"""Plan from shuffled blocks and replay one uninterrupted route per course.

Run python evaluation/bound/test_journeys.py 1000000 for a million blocks each.
"""

import sys
import unittest
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen, check_output
from tempfile import TemporaryDirectory
from time import perf_counter

from diamonds import diamond
from test_diamonds import lattice
from test_freepaths import generate
from test_roofs import PLAN, number


def forks(size):
    # DIAMONDS.md gives a lower bound of 162 per diamond up to 50,000 diamonds.
    n = (size + 29) // 30
    return sorted({p for i in range(n) for p in diamond(i)}), (40 * n, 0, 0), 162 * n


def wide(size):
    # Same time as n diamonds, but keep every branch that can rejoin
    # at the goal. Candidate landings now grow quadratically.
    n = 26  # first lattice over 4096 ticks
    while 14 * n * n + 16 * n + 1 < size:
        n += 1
    return sorted(lattice(n)), (40 * n, 0, 0), 162 * n


def crags(size):
    # Head north with alternate landings on climbs and drops of 1…7.
    stones = [(0, 0, 0)]
    n = 0
    while len(stones) < size:
        x, _, z = stones[-1]
        stones.extend((x + c, b, z - a) for a, b, c in generate(n)[1:])
        n += 1
    return stones, stones[-1], 568 * n


def folds(size):
    # Reverse the long axis every row. Most jumps make no progress
    # along the axis from start to goal.
    x = z = 0
    stones = [(x, 0, z)]
    while len(stones) < size:
        for dx, dz, n in ((3 if x else -3, 0, 32), (0, 3, 6)):
            for _ in range(n):
                x += dx
                z += dz
                stones.append((x, 0, z))
    return stones, stones[-1], 12 * (len(stones) - 1)


def write(file, stones, goal):
    Random(41).shuffle(stones)
    with file.open("w") as out:
        for p in stones:
            kind = "start" if p == (0, 0, 0) else "goal" if p == goal else "stone"
            print(kind, *p, file=out)


def journey(file, course, size, restart=None, delay=0):
    stones, goal, target = course(size)
    write(file, stones, goal)
    args = [PLAN, file]
    if restart:
        target -= int(restart[0])
        args.extend(["--from", b" ".join(restart[1:10] + restart[11:])])
    # The planner gets no hint about the expected time. Even a path
    # visiting every stone once fits at 21 ticks per jump.
    horizon, limit = 21 * len(stones), 128 * len(stones)
    route = file.with_suffix(".route")
    ticks = steps = paid = 0
    command = [*args, "--limit", str(limit), "--horizon", str(horizon)]
    start = perf_counter()
    with Popen(command, stdout=PIPE) as child:
        for line in child.stdout:
            if line.startswith(b"route "):
                _, n, _, at, _, word = line.split(b" ", 5)
                ticks, paid = int(n), int(at)
                assert word.count(b",") + 1 == ticks
                route.write_bytes(word)
            elif line.startswith(b"steps "):
                steps = int(line.split()[1])
        assert child.wait() == 0
    elapsed = perf_counter() - start
    assert ticks, (file, horizon, steps)
    assert 4096 < ticks <= target + delay <= horizon
    # Check the reference time on diamonds even above the proof horizon.
    if course in (forks, wide):
        assert ticks >= target
    assert ticks <= paid <= steps <= limit
    # A long route need not fit in argv, or its entire trace in memory.
    with Popen([*args, "--replay", f"@{route}"], stdout=PIPE) as child:
        seen = 0
        for seen, line in enumerate(child.stdout, 1):
            row = line.split()
            assert int(row[0]) == seen
            assert row[10] == (b"1" if seen == ticks else b"0"), (seen, line)
        assert child.wait() == 0 and seen == ticks
    x, y, z = map(number, row[1:4])
    a, b, c = goal
    assert row[7] == b"1" and y == b + 1
    assert max(abs(x - a - 0.5), abs(z - c - 0.5)) < 0.800001
    return len(stones), ticks, steps, elapsed


@unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
class Journeys(unittest.TestCase):
    def test_long_routes(self):
        with TemporaryDirectory() as folder:
            for course in (forks, wide, crags, folds):
                with self.subTest(course=course.__name__):
                    journey(Path(folder) / "long.course", course, 1200)

    def test_restart(self):
        # The center can land outside a stone (12), or move so far the
        # footprint no longer overlaps it (42). On the climb (4428)
        # two stones support the landing and the nearer one hides a rise.
        with TemporaryDirectory() as folder:
            path = Path(folder) / "restart.course"
            for course, ticks in ((forks, (12, 42)), (crags, (4428,))):
                journey(path, course, 1200)
                route = path.with_suffix(".route")
                trace = check_output([PLAN, path, "--replay", f"@{route}"]).splitlines()
                for tick in ticks:
                    with self.subTest(tick=tick):
                        row = trace[tick - 1].split()
                        self.assertEqual(row[7], b"1")
                        journey(path, course, 1200, row)

    def test_reverse(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "reverse.course"
            stones, goal, _ = forks(1200)
            write(path, stones, goal)
            # Sprint away from the course. We can turn on the stone,
            # brake at its corner, or jump back after passing the rim.
            for prefix, delay in (
                ("war135,war,war", 5),
                ("war90,war,war,war,war", 7),
                ("war135,war,war,war", 16),
                # X is now −.537. Undoing air drag locates the prior
                # footprint outside the stone. Ground drag gives −.281.
                ("war115,war,war,war,war", 17),
            ):
                with self.subTest(prefix=prefix):
                    trace = check_output([PLAN, path, "--replay", prefix])
                    row = trace.splitlines()[-1].split()
                    self.assertLess(number(row[1]), 0)
                    self.assertLess(number(row[4]), 0)
                    self.assertEqual(row[7], b"1")
                    journey(path, forks, 1200, row, delay=delay)

    def test_horizon(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "short.course"
            stones, goal, ticks = forks(1200)
            write(path, stones, goal)
            plan = [PLAN, path, "--limit", "100000", "--horizon"]
            self.assertIn(f"route {ticks} ".encode(), check_output([*plan, str(ticks)]))
            out = check_output([*plan, str(ticks - 1)])
            self.assertNotIn(b"route ", out)
            self.assertIn(b"upper unknown", out)


if __name__ == "__main__":
    size = max(1200, int(sys.argv[1])) if len(sys.argv) > 1 else 1200
    with TemporaryDirectory() as folder:
        for course in (forks, wide, crags, folds):
            path = Path(folder) / f"{course.__name__}.course"
            blocks, ticks, steps, seconds = journey(path, course, size)
            print(
                f"{course.__name__} {blocks} blocks {ticks} ticks "
                f"{steps} steps {seconds:.3f} s to plan and save",
                flush=True,
            )
