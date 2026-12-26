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


def crossed(signs, both=False):
    """Four rises through a fork, then drop back to the starting height."""
    x = z = 0
    yield (x, 0, z)
    for sign in signs:
        yield (x + 2, 1, z)
        yield (x + 5, 2, z - 2)
        yield (x + 5, 2, z + 2)
        yield (x + 7, 3, z)
        for side in (-1, 1) if both else (sign,):
            yield (x + 9, 4, z + 4 * side)
        z += 4 * sign
        x += 13
        yield (x, 0, z)


def crossings(size):
    # A fourth rise asks for the opposite branch two jumps earlier.
    # See test_arrival_forks.py for the fixed-schedule calculation.
    rng = Random(303)
    n = (size + 5) // 6
    stones = list(crossed(rng.choice((-1, 1)) for _ in range(n)))
    return stones, stones[-1], 54 * n


def write(file, stones, goal):
    Random(41).shuffle(stones)
    with file.open("w") as out:
        for p in stones:
            kind = "start" if p == (0, 0, 0) else "goal" if p == goal else "stone"
            print(kind, *p, file=out)


def finish(plan, file, limit, horizon):
    args = [plan, file, "--limit", str(limit), "--horizon", str(horizon)]
    routes = [s for s in check_output(args).splitlines() if s.startswith(b"route ")]
    if not routes:
        return 0
    _, ticks, _, paid, _, word = routes[-1].split()
    assert int(ticks) <= int(paid) <= limit
    route = file.with_suffix(".route")
    route.write_bytes(word)
    trace = check_output([plan, file, "--replay", f"@{route}"]).splitlines()
    assert len(trace) == int(ticks) and trace[-1].split()[10] == b"1"
    return int(ticks)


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
            for course in (forks, wide, crags, folds, crossings):
                with self.subTest(course=course.__name__):
                    journey(Path(folder) / "long.course", course, 1200)

    def test_corners(self):
        # A direct (3,3) jump can cut each of 63 corners, even those
        # where the old heading would have left too little momentum.
        with TemporaryDirectory() as folder:
            path = Path(folder) / "corners.course"
            blocks, ticks, _, _ = journey(path, folds, 1200)
            self.assertLessEqual(ticks, 12 * (blocks - 1 - 63))

    def test_sustained_skips(self):
        # Two (2,1) legs make a (4,2) jump. Repeating this at every
        # opportunity exhausts the available landing width. Interleave
        # slightly shorter jumps too, which don't fully recover it.
        for offsets in [(1,), (1, 1, 0, 1), (0,)]:

            def course(n, offsets=offsets):
                stones = [(0, 0, 0)]
                for i in range(n + 8):
                    x, _, z = stones[-1]
                    if 4 <= i < n + 4:
                        stones.append((x + 2, 0, z + offsets[(i - 4) % len(offsets)]))
                    else:
                        stones.append((x + 3, 0, z))
                # Require at least one skip for every three interior gaps.
                return stones, stones[-1], 12 * (n + 8 - n // 3)

            with self.subTest(offsets=offsets), TemporaryDirectory() as folder:
                journey(Path(folder) / "skips.course", course, 1000)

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
        for course in (forks, wide, crags, folds, crossings):
            path = Path(folder) / f"{course.__name__}.course"
            blocks, ticks, steps, seconds = journey(path, course, size)
            print(
                f"{course.__name__} {blocks} blocks {ticks} ticks "
                f"{steps} steps {seconds:.3f} s to plan and save",
                flush=True,
            )
