"""Timing under changing ceilings, including a midair change of pose."""

import struct
import unittest
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

PLAN = Path("scratch/bazel-bin/evaluation/plan/plan")
DROP = Path(__file__).resolve().parents[1] / "challenges/jumps/ceiling/duck-on-descent.course"


def course(n, seed, roof, floor, orientation=0):
    def point(x, y, z):
        if orientation & 1:
            x = -x
        if orientation & 2:
            z = -z
        if orientation & 4:
            x, z = z, x
        return f"{x} {y} {z}"

    rng = Random(seed)
    x = y = z = lo = hi = 0
    points = [(x, y, z)]
    yield "start 0 0 0"
    for i in range(n):
        x += rng.choice([2, 3])
        z += rng.choice([-1, 0, 1])
        lo, hi = min(lo, z), max(hi, z)
        if floor == "walk":
            y += rng.choice([-1, 0, 1])
        elif floor == "wave":
            y += 1 if i % 16 < 8 else -1
        elif floor == "two":
            y = rng.choice([0, 1])
        elif floor != "flat":
            raise ValueError(floor)
        points.append((x, y, z))
        kind = "goal" if i == n - 1 else "stone"
        yield f"{kind} {point(x, y, z)}"

    for (x, y, _), (end, top, _) in zip(points, points[1:]):
        a, b, h = x, end - 1, y + 4
        if roof == "vary":
            h += rng.choice([0, 1])
        elif roof == "gap":
            if rng.choice([0, 1]):
                continue
        elif roof == "rib":
            a = b = rng.randrange(x, end)
        elif roof == "middle":
            a += 1
        elif roof == "low":
            if y >= top:
                h -= rng.choice([0, 1])
        elif roof == "cave":
            h += rng.choice([0, 1] if y < top else [-1, 0, 1])
        elif roof == "random":
            for j in range(x, end):
                if rng.choice([0, 1]):
                    yield f"fill {point(j, h, lo - 2)} {point(j, h, hi + 2)}"
            continue
        elif roof == "tight":
            h = max(y, top) + 3
        elif roof != "cap":
            raise ValueError(roof)
        yield f"fill {point(a, h, lo - 2)} {point(b, h, hi + 2)}"


def replay(path, word):
    trace = check_output([PLAN, path, "--replay", word], text=True)
    return [row.split() for row in trace.splitlines()]


def number(bits):
    return struct.unpack("d", struct.pack("q", int(bits)))[0]


@unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
class Roofs(unittest.TestCase):
    def test_descent(self):
        record = next(s for s in DROP.read_text().splitlines() if s.startswith("# best "))
        word = record.split()[3]
        early = replay(DROP, word)
        late = replay(DROP, word.replace("warc", "war", 1))
        self.assertEqual(early[7][1:7], late[7][1:7])
        self.assertEqual(early[8][2], late[8][2])
        self.assertEqual((early[8][9], late[8][9]), ("0", "1"))
        self.assertGreater(number(early[8][1]), 1.8)
        self.assertAlmostEqual(number(late[8][1]), 1.7)
        self.assertGreater(number(early[8][4]), 0.13)
        self.assertEqual(number(late[8][4]), 0.0)
        for trace in (early, late):
            self.assertEqual(trace[10][7], "1")
        self.assertEqual(early[-1][10], "1")
        self.assertFalse(any(row[10] == "1" for row in late))

    def test_schedule(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "row.course"
            for roof, floor, seed in (
                ("tight", "wave", 0),
                ("rib", "walk", 0),
                ("gap", "two", 0),
                ("cave", "walk", 0),
                ("gap", "wave", 107),  # Lower lip inside the opening.
                ("low", "wave", 100),  # A turn cancels almost all speed.
            ):
                with self.subTest(roof=roof, floor=floor, seed=seed):
                    row = course(128, seed, roof, floor, seed & 7)
                    path.write_text("\n".join(row) + "\n")
                    self.check_finish(path, 1600)
            self.check_finish(DROP, 21)

    def test_skip_two(self):
        # The original full schedule is too long for this horizon.
        for horizon in (78, 79):
            # One spare tick still isn't enough for the proposed run-up.
            trace = self.check_finish(DROP.with_name("skip-two.course"), horizon)
            landings = [number(row[1]) for row in trace if row[7] == "1"]
            for x in (5, 12):
                self.assertTrue(all(abs(p - (x + 0.5)) > 0.8 for p in landings))

    def test_land_and_drop(self):
        trace = self.check_finish(DROP.with_name("land-and-drop.course"), 64)
        # The old footprint catches x = 14. The new one has already
        # passed it, so the very next move can start the descent.
        self.assertTrue(any(
            before[7] == "0" and land[7] == "1" and after[7] == "0"
            and 13.7 < number(before[1]) < 15.3 < number(land[1])
            and number(land[2]) == 3.0 > number(after[2])
            for before, land, after in zip(trace, trace[1:], trace[2:])
        ))

    def test_shortcuts(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "row.course"
            for seed, roof, floor, target in (
                (205, "gap", "two", 1124),
                (201, "vary", "two", 1055),
                (404, "vary", "wave", 1205),  # Tight drop before the next run-off.
                (400, "cave", "two", 1163),  # Repair reaches the goal with no suffix.
                (500, "cave", "two", 1158),
            ):
                with self.subTest(seed=seed):
                    row = course(128, seed, roof, floor, seed & 7)
                    path.write_text("\n".join(row) + "\n")
                    # Keep the first finish and improve it on the same budget.
                    text = check_output([PLAN, path, "--limit", "100000"], text=True)
                    routes = [s.split() for s in text.splitlines() if s.startswith("route ")]
                    self.assertTrue(routes)
                    ticks = [int(r[1]) for r in routes]
                    self.assertEqual(ticks, sorted(set(ticks), reverse=True))
                    self.assertLessEqual(ticks[-1], target)
                    self.assertLessEqual(int(routes[-1][3]), 100000)
                    trace = replay(path, routes[-1][-1])
                    hits = [int(row[0]) for row in trace if row[10] == "1"]
                    self.assertEqual(hits, [ticks[-1]])

    def check_finish(self, path, horizon):
        text = check_output(
            [PLAN, path, "--limit", "100000", "--horizon", str(horizon)], text=True
        )
        route = next(line for line in text.splitlines() if line.startswith("route "))
        _, ticks, _, cost, _, word = route.split()
        self.assertLessEqual(int(cost), 100000)
        self.assertLessEqual(int(ticks), horizon)
        trace = replay(path, word)
        self.assertEqual([row[0] for row in trace if row[10] == "1"], [ticks])
        return trace
