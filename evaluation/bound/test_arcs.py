"""Exact sign checks and numerical experiments for the arc counts in FINDINGS.md."""

import unittest
from cmath import rect
from dataclasses import replace
from fractions import Fraction
from itertools import combinations
from math import sqrt, tan, tau
from random import Random

from arcs import advance, disc, merge, project, solve, trace
from arrivals import Jump, arc
from bends import Leg
from separate import AIR, JUMP, UNIT

TICKS = [JUMP] + [AIR] * 8
RISE = Jump.from_ticks(TICKS)
MODELS = [(RISE, 0), (replace(RISE, launch=1.01 * RISE.launch), RISE.launch)]


def braid(rng, length, spacing):
    stages = []
    z = 0
    for i in range(1, length + 1):
        if i > 1:
            z += rng.randint(-2, 2)
        lanes = [-spacing, 0, spacing] if i < length else [0]
        stages.append([complex(2 * i, z + dz) for dz in lanes])
    return stages


def components(arcs):
    wraps = len(arcs) > 1 and arcs[0][0] == 0 and arcs[-1][1] == tau
    return len(arcs) - int(wraps)


class Arcs(unittest.TestCase):
    def test_constants(self):
        leg = Leg.from_ticks(TICKS)
        r, h, q = leg.here[0], sum(leg.here[1:]), sum(leg.following)
        low = Fraction(".327")
        self.assertGreater(low * (low - h - q), h * q)
        self.assertGreater(r * Fraction(".999"), low)
        level = Leg.from_ticks([JUMP] + [AIR] * 11)
        self.assertGreater(r * r, sum(level.here[1:]) ** 2 + sum(level.following) ** 2)

        # Every first angle has this cosine. Two choices for its sign of sine.
        d = 2 / leg.carry
        x0 = (d * d + h * h - r * r) / (2 * d * h)
        self.assertTrue(0 < x0 < 1)
        bend = (1 - leg.drag) * d
        lo, split, hi = map(Fraction, ("-.16", ".29", ".73"))

        def positive(x, y, sign):
            # Compare a + sign * sqrt(b) to zero without taking roots.
            a = bend**2 + q * q + h * h - r * r - 2 * bend * (q * x + h * y) + 2 * q * h * x * y
            b = (2 * q * h) ** 2 * (1 - x * x) * (1 - y * y)
            self.assertNotEqual(a * a, b)
            return a * abs(a) > -sign * b

        # The derivative in y is negative even for the initial x0.
        # The derivative in x is negative on the invariant square.
        self.assertGreater(bend**2 * (1 - hi**2), max(q * q, h * h))
        self.assertGreater(bend, q + abs(h - r))
        self.assertLess(bend + q, h + r)
        for x in (lo, hi, x0):
            for sign in (-1, 1):
                self.assertTrue(positive(x, lo, sign))
                self.assertFalse(positive(x, hi, sign))
                if x != x0:
                    self.assertEqual(positive(x, split, sign), sign == 1)

    def test_two_singletons(self):
        j = RISE
        d = -sqrt(j.launch**2 - j.air**2)
        bend = sqrt((j.launch + j.air) ** 2 - j.exit**2)
        p = d * j.carry
        end = p + j.carry * (bend + j.drag * d)
        layers = solve(j, [[p], [end]])
        arcs = layers[-1][p, end]
        self.assertEqual(len(arcs), 2)
        for a, b in arcs:
            self.assertAlmostEqual(a, b)
            self.assertAlmostEqual(abs(rect(j.launch + j.air, a) - bend), j.exit)
            self.check_path(j, trace(j, layers, (p, end), a), 0)

    def test_fixed_launch(self):
        # Exhaustive forward enumeration using the old two-heading formula.
        j = RISE
        speeds = [0j]
        d = 2 / j.carry
        layers = solve(j, [[2 * i] for i in range(1, 11)], j.launch)
        for i, layer in enumerate(layers, 1):
            angles = sorted(a % tau for v in speeds for a, _ in arc(d - v, j.air, j.launch, True))
            intervals = layer[2 * i - 2, 2 * i]
            self.assertEqual(len(intervals), 2**i)
            for (a, b), theta in zip(intervals, angles, strict=True):
                self.assertAlmostEqual(a, theta)
                self.assertAlmostEqual(b, theta)
            speeds = [j.drag * d + rect(j.exit, t) for t in angles]

    def test_integer_tails(self):
        # Enclose each possible speed in a rational ball. A floating angle
        # only suggests where to bracket the two circle intersections.
        leg = Leg.from_ticks(TICKS)
        r, h, q = leg.here[0], sum(leg.here[1:]), sum(leg.following)

        def unit(t):
            return (1 - t * t) / (1 + t * t), 2 * t / (1 + t * t)

        def step(speed, offset):
            dx, dz = (Fraction(c) / leg.carry for c in (offset.real, offset.imag))
            vx, vz, error = speed
            # Both endpoints can move by 1/10000 along each coordinate.
            delta = Fraction(3, 10000) / leg.carry
            error += delta
            x, z = dx - vx, dz - vz
            self.assertLess(error, r - h)
            if x * x + z * z < (r - h - error) ** 2 or x * x + z * z > (r + h + error) ** 2:
                return []
            hints = list(arc(complex(x, z), float(h), float(r), True))
            self.assertEqual(len(hints), 2)
            result = []
            for angle, _ in hints:
                a, b = unit(Fraction(tan(angle / 2)))
                for power in range(20, 2, -1):
                    t = Fraction(1, 2**power)
                    c, s = unit(t)
                    lengths = [
                        (x - h * (a * c - b * u)) ** 2 + (z - h * (b * c + a * u)) ** 2
                        for u in (s, -s)
                    ]
                    if min(lengths) < (r - error) ** 2 and max(lengths) > (r + error) ** 2:
                        break
                else:
                    self.fail("could not bracket both roots")
                # The two rotations moved the heading by at most 2t.
                result.append(
                    (leg.drag * dx + q * a, leg.drag * dz + q * b, 2 * q * t + leg.drag * delta)
                )
            (x, z, e), (u, v, f) = result
            self.assertGreater((x - u) ** 2 + (z - v) ** 2, (e + f) ** 2)
            return result

        def fly(states, offsets):
            for offset in offsets:
                states = [out for speed in states for out in step(speed, offset)]
            return states

        speeds = fly([(0, 0, 0)], [2, 2, 2])
        self.assertEqual(len(speeds), 8)
        for (x, z, e), (u, v, f) in combinations(speeds, 2):
            self.assertGreater((x - u) ** 2 + (z - v) ** 2, (e + f) ** 2)
        tails = [
            [1 - 2j, 2 + 1j],
            [-1j, 2j, 3j],
            [2 - 2j, 2 + 1j, -1 + 2j],
            [-1 - 1j, -1, 2j, 3j],
        ]
        winners = []
        for tail in tails:
            for path in (tail, [z.conjugate() for z in tail]):
                matches = [i for i, v in enumerate(speeds) if fly([v], path)]
                self.assertEqual(len(matches), 1)
                winners.extend(matches)
        self.assertEqual(sorted(winners), list(range(8)))

    def test_gaps(self):
        # A disconnected input set. Compare against the union for individual
        # incoming headings, including the cut through angle zero.
        rng = Random(234)
        j = RISE
        for _ in range(100):
            angles = [rng.random() * tau for _ in range(20)]
            bend = rect(rng.random() * 0.65, rng.random() * tau)
            target = bend * j.carry
            layer = advance(j, {(0, 0): sorted((a, a) for a in angles)}, [target])
            arcs = layer.get((0, target), [])
            self.assertLessEqual(components(arcs), 2)
            for k in range(100):
                t = tau * k / 100
                want = bend - rect(j.air, t)
                feasible = any(abs(want - rect(j.exit, a)) <= j.launch for a in angles)
                self.assertEqual(feasible, any(a <= t <= b for a, b in arcs))

    def test_disc_extremes(self):
        # Compare the binary searches with splitting the output circle
        # at every critical angle of every input arc.
        rng = Random(805)
        for j in (RISE, Jump.from_ticks([JUMP] + [AIR] * 11)):
            q, h, r = j.exit, j.air, j.launch
            for i in range(200):
                bend = rect(rng.random() * 0.8, rng.random() * tau) if i else 0j
                angles = sorted(rng.random() * tau for _ in range(16))
                arcs = list(zip(angles[::2], angles[1::2], strict=True))
                full = merge(out for arc in arcs for out in project(bend, q, h, 0, r, arc))
                fast = merge(disc(bend, q, h, r, arcs))
                self.assertEqual(len(fast), len(full))
                for (a, b), (c, d) in zip(fast, full, strict=True):
                    self.assertAlmostEqual(a, c)
                    self.assertAlmostEqual(b, d)

    def check_path(self, jump, end, inner):
        p = v = 0j
        for item in end.path()[1:]:
            self.assertLessEqual(inner - 1e-10, abs(item.launch))
            self.assertLessEqual(abs(item.launch), jump.launch + 1e-10)
            for i, (drag, radius) in enumerate(TICKS):
                v += item.launch if not i else item.air * (radius / UNIT)
                p += v
                v *= drag / 1000
            self.assertAlmostEqual(p, item.point)
            self.assertAlmostEqual(v, item.speed)

    def test_branches(self):
        stages = braid(Random(225), 100, 2)
        for j, inner in MODELS:
            layers = solve(j, stages, inner)
            self.assertTrue(layers[-1])
            self.check_endings(j, inner, stages, layers)

    def check_endings(self, j, inner, stages, layers):
        for edge, arcs in layers[-1].items():
            for a, b in arcs:
                end = trace(j, layers, edge, (a + b) / 2, inner)
                self.check_path(j, end, inner)
                for state, points in zip(end.path()[1:], stages, strict=True):
                    self.assertIn(state.point, points)


if __name__ == "__main__":
    for j, inner in MODELS:
        solved = peak = 0
        for length, spacing in [(80, 2), (100, 2), (100, 3)]:
            rng = Random(225)
            for trial in range(1, 25):
                stages = braid(rng, length, spacing)
                layers = solve(j, stages, inner)
                for layer in layers:
                    for arcs in layer.values():
                        peak = max(peak, components(arcs))
                if layers[-1]:
                    Arcs().check_endings(j, inner, stages, layers)
                    solved += 1
                else:
                    print("miss", length, spacing, trial, "rise", len(layers))
        print("launch", inner, j.launch, "reached", solved, "peak arcs", peak)
