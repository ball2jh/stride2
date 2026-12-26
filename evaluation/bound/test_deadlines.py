"""Run as a script to reproduce the long rows in FINDINGS.md."""

import unittest
from itertools import product

from deadlines import START, Deadlines, Q, compress, meet, outer
from schedules import Leg, Region, Row, hull
from test_schedules import branch, check_path, course


def generated(seed, gaps):
    return [
        tuple(map(int, s.split()[1:3]))
        for s in course(gaps, seed, "gap", "two")
        if not s.startswith("fill")
    ]


class DeadlineTests(unittest.TestCase):
    def test_contacts(self):
        line = [(0, 0), (1, 0)]
        self.assertFalse(meet(START, [(1, 0)]))
        self.assertFalse(meet(line, [(2, 0), (3, 0)]))
        self.assertFalse(meet(line, [(0, 1), (1, 1)]))
        self.assertFalse(meet(line + [(0, 0)], [(2, 0)]))
        self.assertTrue(meet(START, line))
        self.assertTrue(meet(line, [(1, 0), (1, 1)]))
        self.assertTrue(meet(line, [(Q(1, 2), -1), (Q(1, 2), 1)]))

    def test_tiny_hole(self):
        # Snapping these eight points together fills in the origin.
        # The compressed cover must still exclude it and contain all eight.
        d = Q(1, 10**12)
        points = [(x * d, y * d) for x, y in product((-1, 0, 1), repeat=2) if x or y]
        self.assertTrue(meet(START, outer(points)))
        kept = compress(START, [[q] for q in points])
        self.assertLessEqual(len(kept), 4)
        self.assertTrue(all(not meet(START, p) for p in kept))
        self.assertTrue(all(any(meet([q], p) for p in kept) for q in points))

    def test_edge_cover(self):
        p = hull((Q(x), Q(v)) for x, v in [(0, 0), (2, 1), (1, 3)])
        pieces = [[(Q(i), Q(-1)), (Q(i), Q(-2))] for i in range(-5, 6)]
        kept = compress(p, pieces)
        self.assertTrue(all(not meet(p, q) for q in kept))
        self.assertTrue(
            all(any(Region(q).covers(Region(r), 0) for q in kept) for r in pieces)
        )

    def test_short_rows(self):
        for choices in product(product((2, 3), (0, 1)), repeat=2):
            stones = [(0, 0)]
            for dx, y in choices:
                stones.append((stones[-1][0] + dx, y))
            row = Row(stones, exact=True)
            expected, _ = row.solve()
            solver = Deadlines(stones)
            result = solver.solve()
            check_path(row, result)
            self.assertEqual(expected[0], result[0], stones)
            self.assertIsNone(solver.try_time(result[0] - 1))

    def test_runups(self):
        self.assertEqual(Deadlines([(0, 0)]).solve(), (0, ()))
        self.assertIsNone(Deadlines([(0, 0), (7, 0)]).solve())
        self.assertEqual(
            Deadlines([(0, 0), (2, 0), (5, 0)]).solve(), (17, (Leg(0, 2, True, 5),))
        )
        a = Deadlines([(0, 0), (2, 1), (4, 0)])
        self.assertEqual(a.lower(), 15)
        self.assertIsNone(a.try_time(15))
        self.assertEqual(a.solve(), (16, (Leg(0, 1, True, 1), Leg(1, 2, False, 1))))
        self.assertGreater(a.work.repairs, 0)

    def test_branching(self):
        stones = branch(3)
        solver = Deadlines(stones)
        self.assertEqual(solver.lower(), 108)
        result = solver.solve()
        check_path(Row(stones, exact=True), result)
        self.assertEqual(result[0], 108)
        self.assertEqual(solver.work.repairs, 0)


def measure(name, stones):
    solver = Deadlines(stones)
    answer = solver.solve()
    check_path(Row(stones, exact=True), answer)
    print(name, solver.lower(), answer[0], solver.work, flush=True)


if __name__ == "__main__":
    measure("branches", branch(65))
    for seed in range(200, 208):
        measure(seed, generated(seed, 128))
    for n in (256, 512, 1024):
        measure(n, generated(202, n))
