"""Local turn certificates, including all integer gaps within one rise."""

import unittest
from fractions import Fraction
from itertools import product
from math import lcm
from pathlib import Path

from separate import RADIUS, SCALE, UNIT, check, classify
from turns import (
    FIRST,
    FLIGHT,
    GAP,
    RISE,
    SPAN,
    SPEED,
    START,
    Cut,
    Split,
    catalog,
    count,
    delta,
    learn,
    limited_catalog,
    reaches,
    staircase,
    straight,
    turns,
    witness,
)


class Turns(unittest.TestCase):
    def test_speed_is_inductive(self):
        self.assertLessEqual(straight(FIRST)[1], SPEED)
        self.assertLessEqual(straight(RISE, SPEED)[1], SPEED)
        self.assertGreater(straight(RISE, SPEED - 1)[1], SPEED - 1)

    def test_diagonal_histories(self):
        # Work along the unit diagonal. One coordinate is length / sqrt(2).
        def between(length, low, high):
            self.assertLess(2 * (low * UNIT) ** 2, length**2)
            self.assertLess(length**2, 2 * (high * UNIT) ** 2)

        first, speed = straight(FIRST)
        distance, gain = straight(RISE)
        a, b = straight(RISE, 1)
        a -= distance
        b -= gain
        steady = gain / (1 - b)
        self.assertLess(speed, steady)
        self.assertTrue(0 < b < Fraction(257, 1000))
        between(first, Fraction("1.34"), Fraction("1.35"))
        between(distance + a * speed, Fraction("2.14"), Fraction("2.15"))
        lo, hi = Fraction("2.41595051"), Fraction("2.41595052")
        between(distance + a * steady, lo, hi)
        between(a * steady / (1 - b), 0, Fraction("1.35"))
        self.assertLess(Fraction("1.35") * b**7, Fraction("0.0001"))

        # At age t after the block that constrains the approach, F[t] is
        # the furthest integer offset. Check that the small speed deficit
        # cannot change any of these floors. See FINDINGS.md.
        radius = Fraction(RADIUS, UNIT)
        self.assertEqual(radius, Fraction("0.80001"))
        f = [0, 3]
        for t in range(2, 226):
            low = 2 * radius + t * lo
            high = 2 * radius + t * hi
            self.assertEqual(int(low - Fraction("0.0001")), int(high))
            f.append(int(high))

        # Split distance into the contributions from pushes through rise
        # 20 and those afterwards. Keep one denominator for both.
        parts = []
        total, v = first, speed
        early, ve = first, speed
        for i in range(1, 255):
            if i == 20:
                between(total, Fraction("46.8"), 47)
            if i == 130:
                between(total, 312, 313)
            den = lcm(total.denominator, early.denominator)
            parts.append((int(early * den), int((total - early) * den), den))
            total, v = total + distance + a * v, gain + b * v
            if i < 20:
                early, ve = total, v
            else:
                early, ve = early + a * ve, b * ve

        # Use rational diagonal pushes, rounding down at the two strengths.
        scale = 10**9
        full = 707106781
        self.assertLessEqual(2 * full**2, scale**2)
        histories, tails = set(), set()
        for d in range(2, 102):
            m, block = 130 - d, 311 - f[d]
            early, late, den = parts[m - 1]
            weak = ((block * UNIT + RADIUS) * den * scale - full * late) // early
            self.assertTrue(935 * full < 1000 * weak <= 1000 * full)
            path = [0]
            for i, (early, late, den) in enumerate(parts, 1):
                x = early * weak + late * full
                q = den * scale
                if i >= m:
                    center = block + f[i - m]
                elif i == m - 1:
                    center = block - 2
                else:
                    center = (x + RADIUS * q) // (UNIT * q)
                self.assertIn(center - path[-1], (2, 3))
                self.assertLessEqual(abs(x - center * UNIT * q), RADIUS * q)
                path.append(center)
            self.assertEqual(path[130], 311)
            histories.add(tuple(path[:131]))
            tails.add(tuple(path[131:]))
        self.assertEqual(len(histories), 100)
        self.assertEqual(len(tails), 100)

    def test_reversal(self):
        contacts = [(0, 0, 0), (9, 2, -4), (18, 4, 0)]
        weights = [(0, 1), (0, -4), (0, 3)]
        need, cap = check(FLIGHT, contacts, weights)
        self.assertGreater(need, cap)
        self.assertEqual((cap + 8 * SCALE * RADIUS) // (UNIT * SCALE), 15)
        cut = learn((2, -4), (2, 4))
        self.assertIsInstance(cut, Cut)
        self.assertTrue(cut.excludes((-4, -2), (4, -2)))
        self.assertIsNone(learn((2, -4), (2, 3)))
        self.assertFalse(cut.excludes((2, -4), (2, 3)))
        with self.assertRaises(ValueError):
            check(FLIGHT, contacts, [(0, 0), *weights[1:]])

    def test_first_lane_change(self):
        # At every possible first crossing a_z = 0 and b_z = 5.
        cut = learn((1, 0), (1, 5))
        self.assertIsInstance(cut, Cut)
        self.assertIsNone(learn((1, 5), (1, 0)))
        levels = [[(1, 0)], [(2, 0)]]
        levels.extend([(x, 0), (x, 5)] for x in range(3, 67))
        levels.append([(67, 5)])
        self.assertEqual(count(levels), 2**64)
        self.assertEqual(count(levels, cut.excludes), 0)
        # Every triple taken separately still offers a way through.
        for i in range(len(levels) - 2):
            self.assertTrue(
                any(
                    not cut.excludes(delta(a, b), delta(b, c))
                    for a, b, c in product(*levels[i : i + 3])
                )
            )

    def test_mixed_reset_masks(self):
        a, b = (-5, -1), (1, -3)
        cut = learn(a, b)
        self.assertIsInstance(cut, Split)
        self.assertTrue(cut.excludes(a, b))
        # A single mask must obey every decision on its branch.
        with self.assertRaises(ArithmeticError):
            witness(FLIGHT, [(0, 0)] * 3, [(1, [(0j, True)] * 18)], {9})
        with self.assertRaises(ArithmeticError):
            witness(FLIGHT, [(0, 0)] * 3, [(1, [(1j, False)] * 18)], set())

    def test_catalog(self):
        patterns = turns()
        reversal = Cut((0, -1), (0, 3), 15)
        eliminated = [p for p in patterns if reversal.excludes(*p)]
        self.assertEqual(len(eliminated), 119)
        for (x, z), (u, v) in eliminated:
            self.assertTrue(reaches((x + u, z + v), SPAN))
        cuts, fits = catalog(patterns)
        single = {p for p in patterns if any(c.excludes(*p) for c in cuts if isinstance(c, Cut))}
        rejected = {p for p in patterns if any(c.excludes(*p) for c in cuts)}
        self.assertEqual(rejected, patterns - fits)
        self.assertEqual(
            (len(patterns), len(fits), len(single), len(rejected - single)), (1132, 790, 328, 14)
        )

    def test_limited_catalog(self):
        cuts = limited_catalog()
        self.assertEqual(cuts[0], Cut((0, -1), (0, 3), 13))
        patterns = turns()
        self.assertEqual(sum(cuts[0].excludes(*p) for p in patterns), 246)
        fits = {p for p in patterns if not any(c.excludes(*p) for c in cuts)}
        self.assertEqual(len(fits), 744)
        # The LP only suggests pushes. Check each trajectory with rational
        # arithmetic both with resets disabled and with the cutoff enforced.
        for a, b in sorted(fits):
            contacts = [(0, 0, 0), (9, *a), (18, a[0] + b[0], a[1] + b[1])]
            _, mix = classify(FLIGHT, contacts, range(1, 18))
            self.assertTrue(mix, (a, b))
            pushes = [sum(m * path[i][0] for m, path in mix) for i in range(18)]
            for cutoff in (0, 300):
                scale = 10**9
                x = z = vx = vz = 0
                offsets = [(0, 0)]
                for i, ((k, radius), u) in enumerate(zip(FLIGHT, pushes, strict=True), 1):
                    dx = int(u.real * UNIT * (scale - 1))
                    dz = int(u.imag * UNIT * (scale - 1))
                    self.assertLessEqual(dx * dx + dz * dz, (radius * scale) ** 2)
                    vx += dx
                    vz += dz
                    x += vx
                    z += vz
                    if i % 9 == 0:
                        _, cx, cz = contacts[i // 9]
                        offsets.append((cx * UNIT * scale - x, cz * UNIT * scale - z))
                    vx *= Fraction(k, 1000)
                    vz *= Fraction(k, 1000)
                    if vx * vx + vz * vz < (cutoff * scale) ** 2:
                        vx = vz = 0
                for axis in zip(*offsets):
                    self.assertLessEqual(max(axis) - min(axis), 2 * RADIUS * scale, (a, b, cutoff))

    def test_count(self):
        path = (
            Path(__file__).resolve().parents[1] / "challenges/jumps/chain/three-staircases.course"
        )
        levels = staircase(path)
        cut = Cut((0, -1), (0, 3), 15)
        self.assertEqual(count(levels), 1136689)
        self.assertEqual(count(levels, cut.excludes), 222664)

        # Check the bookkeeping against complete paths on a small prefix.
        def accepts(path):
            if not reaches(path[0], START, RADIUS):
                return False
            for i in range(1, len(path)):
                b = delta(path[i - 1], path[i])
                if not reaches(b, GAP):
                    return False
                if i >= 2:
                    a = delta(path[i - 2], path[i - 1])
                    if not reaches(delta(path[i - 2], path[i]), SPAN) or cut.excludes(a, b):
                        return False
            return True

        self.assertEqual(count(levels[:6], cut.excludes), sum(map(accepts, product(*levels[:6]))))


if __name__ == "__main__":
    unittest.main()
