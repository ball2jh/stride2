"""Exact checks of the edge-specific arrival test."""

import unittest
from fractions import Fraction as Q
from itertools import product

from bends import Leg
from dominance import Flight
from freepaths import AIR, JUMP, RIM, flight
from schedules import Region, grow


def advance(state, ticks, controls):
    x, v = state
    for (k, r), u in zip(ticks, controls, strict=True):
        v += Q(r, 100000) * u
        x += v
        v *= Q(k, 1000)
    return x, v


def opening(launch, middle, end):
    ticks = [JUMP] + [AIR] * 11
    pushes = [launch] + [middle] * 5 + [end] * 6
    word = [(Q(100 * a, r), Q(100 * b, r)) for (_, r), (a, b) in zip(ticks, pushes)]
    assert all(x * x + z * z <= 1 for x, z in word)
    states = []
    for axis in zip(*word):
        x, v = advance((0, 0), ticks, axis)
        assert abs(x - 1 - v / Q(".91")) <= RIM and abs(x - 1) <= RIM
        states.append((x - 1, v))
    return states


class Dominance(unittest.TestCase):
    def test_three_pushes(self):
        # Pure unit thrust and drag. A push contributes (3,1), (2,1)
        # or (1,1) to (position, speed). Project the correction onto
        # each segment normal, an independent zonotope membership test.
        leg = Flight(Leg.from_ticks([(1000, 100000)] * 3))
        for gate in range(1, 7):
            words = [
                (Q(i, 3), Q(j, 2), Q(k))
                for i, j, k in product(range(4), range(3), range(2))
                if i + j + k == gate
            ]
            for shift, speed in product(range(14), range(-1, 39)):
                dv = Q(speed, 6)
                new = (shift - 3 * dv, dv)
                fits = all(
                    abs(
                        shift
                        - rate * dv
                        - sum((n - rate) * u for n, u in zip((3, 2, 1), word))
                    )
                    <= sum(abs(n - rate) * u for n, u in zip((3, 2, 1), word))
                    for word in words
                    for rate in (1, 2, 3)
                )
                self.assertEqual(leg.covers(new, (0, 0), gate), fits)

    def test_two_axes(self):
        # A first jump to (1,1). Change every coordinate at touchdown.
        new = opening((120, 120), (4, 8), (18, 18))
        old = opening((200, 220), (0, 0), (6, 6))
        leg = Flight(flight(12, True))
        gate = 3 - RIM
        ticks = [JUMP] + [AIR] * 10
        # A witness to (4,4). The test covers every such witness.
        controls = [Q(23000, 32740)] + [Q(18, 26)] * 10
        corrected = []
        for a, b in zip(new, old):
            self.assertLess(a[0], b[0])
            self.assertGreater(a[1], b[1])
            self.assertTrue(leg.covers(a, b, gate))
            x, v = advance(b, ticks, controls)
            self.assertLessEqual(abs(x - 3), RIM)
            self.assertLessEqual(abs(x + v - 3), Q(".8"))
            u = leg.repair(a, b, gate, controls)
            self.assertEqual(advance(a, ticks, u), (x, v))
            self.assertTrue(all(abs(y) <= r for y, r in zip(u, controls)))
            corrected.append(u)
        for word in (zip(controls, controls), zip(*corrected)):
            self.assertTrue(all(x * x + z * z <= 1 for x, z in word))

        # Now turn west instead, toward (-2,1). Only old can reach it.
        self.assertGreater(leg.coast(new[0]) - leg.distance[-1], -gate)
        for b, axis, target in zip(old, ([-1] * 11, [0] * 11), (-3, 0)):
            x, v = advance(b, ticks, axis)
            self.assertLessEqual(abs(x - target), RIM)
            self.assertLessEqual(abs(x + v - target), Q(".8"))

    def test_edge_frontiers(self):
        # Restrict even the post-landing position to the smaller window.
        poly = [(0, 0)]
        for i, (k, r) in enumerate([JUMP] + [AIR] * 11):
            w = RIM if i >= 10 else 10
            poly = grow(poly, (Q(k, 1000), Q(r, 100000), 2 - w, 2 + w))
        region = Region(poly)
        grid = product(range(25, 56), range(-30, 31))
        states = [
            (x - 2, v)
            for i, j in grid
            for x, v in [(Q(i, 20), Q(j, 100))]
            if region.covers(Region([(x, v)]), 0)
        ]
        self.assertEqual(len(states), 505)
        leg = Flight(flight(12, True))
        for gap, reachable, survivors in [(3, 449, 101), (4, 204, 21)]:
            gate = gap - RIM
            labels = [s for s in states if gate - leg.coast(s) <= leg.distance[-1]]
            self.assertEqual(len(labels), reachable)
            keep = []
            for s in sorted(labels, key=leg.coast, reverse=True):
                if not any(leg.covers(t, s, gate) for t in keep):
                    keep.append(s)
            self.assertEqual(len(keep), survivors)


if __name__ == "__main__":
    unittest.main()
