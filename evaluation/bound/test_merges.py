"""Integer diagonal staircases needing memory even at a known block and time.

See FINDINGS.md. Each of 24 interchangeable sections is a rational
trajectory. At a common block, each pair has an impossible cross-splice.
"""

import unittest
from fractions import Fraction as Q
from math import floor, isqrt

from turns import FIRST, RADIUS, RISE, UNIT, straight

R = Q(RADIUS, UNIT)
CHOICES = 24
JOIN = 46
TAIL = 23
SCALE = 10**12
DOWN = Q(isqrt(SCALE**2 // 2), SCALE)
UP = DOWN + Q(1, SCALE)
B, V = straight(RISE)
A, K = straight(RISE, 1)
A, K = A - B, K - V
B, V = B / UNIT, V / UNIT
SPEED = V / (1 - K)
DISTANCE = B + A * SPEED
U = 2 * SPEED / DISTANCE
ALPHA = DOWN * DISTANCE
MEET = int(ALPHA * JOIN) - 3
END = MEET + int(ALPHA * TAIL) + 35


def flight(x, v, control, steps=RISE):
    """One coordinate. Use equal pushes on both axes and no resets."""
    assert 0 <= control <= 1
    for k, radius in steps:
        push = control * DOWN * radius / UNIT
        assert 2 * push**2 <= Q(radius, UNIT) ** 2
        v += push
        x += v
        v *= Q(k, 1000)
        assert 2 * v**2 > Q(3, 1000) ** 2
    return x, v


def stretch(start, n, goal, full_steps=0):
    """Fit n equal controls, then go full power or restore cruise speed."""

    # The displacement is affine in the common throttle. Extrapolate
    # from two values, then check every push in the actual flight.
    def endpoint(f):
        x, v = start
        for _ in range(n):
            x, v = x + A * v + B * DOWN * f, K * v + V * DOWN * f
        if not full_steps:
            return x + A * v + B * (U - K * v) / V
        for _ in range(full_steps):
            x, v = x + A * v + B * DOWN, K * v + V * DOWN
        return x

    x, v = start
    offset = endpoint(0)
    control = (goal - offset) / (endpoint(1) - offset)
    path = []
    for _ in range(n):
        x, v = flight(x, v, control)
        path.append(x)
    if full_steps:
        for _ in range(full_steps):
            x, v = flight(x, v, 1)
            path.append(x)
    else:
        x, v = flight(x, v, (U - K * v) / (V * DOWN))
        path.append(x)
        assert v == U
    assert x == goal
    return path, v


def centers(start, end, xs):
    """Nearest integer, clamped to reach both prescribed endpoints."""
    row = []
    for j, x in enumerate(xs, 1):
        left = len(xs) - j
        low = max(start + 2 * j, end - 3 * left)
        high = min(start + 3 * j, end - 2 * left)
        row.append(min(high, max(low, floor(x + Q(1, 2)))))
    return row


def check(start, row, xs):
    for center, x in zip(row, xs, strict=True):
        assert center - start in (2, 3) and abs(center - x) <= R
        start = center


def far(t):
    return 3 if t == 1 else int(2 * R + t * ALPHA)


def section(age):
    pin = JOIN - age
    b = MEET - far(age)
    xs, v = stretch((0, U), 16, b + R, pin - 16)
    row = centers(0, b, xs)
    x = xs[-1]
    for t in range(1, age + TAIL + 1):
        x, v = flight(x, v, 1)
        xs.append(x)
        row.append(b + far(t))
    tail, _ = stretch((x, v), 15, END)
    row += centers(row[-1], END, tail)
    check(0, row, xs + tail)
    assert row[pin - 1] == b and row[JOIN - 1] == MEET and row[-1] == END
    return row


class Merges(unittest.TestCase):
    def test_common_start(self):
        self.assertLess(2 * DOWN**2, 1)
        self.assertGreater(2 * UP**2, 1)
        self.assertTrue(0 < K < 1 and SPEED < 1)
        first = flight(0, 0, 1, FIRST)
        xs, _ = stretch(first, 3, 10)
        check(0, [2, 4, 6, 8, 10], [first[0], *xs])

    def test_one_extra_move(self):
        paths = {i: section(i) for i in range(2, CHOICES + 2)}
        # Two sections suffice. All pairs of intact versions have the
        # same two meetings and the same finish, including exit speed.
        self.assertEqual(len(paths), 24)
        self.assertEqual(len({tuple(row[:JOIN]) for row in paths.values()}), 24)
        for row in paths.values():
            self.assertEqual((5 + JOIN, 10 + row[JOIN - 1]), (51, 118))
            self.assertEqual((5 + len(row) + JOIN, 10 + row[-1] + MEET), (136, 316))
            self.assertEqual((5 + 2 * len(row), 10 + 2 * row[-1]), (175, 406))

        # If prefix i followed by tail j is impossible, a state that can
        # receive both prefixes cannot protect j. Check every pair.
        bad = set()
        for i, row in paths.items():
            # Even if entry speed was as high as 1, at the pin its
            # excess over steady speed is at most K**pin.
            pin = JOIN - i
            drift = A * K**pin / (1 - K)
            b = row[pin - 1]
            for j, other in paths.items():
                if i == j:
                    continue
                k = next(t for t in range(JOIN, JOIN + TAIL) if row[t] != other[t])
                if other[k] > row[k]:
                    cap = b + 2 * R + (k + 1 - pin) * UP * DISTANCE + drift
                    if cap < other[k]:
                        bad.add((i, j))
        for i in paths:
            for j in paths:
                if i < j:
                    self.assertTrue((i, j) in bad or (j, i) in bad, (i, j))


if __name__ == "__main__":
    unittest.main()
