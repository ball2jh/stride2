"""Checks of the landing-circle construction. Run with test_bends.py."""

from cmath import rect
from math import pi, tau
from random import Random
import unittest

from arrivals import Arrival, Jump, arc, compose, cover, cross
from separate import AIR, JUMP, UNIT


class Circles(unittest.TestCase):
    def test_coverage(self):
        # Distinct histories, possibly with gaps between their arcs. A
        # representative can come from a different history on the same edge.
        rng = Random(916)
        for ticks in (9, 12, 14):
            j = Jump.from_ticks([JUMP] + [AIR] * (ticks - 1))
            for _ in range(20):
                parents = [
                    Arrival(0j, rect(rng.random() / 4, rng.random() * tau)) for _ in range(6)
                ]
                target = rect(rng.random() * 4, rng.random() * tau)
                n = j.sectors(j.launch, 0.01)
                kept = list(cross(j, parents, target, n))
                self.assertLessEqual(len(kept), 2 * n)
                d = target / j.carry
                for parent in parents:
                    for lo, hi in arc(d - parent.speed, j.air, j.launch, False):
                        for i in range(11):
                            theta = lo + (hi - lo) * i / 10
                            v = j.drag * d + rect(j.exit, theta)
                            for a in (theta, theta + pi, rng.random() * tau):
                                move = v + rect(j.launch, a)
                                self.assertLessEqual(
                                    min(abs(move - p.speed) for p in kept), 1.01 * j.launch
                                )

    def test_disconnected_and_fixed_strength(self):
        # Two isolated turns. Averaging gives a speed neither turn can reach.
        j = Jump.from_ticks([JUMP] + [AIR] * 8)
        kept = list(cross(j, [Arrival(0j, 0j)], 2, 4, True))
        self.assertEqual(len(kept), 2)
        middle = (kept[0].speed + kept[1].speed) / 2
        self.assertGreater(min(abs(a.speed - middle) for a in kept), 0.04)
        # Covering the outer disc does not cover every move on a thin ring.
        one = list(cross(j, [Arrival(0j, 0j)], 0j, 14))
        move = rect(j.exit, pi / 14) + rect(j.launch, pi / 14 + pi / 2)
        self.assertLess(min(abs(move - a.speed) for a in one), j.launch)
        self.assertGreater(min(abs(abs(move - a.speed) - j.launch) for a in one), 0.01 * j.launch)

    def test_hundred_rises(self):
        ticks = [JUMP] + [AIR] * 8
        j = Jump.from_ticks(ticks)
        n = j.sectors(j.launch, 0.01)
        self.assertEqual(n, 14)
        for rim in (False, True):
            rng = Random(225)
            z = 0
            stages = []
            for i in range(1, 101):
                if i > 1:
                    z += rng.randint(-2, 2)
                choices = [-2, 0, 2] if i < 100 else [0]
                stages.append((j, [complex(i * 2, z + dz) for dz in choices]))
            layers = list(compose(Arrival(0j, 0j), stages, n, rim))
            self.assertEqual(len(layers), 100)
            for layer in layers:
                self.assertLessEqual(sum(map(len, layer.values())), 9 * 2 * n)
            end = layers[-1][stages[-1][1][0]][0]
            p = v = 0j
            for arrival, (_, points) in zip(end.path()[1:], stages, strict=True):
                self.assertIn(arrival.point, points)
                self.assertLessEqual(abs(arrival.launch), j.launch + 1e-12)
                if rim:
                    self.assertAlmostEqual(abs(arrival.launch), j.launch)
                self.assertAlmostEqual(abs(arrival.air), 1)
                for i, (drag, radius) in enumerate(ticks):
                    v += arrival.launch if i == 0 else arrival.air * (radius / UNIT)
                    p += v
                    v *= drag / 1000
                self.assertAlmostEqual(p, arrival.point)
                self.assertAlmostEqual(v, arrival.speed)

    def test_two_places(self):
        # Vary both place and speed. Reconstruct actual pushes for a kept
        # prefix matching BOTH future positions, including the intermediate one.
        rng = Random(530)

        def vector():
            return rect(0.249 * rng.random(), rng.random() * tau)

        k, first, second = AIR[0] / 1000, AIR[1] / UNIT, JUMP[1] / UNIT
        centers = [(vector(), vector()) for _ in range(800)]
        arrivals = []
        for a, b in centers:
            p = -b * second / k
            arrivals.append((p, a * first - p))
        epsilon = 0.1
        kept = cover(centers, epsilon)
        self.assertLess(len(kept), len(arrivals))
        for p, v in arrivals:
            x = p + v + rect(first, rng.random() * tau)
            y = x + k * (x - p) + rect(second, rng.random() * tau)
            self.assertTrue(
                any(
                    abs(x - a - b) <= first * (1 + epsilon)
                    and abs(y - x - k * (x - a)) <= second * (1 + epsilon)
                    for a, b in (arrivals[i] for i in kept)
                )
            )
