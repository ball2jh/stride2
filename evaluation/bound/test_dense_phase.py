"""Check dense, individually skippable courses with a long-lived phase."""

import unittest
from fractions import Fraction as Q
from itertools import pairwise, product

from deadlines import Deadlines, Edge, meet
from dense_phase import ALPHA, BETA, DELTA, GAMMA, A, C, F, H, L, W, family, scan
from schedules import Leg, Row, grow
from seams import flight
from test_row_phase import DOWN, FLAT, OPEN, UP


def largest_gap(count):
    scale = L.denominator
    points = sorted((i * L.numerator) % scale for i in range(count)) + [scale]
    return Q(max(y - x for x, y in pairwise(points)), scale)


class DensePhase(unittest.TestCase):
    def test_constants(self):
        self.assertTrue(Q(".19") < A < Q(".20"))
        self.assertTrue(0 < ALPHA < Q(".05"))
        self.assertTrue(abs(BETA) < Q(".0035"))
        self.assertTrue(abs(GAMMA) < Q(".25"))
        self.assertTrue(Q(".0008") < DELTA < Q(".0009"))
        self.assertTrue(0 < H < 7)
        self.assertTrue(Q("4.32") < L < Q("4.33"))
        self.assertTrue(Q("8.33") < C < Q("8.34"))
        self.assertTrue(Q("2.24") < W < Q("2.25"))
        self.assertLess(abs(OPEN.b - F), Q(".062"))
        self.assertEqual(round(W + L), 7)
        self.assertLess(largest_gap(31), Q(".1"))
        self.assertLess(largest_gap(12001), 4 * DELTA * A**2)
        for v in (F - Q(".001"), F + Q(".001")):
            self.assertTrue(Q("3.34") < UP.move(0, v)[0] < Q("3.36"))
        # Sum of all unwanted interactions over slots, plus terminal speed.
        self.assertLess(45 * Q(".2") ** 10, Q(".01") * DELTA)
        for f in (FLAT, UP, DOWN, OPEN):
            self.assertTrue(0 < f.a < Q(".3"))
            self.assertTrue(0 < f.c < 6)
        self.assertTrue(Q("2.64") < OPEN.d < Q("2.65"))
        self.assertLess(Q(".76") + Q(".356") + Q(".658") + Q(".386"), 4 - Q(".84"))
        for v in (Q(".22"), Q(".31")):
            self.assertTrue(Q(".22") < FLAT.move(0, v)[1] < Q(".31"))
        self.assertLess(Q(".001") * (1 + Q(".546") / (1 - Q(".91"))), Q(".008"))

    def test_skippable(self):
        # Start grounded at rest. Take a jump with the specified number
        # of runs, land on the target and return to rest in its center.
        row = Row([(0, 0)], exact=True)
        for stones, runs in (
            (((0, 0), (2, 0)), 0),
            (((0, 0), (3, 0)), 0),
            (((0, 0), (2, 1)), 0),
            (((0, 1), (2, 0)), 0),
            (((0, 0), (2, 0), (4, 0)), 2),
            (((0, 0), (2, 0), (4, 1)), 4),
            (((0, 1), (2, 0), (5, 0)), 3),
            (((0, 0), (2, 0), (5, 0)), 5),
            (((0, 0), (3, 0), (5, 0)), 5),
            (((0, 0), (2, 1), (4, 0)), 6),
        ):
            e = flight(stones, True, runs)
            p = Edge(0, e.moves[1:], None).arrive([(Q(0), Q(0))])
            x = stones[-1][0]
            for k, r in (row.air,) + (row.run,) * 16:
                p = grow(p, (k, r, x - row.rim, x + row.rim))
                self.assertTrue(p)
            self.assertTrue(meet(p, [(x, 0)]))

    def test_scan(self):
        for stones in (
            [(0, 0), (2, 0), (4, 0), (6, 1), (8, 0), (11, 0)],
            [(0, 0), (3, 0), (5, 0), (7, 0), (9, 0), (11, 1), (13, 0), (16, 0)],
            [(0, 0), (3, 0), (5, 0), (7, 0), (10, 0), (12, 0)],
        ):
            ticks, fraction, run = scan(stones)
            self.assertEqual(ticks, Deadlines(stones).solve()[0])
            row = Row(stones, exact=True)
            path = [Leg(0, 1, True, int(run > 0))]
            path.extend(Leg(k, k + 2, True) for k in range(1, len(stones) - 1, 2))
            x = v = Q(0)
            t = 0
            for leg in path:
                for k, r, lo, hi in row.moves(leg):
                    u = run if run and not t else fraction * r
                    if t + 1 == ticks:
                        u = -min(v, r)
                    self.assertLessEqual(abs(u), r)
                    x += v + u
                    v = k * (v + u)
                    self.assertTrue(lo <= x <= hi)
                    t += 1
            self.assertEqual(t, ticks)

    def test_splices(self):
        m = family(2)
        left, right = {}, {}
        for i, j in product(range(4), repeat=2):
            stones = list(m.stones(i, j))
            self.assertEqual(len(stones) - 1, m.gaps)
            self.assertTrue(all(y - x in (2, 3) for (x, _), (y, _) in pairwise(stones)))
            prefix, suffix = stones[: m.join + 1], stones[m.join :]
            self.assertEqual(left.setdefault(i, prefix), prefix)
            self.assertEqual(right.setdefault(j, suffix), suffix)
            self.assertEqual(scan(stones)[0], m.ticks + (i < j))

    def test_large(self):
        m = family(64)
        self.assertEqual(
            (m.gaps, m.join, m.goal, m.ticks), (317045, 44441, 684947, 1901360)
        )
        i = 2**63 + 1
        self.assertIsNone(scan(m.stones(i - 1, i)))
        self.assertEqual(scan(m.stones(i, i), 80)[0], m.ticks)
        self.assertEqual(scan(m.stones(i - 1, i), 80)[0], m.ticks + 1)


if __name__ == "__main__":
    from time import perf_counter

    m = family(122)
    i = 2**121 + 1
    print(m.gaps, "gaps", m.goal, "blocks, join at", m.join)
    for precision in (24, 138):
        for j in (i, i - 1):
            start = perf_counter()
            print(
                precision,
                "places",
                scan(m.stones(j, i), precision),
                perf_counter() - start,
                "seconds",
            )
