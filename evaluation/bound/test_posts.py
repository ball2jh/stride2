"""Alternating jumps that cannot trade time for memory. See SPARE.md."""

import unittest
from fractions import Fraction as Q
from math import ceil, floor, isqrt

from bends import Leg
from separate import AIR, JUMP, UNIT
from spare import RUN
from turns import straight

UP = [AIR, JUMP] + [AIR] * 7
DOWN = [AIR, JUMP] + [AIR] * 12
PAIR = UP + DOWN
GRID = Q(1, 16)
R = Q(".33126")
SCALE = 10**15
LO = Q(isqrt(SCALE**2 // 2), SCALE)
HI = LO + Q(1, SCALE)


def flight(moves, v=0):
    x, v = straight(moves, v * UNIT)
    return x / UNIT, v / UNIT


X, W = flight(PAIR)
A, B = flight(PAIR, 1)
A, B = A - X, B - W
LOW = W / (1 - B)
RISE, HIGH = flight(UP, LOW)
DISTANCE, _ = flight(DOWN, HIGH)
DISTANCE += RISE


def opening(f):
    x, v = flight([(JUMP[0], JUMP[1] * f)] + UP[2:])
    reach = [x]
    for moves in [DOWN, UP, DOWN]:
        dx, v = flight(moves, v)
        x += dx
        reach.append(x)
    tail = A * (LOW - v) / (1 - B)
    return reach, v, tail, x - 2 * DISTANCE - tail


def above(x):
    return ceil(x / GRID) * GRID


def line(i):
    return LO * DISTANCE * i - Q("1.53")


def posts(length):
    """The middle low post is shared. Only two low posts ever change."""
    middle = length + 8
    end = middle + length
    row = [0, Q(20, 16), Q(71, 16), Q(108, 16), Q(165, 16)]
    for i in range(3, end + 1):
        for x in [line(i - 1) + LO * RISE, line(i)]:
            row.append(above(x + Q(".029") - R))
    row[-1] = above(line(end) + Q(".10"))
    span = GRID * floor((2 * R + LO * DISTANCE * length) / GRID)
    choices = []
    for i in range(9, middle):
        p = above(line(i) - R)
        phase = p + R - line(i)
        if phase < Q(".028"):
            choices.append((phase, i, p, p + span))
    return row, sorted(choices)


def witness(row, phase, easier):
    # Set the asymptotic intercept slightly behind the pin. Resolve each
    # full push into two equal rational components just inside the disc.
    a, b = (LO * opening(f)[-1] for f in [0, 1])
    f = (phase - Q("1.53001") - a) / (b - a)
    assert 0 < f < 1
    moves = {
        move: (move[0], floor(LO * SCALE * move[1] / UNIT)) for move in [JUMP, AIR]
    }
    x = v = 0
    for j, center in enumerate(row[1:], 1):
        leg = UP if j % 2 else DOWN
        for tick in leg[1:] if j == 1 else leg:
            k, push = moves[tick]
            if not x:
                push = floor(f * push)
            v += push
            x += v
            v = k * v // 1000
        # Truncating drag loses < 1 unit per tick at drag <= .91.
        # The actual position is in [x, x + 12 * elapsed ticks].
        assert (center - R) * SCALE <= x <= (center + R) * SCALE - 12 * 14 * j
        # All earlier tests can use the very same controls, with
        # the original test post restored to its ordinary position.
        if j in easier:
            assert (easier[j] - R) * SCALE <= x
            assert x + 12 * 14 * j <= (easier[j] + R) * SCALE
    x += v + moves[AIR][1]
    assert abs(x - row[-1] * SCALE) + 12 * 14 * len(row) < R * SCALE


class Posts(unittest.TestCase):
    def test_caps(self):
        self.assertTrue(2 * LO**2 < 1 < 2 * HI**2)
        self.assertTrue(0 < B < Q(".042"))
        self.assertEqual(flight(DOWN, HIGH)[1], LOW)
        self.assertTrue(Q(".288") < LOW < HIGH < Q(".301"))
        self.assertTrue(Q("5.910") < LO * DISTANCE < HI * DISTANCE < Q("5.911"))
        self.assertTrue(Q("2.363") < LO * RISE < HI * RISE < Q("2.364"))
        for v, moves in [(LOW, UP), (HIGH, DOWN)]:
            _, u = flight([AIR], v)
            run, w = flight([RUN], u)
            self.assertTrue(Q(".28") < u < Q(".30"))
            self.assertTrue(run < Q(".431") and w < Q(".235") < u)
            direct, _ = flight(moves, v)
            after, _ = flight(moves[1:], w)
            self.assertGreater(LO * (direct - run - after), Q(".092"))
            self.assertGreater(LO * (direct - flight(moves, Q(".25"))[0]), Q(".092"))
        for n in range(6):
            self.assertLess(flight([AIR] * n, Q(".235"))[1], Q(".25"))
        self.assertLess(flight([AIR] * 5, Q(".235"))[0], Q("1.4"))
        self.assertLess(flight(DOWN[1:], Q(".30"))[0], Q("4.8"))
        self.assertLess(2 * R / LO + Q(".431"), Q("1.4"))
        self.assertLess((Q("4.8") + Q("1.4")) * HI, Q("4.4375"))
        self.assertLess((Q("1.4") + Q("1.4")) * HI, 3)

        for n in (9, 12, 14):
            moves = [JUMP] + [AIR] * (n - 2)
            # For a returning jump, the launch can be behind the far
            # edge by at most one footprint width and one overhang.
            leg = Leg.from_ticks(moves)
            self.assertGreaterEqual(min(leg.following), 0)
            cap = leg.drag * Q("1.4") / leg.carry + sum(leg.following)
            self.assertLess(cap, Q(".19"))
            self.assertLess(flight(moves[1:])[1], Q(".19"))

    def test_opening(self):
        # The first launch interpolates between these two powers.
        # The launch has no preceding touchdown. All later pushes are full.
        for f in [Q(".89"), Q(".93")]:
            reach, v, tail, intercept = opening(f)
            row, _ = posts(102)
            for x, p in zip(reach, row[1:5], strict=True):
                self.assertLess(abs(x * LO - p), Q(".1"))
            if f == Q(".89"):
                self.assertLess(LO * intercept, Q("-1.54"))
            else:
                self.assertGreater(HI * intercept, Q("-1.50"))
            self.assertTrue(0 < HI * tail < Q(".003"))
            self.assertLess(HI * tail * B**7, Q("1e-11"))
            # At the next high post only the displacement from there
            # on to infinity is still missing.
            dx, _ = flight(UP, v)
            self.assertTrue(0 < HI * (tail + dx - RISE) < Q(".0009"))

    def test_crossings(self):
        for length, count in [(102, 47), (317, 143)]:
            row, choices = posts(length)
            self.assertEqual(len(choices), count)
            error = (HI - LO) * DISTANCE * len(row)
            self.assertLess(error, Q("1e-10"))
            _, _, pin, query = choices[0]
            gap = 2 * R + length * LO * DISTANCE - (query - pin)
            self.assertGreater(gap, Q(".00002"))
            self.assertLess(gap, Q(".00023"))
            # Enclose every row, including all mismatches. Check the
            # ordinary edges against the same line used at the pins.
            lo, hi = row.copy(), row.copy()
            for j in range(5, len(row) - 1):
                x = line(j // 2) + (LO * RISE if j % 2 else 0)
                self.assertTrue(Q(".029") <= row[j] + R - x < Q(".0915"))
            previous = None
            easier = {}
            for phase, i, pin, query in choices:
                self.assertGreaterEqual(i, 9)
                self.assertTrue(i < length + 8 < i + length)
                self.assertEqual(row[2 * i] - pin, GRID)
                self.assertLess(row[2 * (i + length)], query)
                self.assertEqual(pin + R, line(i) + phase)
                self.assertEqual(query - R, line(i + length) + phase - gap)
                if previous is not None:
                    # Even the stationary flight from the preceding
                    # pin falls short. Earlier phases are worse.
                    self.assertGreater(phase - previous - gap - error, Q(".00005"))
                previous = phase
                course = row.copy()
                course[2 * i] = pin
                easier[2 * (i + length)] = query
                witness(course, phase, easier)
                lo[2 * i] = pin
                hi[2 * (i + length)] = query
            for j in range(len(row) - 1):
                self.assertGreater(lo[j + 1] - hi[j], 3 if j % 2 else 1)
            for j in range(len(row) - 2):
                self.assertGreaterEqual(lo[j + 2] - hi[j], Q("4.4375"))


if __name__ == "__main__":
    unittest.main()
