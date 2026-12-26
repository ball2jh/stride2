"""A one-tick winning set on one cube needs at least 11,801 convex pieces.

All the test points, including the losing points on the chords, are
reachable from spawn at the same tick. See STAIRCASE.md.
"""

import struct
import unittest
from bisect import bisect_left
from itertools import pairwise
from math import ceil, sin
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from test_roofs import PLAN, number, replay

COURSE = "start 0 0 0\ngoal 1 0 1\n"
TURN = 360 / 65536
OPEN = ["c"] + ["wc-45", "wc", "wc135"] * 2
U = 2**52
BASE = 2699349400253118  # in units of 2^-52 after OPEN
# Subtract two three-step walks with nearly equal displacement.
# The i-th difference, after reflection, advances exactly 5**i units.
FINE = [
    ((-99, 712, -919), (-257, -292, 926)),
    ((400, -427, -78), (-367, 681, -376)),
    ((150, -209, 46), (-734, 346, 818)),
    ((-320, 133, 384), (-167, 206, -11)),
    ((717, -389, -721), (340, -742, 519)),
    ((-489, -406, 1534), (105, -46, -123)),
    ((77, -76, -25), (598, -568, -225)),
    ((-129, -712, 1341), (-493, 652, -99)),
    ((506, 149, -1166), (-184, 335, -179)),
    ((-265, 576, -402), (250, 359, -1018)),
    ((228, -86, -288), (714, -615, -366)),
    ((196, 219, -701), (-379, 334, 182)),
    ((-92, -252, 559), (-706, 599, 375)),
    ((-105, 200, -116), (57, 523, -915)),
    ((170, -639, 674), (606, -724, 1)),
]
STEPS = [(5**i, pair) for i, pair in enumerate(FINE)] + [
    (29713429168, ((3, 3, -9),)),
    (127656339896, ((1, 4, -3),)),
    (485451711352, ((8, 8, -8),)),
    (1941804045463, ((32, 32, -32),)),
    (7767033448428, ((128, 128, -128),)),
    (31056438854642, ((512, 512, -512),)),
    (123478656302953, ((2048, 2048, -2048),)),
]
RADIUS = 2 * sum(d for d, _ in STEPS)


def stroke(walks, sign, axis):
    """Reflect the long excursion, keeping the tiny displacement."""
    for a, b, c in walks:
        for i in (a, b, 32768 - c, 32768 - a, 32768 - b, c):
            yaw = -sign * i if axis == 0 else sign * i - 16384
            yield f"wc{yaw * TURN}"
        sign = -sign


def prefix(point):
    keys = OPEN.copy()
    for axis, target in enumerate(point):
        n = target - BASE
        for size, walks in reversed(STEPS):
            q = min(2, (2 * abs(n) + size) // (2 * size))
            sign = 1 if n >= 0 else -1
            keys += list(stroke(walks, sign, axis)) * q
            keys += ["c"] * (6 * len(walks) * (2 - q))
            n -= sign * q * size
        assert n == 0
    return keys + ["x"]


def single(x):
    return struct.unpack("f", struct.pack("f", x))[0]


SCALE = 10430.378350470453
SINE = [single(sin(i / SCALE)) if i % 32768 else 0.0 for i in range(65536)]
PUSH = 0.1300000101327896 * 0.7071067094802856
EDGE = 1 - 0.30000001192092896 + 1e-7
PAD = 1e-14
DIV = 65536


def diagonal(k):
    d = PUSH * SINE[k]
    s = PUSH * SINE[(k + 16384) % 65536]
    return s - d, s + d


def point(k):
    """Round both starting coordinates up, leaving room for exact chords."""
    return tuple(ceil((EDGE + PAD - v) * (U // DIV)) * DIV for v in diagonal(k))


def covers(p, v):
    return (p + v) + 0.30000001192092896 - 1e-7 >= 1.0


def solve(x, z):
    """Exact from rest anywhere on [.526, .673] squared on COURSE."""
    angles = range(-6100, 6101)
    i = bisect_left(angles, True, key=lambda k: covers(z, diagonal(k)[1]))
    if i < len(angles) and covers(x, diagonal(angles[i])[0]):
        return [f"war{angles[i] * TURN}"]
    return ["war0", "war"]


class Staircase(unittest.TestCase):
    def test_quarter_turn(self):
        # Check the only binary32 radians that can straddle a rounding
        # boundary when adding a quarter turn. See STAIRCASE.md.
        for e in range(14, 40):
            for m in range(max(0, 2**e - 16385), 2**e + 1):
                x = single((m + 0.5) / SCALE) * SCALE
                self.assertEqual(int(x + 0.5) + 16384, int(x + 16384 + 0.5))
        for e in range(40, 64):
            x = single(2**e / SCALE) * SCALE
            self.assertGreater(abs(x - 2**e), 16385)

    def test_front(self):
        for k in range(65536):
            self.assertEqual(SINE[k], -SINE[-k])
            self.assertEqual(SINE[k], -SINE[k - 32768])
            self.assertLessEqual(
                SINE[k] ** 2 + SINE[(k + 16384) % 65536] ** 2, 1.0000001
            )
            if 6100 < k < 65536 - 6100:
                self.assertLess(min(diagonal(k)), 0.026)
        for k in range(-6100, 6101):
            index = abs(single(single(k * TURN) * single(0.017453292))) * SCALE
            self.assertEqual(int(index + 0.5), abs(k))
        for k in range(-6100, 6100):
            x, z = diagonal(k)
            a, b = diagonal(k + 1)
            self.assertTrue(x > a and z < b)
            self.assertGreater(a * a + z * z, 0.129**2)
        x, z = diagonal(-6100)
        self.assertTrue(x > 0.127 and z < 0.026)
        self.assertGreater(0.127**2 + 0.026**2, 0.129**2)
        self.assertGreater(PUSH * (2 + 0.546000063419342), 0.23)

    def test_separation(self):
        angles = list(range(-5900, 5901))
        points = [point(k) for k in angles]
        self.assertEqual(len(points), 11801)
        for k, (a, b) in zip(angles, points, strict=True):
            self.assertEqual(solve(a / U, b / U), [f"war{k * TURN}"])
            self.assertLessEqual(max(abs(a - BASE), abs(b - BASE)), RADIUS)
            self.assertEqual((a % DIV, b % DIV), (0, 0))
        for (a, b), (c, d) in pairwise(points):
            self.assertLess(a, c)
            self.assertGreater(b, d)
            # Easier than any chord from here to a later point at 1/DIV.
            x = (a + (points[-1][0] - a) // DIV) / U
            z = (b + (d - b) // DIV) / U
            self.assertEqual(len(solve(x, z)), 2)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_strokes(self):
        radius = 0
        words = []
        for size, walks in STEPS:
            self.assertLessEqual(size, 2 * radius + 1)
            radius += 2 * size
            for axis in range(2):
                for sign in (1, -1):
                    words.append((axis, sign * size, list(stroke(walks, sign, axis))))
        self.assertTrue(0.526 < (BASE - radius) / U < (BASE + radius) / U < 0.673)
        self.assertGreater((2 * radius + 1) ** 2, 2**98)
        word = ",".join(["c"] + [key for _, _, keys in words for key in keys])
        with TemporaryDirectory() as directory:
            path = Path(directory) / "corner.course"
            path.write_text(COURSE)
            opening = replay(path, ",".join(OPEN))[-1]
            self.assertEqual(
                tuple(number(opening[i]) * U for i in (1, 3)), (BASE, BASE)
            )
            self.assertLess(number(opening[4]) ** 2 + number(opening[6]) ** 2, 0.003**2)
            for parity in (0, 1):
                p = BASE / U + parity / (2 * U)
                motion = (p, 1.0, p, 0.0, -0.0784000015258789, 0.0)
                bits = [str(struct.unpack("q", struct.pack("d", v))[0]) for v in motion]
                start = " ".join(bits + ["1", "0", "0"])
                trace = check_output(
                    [PLAN, path, "--from", start, "--replay", word], text=True
                )
                rows = [row.split() for row in trace.splitlines()]
                if parity == 0:
                    base = rows
                t = 0
                for axis, delta, keys in words:
                    origin = [number(rows[t][i]) for i in (1, 3)]
                    for _ in keys:
                        t += 1
                        r = rows[t]
                        self.assertEqual(r[4:], base[t][4:])
                        self.assertEqual(r[7:11], ["1", "0", "0", "0"])
                        a, b = [number(r[i]) for i in (1, 3)]
                        for i in (1, 3):
                            self.assertEqual(int(r[i]), int(base[t][i]) + parity)
                        m, n = a - origin[0], b - origin[1]
                        if axis:
                            m, n = n, m
                        self.assertTrue(-0.006 < n < 0.076)
                        self.assertTrue(
                            min(0, delta / U) - 0.01 < m < max(0, delta / U) + 0.01
                        )
                    self.assertEqual((m * U, n), (delta, 0))
                    self.assertLess(number(r[4]) ** 2 + number(r[6]) ** 2, 0.003**2)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_finishes(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "corner.course"
            path.write_text(COURSE)
            for k in (-5900, -3461, -12, 0, 12, 3931, 5900):
                p = point(k)
                q = point(k + 1 if k < 5900 else k - 1)
                near = tuple(a + (b - a) // DIV for a, b in zip(p, q, strict=True))
                for target, wins in ((p, [896]), (near, [])):
                    keys = prefix(target)
                    rows = replay(path, ",".join(keys + [f"war{k * TURN}"]))
                    self.assertEqual(len(keys), 896)
                    self.assertEqual(
                        tuple(number(rows[-2][i]) * U for i in (1, 3)), target
                    )
                    self.assertEqual(
                        [i for i, r in enumerate(rows) if r[10] == "1"], wins
                    )
                    if not wins:
                        route = solve(*(v / U for v in target))
                        rows = replay(path, ",".join(keys + route))
                        self.assertEqual(
                            [i for i, r in enumerate(rows) if r[10] == "1"], [897]
                        )


if __name__ == "__main__":
    unittest.main()
