"""Independent forward checks of the small-reset and steering bounds."""

import unittest
from fractions import Fraction as Q
from math import acos, degrees
from random import Random

from separate import AIR, JUMP, RADIUS, UNIT
from steering import RESET, SCALE, analyze, budget, norm

# Final overlap is checked before the landing move.
CLIMB = (([JUMP] + [AIR] * 8) * 3)[:-1]


class Steering(unittest.TestCase):
    def test_force_three_launches(self):
        contacts = [(8, 2, 1), (17, 5, 0), (26, 9, 0)]
        result = budget(CLIMB, contacts, [(0, 33), (0, 0), (200, 0)])
        self.assertLess(result.reset, result.need)
        self.assertGreater(result.free, result.need)
        for tick, angle in [(1, 10.17), (10, 10.52), (19, 12.14)]:
            x, z, fraction = result.cone(tick)
            self.assertGreater(x, 0)
            self.assertEqual(z > 0, tick == 1)
            self.assertGreater(fraction, Q(97, 100))
            self.assertAlmostEqual(degrees(acos(fraction)), angle, places=2)

    def test_the_turn_needs_an_illegal_reset(self):
        contacts = [(8, 1, 2), (17, 2, 5), (26, 4, 2)]
        weights = [(0, 0), (0, 8), (1, -4)]
        # Grant one reset at arbitrary speed. The following rational pushes
        # then satisfy all three boxes, defeating every linear separation.
        for axis in (0, 1):
            p = v = 0
            leg = 0
            for i, (drag, push) in enumerate(CLIMB, 1):
                x, z = [(3, 9), (6, 8), (6, -8)][leg]
                self.assertLessEqual(x * x + z * z, 100)
                v += Q(push * (x, z)[axis], UNIT * 10)
                p += v
                v *= Q(drag, 1000)
                if i == 17:
                    self.assertGreater(v, RESET)
                    v = 0
                if i == contacts[leg][0]:
                    self.assertLess(abs(p - contacts[leg][axis + 1]), Q(RADIUS, UNIT))
                    leg += 1
        self.assertFalse(budget(CLIMB, contacts, weights, threshold=1).excluded)
        result = budget(CLIMB, contacts, weights)
        self.assertTrue(result.excluded)
        self.assertLess(result.free, Q(51, 2))
        self.assertLess(result.reset, Q(51, 2))
        self.assertTrue(analyze(CLIMB, contacts)[1].excluded)
        contacts[-1] = (26, 3, 2)
        self.assertFalse(analyze(CLIMB, contacts)[1].excluded)

    def test_a_small_reset_can_help(self):
        # In two air moves, push +0.002, reset 0.00182 and push fully
        # backwards. Place two box faces exactly at those two positions.
        edge = Q(RADIUS, UNIT)
        first = Q(2, 1000)
        last = first - Q(AIR[1], UNIT)
        contacts = [(1, first + edge, 0), (2, last - edge, 0)]
        result = budget([AIR, AIR], contacts, [(191, 0), (-100, 0)])
        self.assertLess(result.free, result.need)
        self.assertLessEqual(result.need, result.reset)
        self.assertFalse(result.excluded)
        self.assertIsNone(result.cone(2))

    def test_weak_early_prices(self):
        contacts = [(8, 1, 1), (17, 5, -1), (26, 9, -1)]
        first = budget(CLIMB, contacts, [(-10000, 2532), (0, -1906), (7078, 0)])
        self.assertLess(first.free, first.need)
        self.assertGreater(first.reset, first.need)
        self.assertIsNone(first.cone(1))
        self.assertTrue(analyze(CLIMB, contacts)[1].excluded)

    def test_short_flights_with_any_number_of_resets(self):
        # Enumerate physical states directly on a small control alphabet.
        rng = Random(109)
        for _ in range(8):
            steps = [(rng.choice([300, 910]), rng.choice([150, 310, 440])) for i in range(5)]
            weights = [(rng.randint(-4, 4), rng.randint(-4, 4)) for _ in steps]
            self.check_controls(steps, weights)

    def check_controls(self, steps, weights):
        contacts = [(i + 1, 0, 0) for i in range(len(steps))]
        result = budget(steps, contacts, weights)
        seen = set()

        def fly(i, x, z, vx, vz, score, resets):
            if i == len(steps):
                seen.add(min(resets, 2))
                self.assertLessEqual(score, result.reset if resets else result.free)
                return
            k, r = steps[i]
            a, b = weights[i]
            for dx, dz in [(0, 0), (3, 4), (-4, 3), (-3, -4), (4, -3)]:
                u = vx + Q(r * dx, 5 * UNIT)
                v = vz + Q(r * dz, 5 * UNIT)
                value = score + a * (x + u) + b * (z + v)
                du, dv = Q(k, 1000) * u, Q(k, 1000) * v
                fly(i + 1, x + u, z + v, du, dv, value, resets)
                if i + 1 < len(steps) and du * du + dv * dv <= RESET**2:
                    fly(i + 1, x + u, z + v, 0, 0, value, resets + 1)

        fly(0, 0, 0, 0, 0, 0, 0)
        self.assertEqual(seen, {0, 1, 2})

    def test_zero_prices_and_rounding(self):
        for x, z in [(0, 0), (3, 4), (Q(-2, 7), Q(1, 17)), (Q(1, SCALE**2), 0)]:
            upper = norm(x, z)
            self.assertGreaterEqual(upper**2, x * x + z * z)
            if upper:
                self.assertLess((upper - Q(1, SCALE)) ** 2, x * x + z * z)
        zero = budget([JUMP, AIR, AIR], [(3, 1, 1)], [(0, 0)])
        self.assertEqual(zero.reset, 0)
        self.assertIsNone(zero.cone(1))
        self.assertIsNone(budget([AIR], [], []).reset)
