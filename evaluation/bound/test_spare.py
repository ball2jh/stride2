"""Rational checks for the one-tick bounds and the merge in SPARE.md."""

import unittest
from fractions import Fraction as Q

from bends import Leg, dot
from separate import AIR, JUMP, UNIT
from spare import (
    BONUS,
    CARRY,
    DRAG,
    HIGH,
    LAUNCH,
    LOW,
    RUN,
    STEADY,
    STRIDE,
    TAIL,
    G,
    R,
    corridor,
    intercept,
    refute,
)
from turns import FIRST, RISE, straight


class Diagonal(unittest.TestCase):
    def test_enclosures(self):
        self.assertLess(2 * LOW**2, STRIDE**2)
        self.assertGreater(2 * HIGH**2, STRIDE**2)
        self.assertTrue(0 < DRAG < 1)
        self.assertEqual(CARRY, 1 + Q(AIR[0], 1000) * Leg.from_ticks(FIRST).carry)
        self.assertEqual(LAUNCH, Leg.from_ticks(FIRST).carry + Leg.from_ticks(FIRST).drag * TAIL)
        self.assertLess(1 - (1 - G) * Leg.from_ticks(FIRST).carry, 0)
        a, b = intercept(FIRST)
        c, d = intercept([RUN] + FIRST)
        self.assertEqual(c, a + BONUS)
        self.assertTrue(0 < d < b)
        self.assertEqual(straight(RISE, STEADY)[1], STEADY)

        # Compare distances on the diagonal with the stated coordinate bounds.
        def below(x, y):
            return x * abs(x) < 2 * y * abs(y)

        self.assertTrue(below(-a, Q(".643") + R))
        self.assertTrue(below(c + d * DRAG**7, -Q(".265") - R))
        self.assertTrue(below(-STRIDE - a - b, -Q("1.34")))
        self.assertTrue(below(STRIDE + a + b, Q("1.35")))
        self.assertTrue(below(-STRIDE + b * (1 - DRAG), -Q("2.14")))
        self.assertTrue(below(STRIDE, Q("2.42")))
        # Error from the line alpha*i - 1.44, first with no run and then
        # with a full initial run (from the second checkpoint onwards).
        self.assertTrue(below(-a, Q("1.443")))
        self.assertTrue(below(a + b, -Q("1.071")))
        self.assertTrue(below(a + b * DRAG, -Q("1.346")))
        self.assertTrue(below(-c, Q("1.066")))
        self.assertTrue(below(c + d * DRAG, -Q(".992")))
        self.assertTrue(below(-STRIDE - c - d, R - 2))
        self.assertTrue(below(STRIDE + c + d, 2 + R))

    def test_state_counts(self):
        for horizon, states, length, upper in [
            (64, 6, 45, 17),
            (128, 11, 81, 106),
            (1024, 46, 379, 155),
            (2048, 88, 1295, 155),
            (4096, 100, 2009, 478),
            (65536, 260, 41456, 1109),
            (1000000, 810, 296871, 3957),
        ]:
            self.assertTrue(refute(states, length, horizon))
            self.assertEqual(len(corridor(horizon)), upper)
        self.assertFalse(refute(12, 81, 128))

    def test_all_paths(self):
        # Propagate all accepted and all required words. Paths ending at
        # the same state and integer position have identical extensions.
        horizon = 128
        graph = corridor(horizon)
        live = {(0, 0)}
        a, b = intercept(FIRST)
        c, d = intercept([RUN] + FIRST)
        power = 1
        for n in range(1, horizon + 1):
            needed = set()
            for x in range(int(n * LOW) - 3, int(n * HIGH) + 1):
                if 2 * (x + Q(".22")) ** 2 >= (n * STRIDE + a + b * power) ** 2 and (
                    x <= R or 2 * (x - R) ** 2 <= (n * STRIDE + a + b * power) ** 2
                ):
                    needed.add(x)
            for state, x in live:
                for step in (2, 3):
                    if x + step in needed:
                        self.assertIn(step, graph[state])
            live = {(y, x + step) for state, x in live for step, y in graph[state].items()}
            self.assertTrue(needed <= {x for _, x in live})
            for _, x in live:
                self.assertLessEqual(2 * (x - R) ** 2, (n * STRIDE + c + d * power) ** 2)
                self.assertGreaterEqual(2 * (x + R) ** 2, (n * STRIDE + c + d * power) ** 2)
            power *= DRAG


class Merge(unittest.TestCase):
    def test_separation(self):
        leg = Leg.from_ticks([JUMP] + [AIR] * 8)
        A, B = leg.carry, leg.drag
        H, Qair = sum(leg.here[1:]), sum(leg.following)
        radius, M = leg.here[0], sum(leg.here)
        self.assertEqual(leg.following[0], 0)
        self.assertGreater(min(leg.following[1:]), 0)
        self.assertGreater(
            len({h / q for h, q in zip(leg.here[1:], leg.following[1:], strict=True)}), 1
        )
        # |a x - b e|^2 with x and e unit, |x-e| <= .2.
        X, r = Q("1.05"), Q(".6")
        for a, b in [(X, r + H), (X * B, r - H - Qair + B * r)]:
            self.assertGreater(min(a, b), 0)
            self.assertLess((a - b) ** 2 + a * b / 25, radius**2)
        # Multiply all errors by (N-1)^2 to cover the widest boxes at N=2.
        error = Q(".007")
        self.assertLess(8 * Q(".01") ** 2, (A * error) ** 2)
        self.assertGreater(r * Q(".92") - error, M)
        self.assertGreater(2 * B * r * Q(".2") ** 2 / Q("1.01") ** 2, Q(".012"))
        self.assertGreater(B * (Q(".70") - M) / (1 + A * G), Q(".012"))
        self.assertLess((1 + B) * error, Q(".012"))
        speed = B * r + Qair
        self.assertGreater(speed * Q(".999"), Q(".24"))
        self.assertGreater(speed + M - error, Q(".70"))
        d3 = speed + M
        d4 = B * d3 + Qair + M
        self.assertLess(Q(".2") * (d3 + d4 + B * d4 + Qair), M)
        # All nominal headings lie within .04 radians of x.
        self.assertGreater(Q(".24") + Q(".999") * M, Q(".74"))
        self.assertGreater(B * Q(".74") + Q(".999") * Qair, Q(".24"))
        self.assertGreater(Q(".99") * Q(".74"), Q(".70"))
        self.assertGreater(B * Q(".70") + Q(".99") * Qair, Q(".24"))
        self.assertGreater(B * (Q(".70") - M) / (1 + A * G), Qair / 100)
        self.assertLess(straight([AIR] * 8)[1] / UNIT, Q(".15"))

    def test_four_jumps(self):
        ticks = [JUMP] + [AIR] * 8
        leg = Leg.from_ticks(ticks)
        A, B = leg.carry, leg.drag
        H, Qair = sum(leg.here[1:]), sum(leg.following)
        X, r, M = Q("1.05"), Q(".6"), sum(leg.here)
        for i in range(-16, 17):
            t = Q(i, 160)
            e = ((1 - t * t) / (1 + t * t), 2 * t / (1 + t * t))
            self.assertEqual(dot(e, e), 1)
            d3 = B * r + Qair + M
            d4 = B * d3 + Qair + M
            position = velocity = (0, 0)
            for length, east in [(-r, X), (r, 0), (d3, 0), (d4, 0)]:
                chord = (east + length * e[0], length * e[1])
                before = position
                for j, (drag, radius) in enumerate(ticks):
                    push = tuple(
                        radius * e[k] / UNIT if j else chord[k] - velocity[k] - H * e[k]
                        for k in range(2)
                    )
                    self.assertLessEqual(dot(push, push), Q(radius, UNIT) ** 2)
                    move = tuple(velocity[k] + push[k] for k in range(2))
                    position = tuple(position[k] + move[k] for k in range(2))
                    velocity = tuple(x * Q(drag, 1000) for x in move)
                for k in range(2):
                    self.assertEqual(position[k], before[k] + A * chord[k])
                    self.assertEqual(velocity[k], B * chord[k] + Qair * e[k])


if __name__ == "__main__":
    unittest.main()
