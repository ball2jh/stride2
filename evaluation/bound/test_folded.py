"""Local changes of axis, the crouched opening and its mirrored miss."""

import struct
import unittest
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

from contacts import UNIT, falls
from folded import RIM, advance, earliest, project, transitions

PLAN = Path("scratch/bazel-bin/evaluation/plan/plan")
EAST, SOUTH, STOP = (1, 0), (0, 1), (0, 0)


def elbow(n):
    points = [(2 * i, 0) for i in range(n + 1)]
    points.extend((2 * n, 2 * i) for i in range(1, n + 1))
    return points, [EAST] * n + [STOP] + [SOUTH] * n


def winding(directions):
    points = [(0, 0)]
    for i in range(128):
        dx, dz = directions[(i // 8) % len(directions)]
        x, z = points[-1]
        points.append((x + 2 * dx, z + 2 * dz))
    return points


def irregular(n, seed):
    rng = Random(seed)
    x = z = 0
    points = [(x, z)]
    for _ in range(n):
        x += rng.choice([1, 2, 2, 3])
        z += rng.choice([-1, 0, 1])
        points.append((x, z))
    return points


def layout(points):
    xs, zs = zip(*points)
    yield "start 0 0 0"
    for x, z in points[1:-1]:
        yield f"stone {x} 0 {z}"
    x, z = points[-1]
    yield f"goal {x} 0 {z}"
    yield f"fill {min(xs) - 2} 3 {min(zs) - 2} {max(xs) + 2} 3 {max(zs) + 2}"


def levels(n, seed, start, spacing=0, pattern="random"):
    """Two heights below a common roof, with the start translated to y = 0."""
    rng = Random(seed)
    x = z = lo = hi = 0
    y = start
    yield "start 0 0 0"
    for i in range(n):
        x += spacing or rng.choice([2, 3])
        z += rng.choice([-1, 0, 1])
        lo, hi = min(lo, z), max(hi, z)
        if pattern == "alternate":
            y = 1 - y
        elif pattern == "isolated":
            y = 0 if y else rng.choice([0, 1])
        elif pattern == "random":
            y = rng.choice([0, 1])
        elif pattern == "pairs":
            y = int(i % 3 != 1)
        else:
            raise ValueError(pattern)
        kind = "goal" if i == n - 1 else "stone"
        yield f"{kind} {x} {y - start} {z}"
    roof = 4 - start
    yield f"fill -2 {roof} {lo - 2} {x + 2} {roof} {hi + 2}"


class Folded(unittest.TestCase):
    def test_turn(self):
        points, axes = elbow(64)
        self.assertEqual(earliest(points, axes, 600), 548)
        # Putting the finish back beside spawn allows a shortcut,
        # regardless of the order in which the stones were given.
        points.append((0, 2))
        axes.append(EAST)
        self.assertLess(earliest(points, axes, 600), 10)
        with self.assertRaises(ValueError):
            project([(0, 0), (1, 0)], [EAST, SOUTH])

    def test_all_timings(self):
        for points, axes in (elbow(2), elbow(3), ([(0, 0), (3, 1)], [EAST] * 2)):
            spans, goal = project(points, axes)

            def cap(x, spans=spans):
                return max(min(x, b) for a, b in spans if a <= x)

            # All timing words, without dominance or binary search.
            pending = {0: [(0, 0)]}
            while True:
                t = min(pending)
                row = pending.pop(t)
                if max(row)[0] >= goal:
                    break
                for x, v in row:
                    for n in (1, 3, 6) if t else (1, 3):
                        d, last, w = advance(v, n)
                        y = cap(x + d - last) + last
                        if n == 1:
                            y = max(y, cap(x + d))
                        pending.setdefault(t + n, []).append((y, w))
            self.assertEqual(t, earliest(points, axes, t + 1))

    def test_opening(self):
        spans, goal = project([(0, 0), (3, 1)], [EAST, EAST])
        moves = transitions(spans)
        for require_launch in (False, True):
            words = [((), 0, 0)]
            possible = []
            for word, x, v in words:
                for n, y, w in moves(x, v, not word):
                    if sum(word) + n > 10:
                        continue
                    if require_launch and n == 6:
                        # Additional assumption for this opening only.
                        # The held move ends over the starting stone.
                        d, last, _ = advance(v, n)
                        before = min(x, RIM) + d - last
                        y = (before if before >= goal else min(before, RIM)) + last
                    words.append((word + (n,), y, w))
                    if y >= goal:
                        possible.append(word + (n,))
            expected = [(1, 3, 6)] if require_launch else [(1, 3, 6), (3, 1, 6)]
            self.assertEqual(possible, expected)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_mirror(self):
        points = [(0, 0), (3, 1)]
        self.assertEqual(earliest(points, [EAST, EAST], 11), 10)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "corner.course"
            path.write_text("\n".join(layout(points)) + "\n")

            def replay(keys):
                text = check_output([PLAN, path, "--replay", keys], text=True)
                return [row.split() for row in text.splitlines()]

            tail = ",wrj-84,war-39,war,war,war,war"
            good = replay("war-39,wrj-84,war-39,warc" + tail)
            bad = replay("war-51,wrj-96,war-51,warc" + tail)
        self.assertEqual(good[-1][10], "1")
        self.assertEqual(bad[-1][10], "0")
        for k in (1, 4, 7, 8, 11):
            self.assertEqual(good[3][k], bad[3][k])
        x, _, z, vx, _, vz = (
            struct.unpack("d", struct.pack("q", int(bits)))[0] for bits in bad[3][1:7]
        )
        self.assertLess(x - 0.5, 0.767670)
        self.assertLess((vx**2 + vz**2) ** 0.5, 0.225320)
        spans, goal = project(points, [EAST, EAST])
        moves = transitions(spans)
        words = [((), 767670, 225320)]
        possible = []
        for word, a, v in words:
            for n, b, w in moves(a, v, False):
                if sum(word) + n <= 6:
                    words.append((word + (n,), b, w))
                    if b >= goal:
                        possible.append(word + (n,))
        self.assertEqual(possible, [(6,)])
        # Even allowing every push to point along (0.90, 0.43),
        # the mirrored state falls short before the sixth move.
        self.assertLess(0.9 * vx + 0.43 * vz, 0.191600)
        d, last, _ = advance(191600, 6)
        needed = 0.9 * (3.5 - x) + 0.43 * (1.5 - z)
        self.assertGreater(needed * UNIT - 1.33 * RIM, d - last)

    def test_same_roof(self):
        for start in (0, 1):
            rise = 1 if start else 5
            for end in (0, 1):
                drop = 2 if end else 6
                self.assertEqual(falls(True, rise)[end - start], rise + drop)
        self.assertEqual(falls(False, 0)[-1], 5)

    def check_route(self, lines, ticks):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "row.course"
            path.write_text("\n".join(lines) + "\n")
            text = check_output(
                [PLAN, path, "--limit", "100000", "--horizon", str(ticks)],
                text=True,
            )
            row = next(s for s in text.splitlines() if s.startswith("route "))
            _, t, _, cost, _, word = row.split()
            self.assertLessEqual(int(t), ticks)
            self.assertLessEqual(int(cost), 100000)
            replay = check_output([PLAN, path, "--replay", word], text=True)
            wins = [
                i for i, s in enumerate(replay.splitlines(), 1) if s.split()[10] == "1"
            ]
            self.assertEqual(wins, [int(t)])

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_routes(self):
        for points, ticks in (
            ([(0, 0), (3, 1)], 10),
            (elbow(16)[0], 150),
            (winding([EAST, SOUTH, (-1, 0), SOUTH]), 510),
            (winding([EAST, SOUTH, EAST, (0, -1)]), 510),
            (irregular(128, 11), 720),
            (irregular(128, 30046), 650),
            (irregular(128, 30060), 695),
        ):
            with self.subTest(goal=points[-1]):
                self.check_route(layout(points), ticks)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_two_levels(self):
        # One standing jump per gap on this alternating row costs 128 * 7 = 896.
        self.check_route(levels(128, 0, 0, 2, "alternate"), 870)
        for start in (0, 1):
            with self.subTest(start=start):
                self.check_route(levels(128, 5, start), 1100)
