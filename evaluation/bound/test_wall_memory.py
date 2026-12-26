"""Each of 2**46 resting players on one stone has a private winning suffix.

The argument in FINDINGS.md uses translation by integer multiples of one
binary64 spacing. Check each translation on both parities with Stride.
"""

import unittest
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from test_retreat import carry
from test_roofs import PLAN, number, replay

COURSE = """start 0 0 0
stone 0 0 2
stone 1 1 2
stone 1 1 3
stone -1 1 1
goal -2 0 3
"""
OPEN = ["wrj0"] + ["wr"] * 3 + ["x"] * 16 + ["w-90", "w", "wc"]
RUN = ["w90", "w"] + ["war135"] * 5
HIT = ["w90", "w"] + ["x"] * 8 + ["w180"] + ["w"] * 3
JUMP = ["wrj45"] + ["wr"] * 11
U = 2**51  # spacings per block for 2 <= z < 4
R = 2**45  # encode -R through R-1
BASE = 6366358371988516  # after OPEN
EDGE = 7337314118031254  # last z where the first stride move fits
GOAL = 6079859695286605  # first z overlapping the goal
STRIDE = 87409893392618
PROBE = 93625068793628  # first move of FORWARD
FORWARD = ["wac45", "wc-150"]
BACK = ["wac-135", "wc-30"]

# Yaw offsets from east in 65536ths of a turn. Each row subtracts
# the displacement of two comparable two-move walks. Sort walks by
# displacement, then look for differences up to twice the current
# covered radius plus one. Opposite offsets subtract the same amount.
STEPS = [
    (1, (2081, -2216, -2061, 2185)),
    (3, (2523, -3332, -2402, 3141)),
    (8, (2099, -874, -2124, 912)),
    (31, (2151, -2264, -2191, 2326)),
    (163, (2487, -2565, -2205, 2129)),
    (825, (2421, -1915, -2253, 1658)),
    (4123, (2380, -2939, -2274, 2773)),
    (20616, (2656, -1286, -2593, 1191)),
    (103076, (2614, -1232, -2240, 667)),
    (515384, (2412, -1721, -2235, 1451)),
    (2576912, (2464, -1536, -2072, 940)),
    (12884568, (2431, -795, -2565, 997)),
    (64422790, (2224, -3047, -2198, 3006)),
    (322113544, (2270, -1919, -2081, 1629)),
    (1610568013, (2256, -2569, -2207, 2493)),
    (8052840169, (2252, -247, -2146, 88)),
    (40264200671, (2200, -1681, -2621, 2333)),
    (201321003215, (2548, -495, -2372, 262)),
    (1006605016215, (2675, -2386, -2389, 2109)),
    (5033025081190, (2018, -1764, -2423, 3211)),
    (25165120943849, (2680, -42, -2003, 3029)),
]


def walk(offsets, sign):
    return [f"wc{-90 + sign * i * 360 / 65536}" for i in offsets]


def shift(n):
    keys = []
    for size, offsets in reversed(STEPS):
        q = min(2, (2 * abs(n) + size) // (2 * size))
        if n < 0:
            q = -q
        keys += walk(offsets, 1 if q > 0 else -1) * abs(q)
        n -= q * size
    assert n == 0
    return keys + ["c"] * (8 * len(STEPS) - len(keys))


def prefix(i):
    return OPEN + shift(i) + ["x", "x0"]


def suffix(j):
    aim = shift(EDGE - BASE - 11 * STRIDE - j)
    retreat = shift(GOAL - EDGE + 14 * STRIDE)
    return (["wc-90"] + aim + FORWARD * 12 + BACK * 15 + retreat
            + ["x", "x", "wrj90"] + ["wr"] * 11)


def z(row):
    return int(number(row[3]) * U)


@unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
class WallMemory(unittest.TestCase):
    def test_translations(self):
        words = [(sign * n, walk(offsets, sign))
                 for n, offsets in STEPS for sign in [1, -1]]
        words += [(STRIDE, FORWARD), (-STRIDE, BACK)]
        keys = [k for _, word in words for k in word]
        radius = 0
        for size, _ in STEPS:
            self.assertLessEqual(size, 2 * radius + 1)
            radius += 2 * size
        self.assertLess(radius / U, 0.028)
        self.assertGreaterEqual(radius, abs(EDGE - BASE - 11 * STRIDE) + R)
        self.assertGreaterEqual(radius, abs(GOAL - EDGE + 14 * STRIDE))

        with TemporaryDirectory() as directory:
            path = Path(directory) / "wall.course"
            path.write_text(COURSE)
            for parity in (0, 1):
                start = OPEN + words[0][1] * parity
                rows = replay(path, ",".join(start + keys))[len(start) - 1:]
                self.assertEqual(z(rows[0]), BASE + parity)
                if parity == 0:
                    base = rows
                t = 0
                for size, word in words:
                    origin = z(rows[t])
                    for _ in word:
                        t += 1
                        row = rows[t]
                        self.assertEqual(row[1:3] + row[4:], base[t][1:3] + base[t][4:])
                        self.assertEqual(z(row), z(base[t]) + parity)
                        self.assertEqual(row[1:3], rows[0][1:3])
                        self.assertEqual(row[7:9], ["1", "0"])
                        self.assertEqual(number(row[4]), 0.0)
                        self.assertGreater(abs(z(row) - z(rows[t - 1])) / U, 0.00032)
                        self.assertLess(abs(z(row) - origin) / U, 0.042)
                    self.assertLess(abs(number(rows[t][6])), 0.003)
                    self.assertEqual(z(rows[t]) - origin, size)

    def test_common_optimum(self):
        # No jump can return to floor height in six ticks. Even
        # granting every run the full push falls short in X.
        distance = v = 0
        for _ in range(6):
            move = v + 130100
            distance += move + 1
            v = carry(move)
        self.assertLess(distance, 1399000)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "wall.course"
            path.write_text(COURSE)
            for i in (-R, R - 1):
                rows = replay(path, ",".join(prefix(i) + RUN))
                self.assertGreater(number(rows[-8][1]), 0.6999)
                self.assertTrue(all(z(r) == BASE + i and r[7] == "1" for r in rows[-8:]))
                self.assertEqual(rows[-1][10], "1")

    def test_one_bit_then_none(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "wall.course"
            path.write_text(COURSE)
            lo, hi = -R, R - 1
            ends = []
            for i in (lo, hi):
                word = prefix(i) + HIT
                trace = replay(path, ",".join(word + JUMP))
                before, impact = trace[len(word) - 2:len(word)]
                self.assertLess(number(before[1]), 0.28)
                self.assertTrue(2.38 < number(before[3]) < 2.42)
                self.assertLess(number(before[6]), -0.098)
                self.assertEqual(impact[9], "1" if i == lo else "0")
                self.assertEqual(trace[-1][10], impact[9])
                idle = replay(path, ",".join(word + ["x"]))[-1]
                ends.append((impact[:9] + impact[10:], idle))
            self.assertEqual(ends[0], ends[1])

    def test_private_endings(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "wall.course"
            path.write_text(COURSE)
            rest = None
            pairs = list(product((-R, -1, 0, 1, R - 1), repeat=2))
            rng = Random(16635)
            for _ in range(25):
                j = rng.randrange(-R + 1, R - 1)
                pairs.extend((i, j) for i in (j - 1, j, j + 1))
            for i, j in pairs:
                a, b = prefix(i), suffix(j)
                rows = replay(path, ",".join(a + b))
                self.assertEqual(len(rows), len(a) + len(b))
                contact = rows[len(a) - 1]
                self.assertEqual(z(contact), BASE + i)
                same = contact[:3] + contact[4:]
                if rest is None:
                    rest = same
                self.assertEqual(same, rest)
                # First move of the twelfth walk tests the edge.
                t = len(a) + 1 + 8 * len(STEPS) + 11 * len(FORWARD)
                self.assertEqual(z(rows[t - 1]), EDGE + i - j)
                loss = 0 if i <= j else PROBE
                self.assertEqual(z(rows[t]) - z(rows[t - 1]), PROBE - loss)
                self.assertEqual(z(rows[-13]), GOAL + i - j - loss)
                self.assertEqual([int(r[0]) for r in rows if r[10] == "1"],
                                 [len(rows)] if i == j else [])


if __name__ == "__main__":
    unittest.main()
