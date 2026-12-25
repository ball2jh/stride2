"""Exact checks of the free-flight construction. Run with test_separate.py."""

import unittest
from fractions import Fraction as Q
from itertools import product
from random import Random

from bends import Leg, bends, choose, dot, radii, stitch
from separate import AIR, JUMP, UNIT

FIRST = [JUMP] + [AIR] * 7
RISE = [AIR] + FIRST


def fly(segments, inputs, start, speed):
    """Direct tick recurrence, including the final drag of each segment."""
    positions = [start]
    for ticks, controls in zip(segments, inputs, strict=True):
        for (k, r), u in zip(ticks, controls, strict=True):
            speed += Q(r, UNIT) * u
            start += speed
            speed *= Q(k, 1000)
        positions.append(start)
    return positions


def gain(leg):
    return 1 / max(map(abs, leg.isolate()))


class Bends(unittest.TestCase):
    def test_impulses_and_resets(self):
        segments = [FIRST, [AIR], RISE, [JUMP, (0, 2600), AIR], RISE]
        legs = list(map(Leg.from_ticks, segments))
        inputs = [[0] * len(s) for s in segments]
        for i, leg in enumerate(legs):
            self.assertEqual(dot(leg.isolate(), leg.here), 1)
            self.assertEqual(dot(leg.isolate(), leg.following), 0)
            for j in range(len(inputs[i])):
                inputs[i][j] = 1
                places = fly(segments, inputs, 7, Q(-1, 3))
                expected = [0] * len(legs)
                expected[i] = leg.here[j]
                if i + 1 < len(legs):
                    expected[i + 1] = leg.following[j]
                self.assertEqual(bends(legs, places, Q(-1, 3)), expected)
                inputs[i][j] = 0

    def test_best_isolated_push(self):
        # For any price p the zero q sum lets us replace h by h - p q.
        # A matching price certifies the greedy solution against all controls.
        rng = Random(145)
        for n in range(1, 17):
            for _ in range(4):
                ticks = [(rng.randint(0, 1000), rng.randint(1, UNIT)) for _ in range(n)]
                leg = Leg.from_ticks(ticks)
                pairs = list(zip(leg.here, leg.following, strict=True))
                prices = [0] + [h / q for h, q in pairs if q]
                upper = min(sum(abs(h - p * q) for h, q in pairs) for p in prices)
                self.assertEqual(gain(leg), upper)

    def test_choice_and_reconstruction(self):
        rng = Random(533)
        segments = [FIRST] + [RISE] * 5
        legs = list(map(Leg.from_ticks, segments))
        bounds = list(radii(legs))
        choices = [[(2 * i, rng.randint(-3, 3)) for _ in range(3)] for i in range(1, 7)]
        start, speed = (0, 0), (Q(1, 10), 0)

        def demands(path):
            return [bends(legs, p, v) for p, v in zip(zip(*path), speed, strict=True)]

        def cost(path):
            return max(
                (x * x + z * z) / r**2 for x, z, r in zip(*demands(path), bounds, strict=True)
            )

        score, path = choose(legs, start, speed, choices)
        self.assertEqual(score, min(cost([start, *p]) for p in product(*choices)))
        self.assertEqual(score, cost(path))
        inputs = []
        for targets, points, v in zip(demands(path), zip(*path), speed, strict=True):
            axis = [[z * s for s in leg.isolate()] for leg, z in zip(legs, targets, strict=True)]
            self.assertEqual(fly(segments, axis, points[0], v), list(points))
            inputs.append(axis)
        factor = max(r / gain(leg) for r, leg in zip(bounds, legs, strict=True))
        self.assertLess(factor, Q(1471, 1000))
        for xs, zs in zip(*inputs, strict=True):
            for x, z in zip(xs, zs, strict=True):
                self.assertLessEqual(x * x + z * z, factor**2 * score)

    def test_alternating(self):
        # Unit single-bend demand. Price consecutive bends +1,-1,+1,...
        # Each internal push can earn at most |here - following|.
        leg = Leg.from_ticks(RISE)
        here = sum(leg.here)
        radius = here + sum(leg.following)
        price = sum(abs(a - b) for a, b in zip(leg.here, leg.following, strict=True))
        self.assertLessEqual(gain(leg), price)
        self.assertLess((price - gain(leg)) / radius, Q(2, 10**6))
        n = 1000
        self.assertGreater((n - 1) * radius + here, Q(147, 100) * ((n - 1) * price + here))

    def test_round_residual_speeds(self):
        segments = [FIRST] + [RISE, [AIR], RISE] * 20
        legs = list(map(Leg.from_ticks, segments))
        rng = Random(9)
        original = [[Q(rng.randint(-100, 100), 100) for _ in s] for s in segments]
        rounded = []
        incoming = 0
        for leg, radius, u in zip(legs, radii(legs), original, strict=True):
            scale = sum(leg.following)
            c = dot(leg.following, u) / scale if scale else 0
            error = Q(round(16 * c), 16) - c
            change = leg.adjust(incoming, error)
            self.assertLessEqual(max(map(abs, change)), (1 + radius / gain(leg)) / 32)
            rounded.append([a + b for a, b in zip(u, change, strict=True)])
            incoming = scale * error
            self.assertEqual(dot(leg.following, rounded[-1]), scale * (c + error))
        self.assertEqual(fly(segments, rounded, 0, 0), fly(segments, original, 0, 0))

    def test_join_different_local_witnesses(self):
        segments = [FIRST, RISE, [AIR], RISE, FIRST]
        legs = list(map(Leg.from_ticks, segments))
        rng = Random(32)
        targets = [Q((-1) ** i, 100) for i in range(len(legs))]
        factor = max(r / gain(leg) for r, leg in zip(radii(legs), legs, strict=True))
        for k in [1, 2, 3, 5, 8]:
            peak = 0

            def solve(lo, hi):
                nonlocal peak
                previous = 0
                window = {}
                for i in range(max(0, lo - 1), hi):
                    leg = legs[i]
                    u = [Q(rng.randint(-9, 9), 10) for _ in leg.here]
                    if i >= lo:
                        # First push affects only this bend.
                        u[0] += (targets[i] - previous - dot(leg.here, u)) / leg.here[0]
                    previous = dot(leg.following, u)
                    peak = max(peak, *map(abs, u))
                    window[i] = u
                return window

            controls = stitch(legs, targets, k, solve)
            self.assertEqual(bends(legs, fly(segments, controls, 0, 0)), targets)
            self.assertLessEqual(
                max(abs(u) for s in controls for u in s), peak * (1 + (factor - 1) / k)
            )
