"""Contact certificates and independent forward checks of signed prices."""

import unittest
from itertools import product
from math import hypot
from pathlib import Path

from chords import SCALE, Budget, Exhausted, extreme, separate
from chords import check as score
from contacts import AIR, JUMP, PAD, RUN, UNIT, read, travel
from momentum import SPAWN, check, flight, gaps, prepend, refine, solve

JUMPS = Path(__file__).resolve().parents[1] / "challenges/jumps"


def course(name):
    blocks, goal = read(JUMPS / (name + ".course"))
    edges = gaps(blocks)
    return edges, goal, solve(edges)


class Momentum(unittest.TestCase):
    def test_flat_bank(self):
        # A closed certificate for an arbitrarily long flat run-up.
        for step, last in [(True, 421000), (False, 319000)]:
            self.assertLessEqual(flight(last, step, 1, False)[1], 421000)
            self.assertLessEqual(flight(last, step, 12, True)[1], 319000)
            for ticks, rows in [(9, 5), (12, 6), (14, 7)]:
                reach, _ = flight(last, step, ticks, True)
                self.assertLess(reach + 2 * PAD, rows * UNIT)

    def test_all_time_exclusions(self):
        for name in [
            "linear/gap-5",
            "height/up-1-gap-4",
            "height/down-1-gap-6",
            "diagonal/4x4",
        ]:
            edges, goal, labels = course(name)
            self.assertIsNone(check(edges, goal, labels))
            # Forget all timing information and repeat the proof.
            caps = {key: [(0, curve[-1][1])] for key, curve in labels.items()}
            self.assertIsNone(check(edges, goal, caps))
        for name in [
            "linear/gap-4",
            "height/up-1-gap-3",
            "height/down-1-gap-5",
            "diagonal/3x3",
        ]:
            self.assertIsNotNone(check(*course(name)))

    def test_cannot_omit_or_delay_a_contact(self):
        edges, goal, labels = course("basic/step")
        self.assertEqual(check(edges, goal, labels), 3)
        start = ((0, 0, 0), True)
        for change in [
            {SPAWN: []},
            {start: []},
            {start: labels[start][1:]},
            {start: [(1, 1)]},
        ]:
            with self.assertRaises(ValueError):
                check(edges, goal, labels | change)

    def test_whole_courses(self):
        for name, bound, priced in [
            ("basic/ceiling", 7, 7),
            ("basic/stair-transfer", 18, 18),
            ("basic/stair-turn", 18, 18),  # Free holds remain too generous.
            ("basic/stair-weave", 27, 28),
            ("basic/stair-weave-short", 27, 27),
            ("basic/bridge", 3, 10),
            ("chain/up-down", 40, 47),
            ("chain/reversal", 61, 62),
            ("chain/skip-the-ledge", 80, 80),
        ]:
            data = course(name)
            self.assertEqual(check(*data), bound, name)
            self.assertEqual(refine(*data, bound, budget=0), bound)
            self.assertEqual(refine(*data, bound), priced, name)

    def test_suffix_rounds_up(self):
        for n in [1, 5, 9, 12, 14, 100]:
            for jump in (False, True):
                steps = [JUMP if jump else RUN] + [AIR] * (n - 1)
                a, b = prepend(steps, (0, 0))
                for speed in range(0, 395001, 1000):
                    self.assertGreaterEqual(
                        a * speed + b * UNIT, travel(speed, jump, n)[0] * UNIT
                    )


def axis_prices(steps, weights):
    """Send each impulse forward through every binary hold and stop mask."""
    n = len(steps)
    result = set()
    for bits in product((0, 1), repeat=2 * n - 1):
        prices = []
        for start in range(n):
            v, price = 1.0, 0.0
            for j in range(start, n):
                price += weights[j] * v * bits[2 * j]
                if j + 1 < n:
                    v *= steps[j][0] / UNIT * bits[2 * j + 1]
            prices.append(price)
        result.add(tuple(prices))
    return result


class Chords(unittest.TestCase):
    def compare(self, steps, displacements):
        # Use weights on positions for the checker, on moves for the masks.
        w = [a - b for a, b in zip(displacements, displacements[1:] + [0])]
        ticks = list(range(1, len(w) + 1))
        path = extreme(steps, ticks, w)
        relaxed = sum((p.conjugate() * a).real for p, a in zip(path, w))
        _, cap = score(
            steps, [(t, 0, 0) for t in ticks], [(int(a.real), int(a.imag)) for a in w]
        )
        self.assertLessEqual(relaxed, cap / (UNIT * SCALE))
        self.assertLess(cap / (UNIT * SCALE) - relaxed, 0.0002)
        actual = max(
            sum(r * hypot(a, b) / UNIT for (_, r), a, b in zip(steps, x, z))
            for x, z in product(
                axis_prices(steps, [a.real for a in displacements]),
                axis_prices(steps, [a.imag for a in displacements]),
            )
        )
        return actual, relaxed

    def test_against_every_component_mask(self):
        for d in [
            [1 + 2j, 1 + 2j, -2 - 1j, -2 - 1j],
            [2j, 1 - 1j, 3 - 2j, -2 - 1j],
            [1j, 0j, -1j, -1j],
            [-3 + 4j, 1 - 2j, -4 + 1j, 3 - 1j],
            [3 - 2j, -4 + 1j, 3 + 1j, -2j],
        ]:
            self.assertAlmostEqual(*self.compare([RUN, JUMP, AIR, AIR], d))

    def test_opposing_speeds_cannot_coexist(self):
        actual, relaxed = self.compare([(UNIT, UNIT)] * 3, [2, -2, 1])
        self.assertEqual((actual, relaxed), (5, 5))

    def test_weave(self):
        steps = ([JUMP] + [AIR] * 8) * 3
        contacts = [(8, 2, 2), (17, 4, 0), (26, 8, 3)]
        need, cap = score(steps, contacts, [(0, 3), (0, -2), (2, 1)])
        self.assertGreater(need, cap)
        with self.assertRaises(Exhausted):
            separate(steps, contacts, Budget(1))
        for i in range(3):
            self.assertIsNone(separate(steps, contacts[:i] + contacts[i + 1 :]))
