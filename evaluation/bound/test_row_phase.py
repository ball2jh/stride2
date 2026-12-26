"""A one-tick penalty of unbounded min-plus rank. See ROW_PHASE.md."""

import unittest
from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import pairwise

from schedules import Leg, Row


@dataclass(frozen=True)
class Flight:
    """At maximum push, v' = a*v + b and x' = x + c*v + d."""

    a: Q
    b: Q
    c: Q
    d: Q

    def then(self, other):
        a, b, c, d = self.a, self.b, self.c, self.d
        return Flight(
            other.a * a,
            other.a * b + other.b,
            c + other.c * a,
            d + other.c * b + other.d,
        )

    def move(self, x, v):
        return x + self.c * v + self.d, self.a * v + self.b

    def cycle(self):
        v = self.b / (1 - self.a)
        return self.move(0, v)[0]


def maximum(lo, hi, spawn=False):
    """One pre-landing to the next, omitting the first move at spawn."""
    stones = [(0, 0), (4, lo), (8, hi), (12, 0)]
    row = Row(stones, exact=True)
    i = 0 if spawn else 1
    f = Flight(Q(1), Q(0), Q(0), Q(0))
    for k, r, _, _ in row.moves(Leg(i, i + 1, True)):
        f = f.then(Flight(k, k * r, Q(1), r))
    return f


OPEN = maximum(0, 0, True)
FLAT = maximum(0, 0)
UP = maximum(0, 1)
DOWN = maximum(1, 0)
PAIR = UP.then(DOWN)


def phases(block, n):
    """Indices for the implicit n by n comparison matrix without writing its rows."""
    x, v = OPEN.then(FLAT).move(0, 0)
    fixed = block.b / (1 - block.a)
    offset = x + block.c * (v - fixed) / (1 - block.a)
    distance = block.cycle()
    p, q = distance.as_integer_ratio()
    assert q >= 10000 * n
    inverse = pow(p, -1, q)
    for i in range(n):
        # Select an absolute phase in [4i/q, (4i+1)/q).
        m = q + ((4 * i - int(offset * q)) * inverse) % q
        r = (offset + m * distance) % 1
        # Put the final maximum just past the near edge.
        s = 1 + ((1 - int((r + Q(".76")) * q)) * inverse - 1) % q
        goal = int(r + s * distance + Q(".76"))
        yield m, r, s, goal


def flat_cases():
    """Four short prefixes and four suffixes, all level."""
    x, v = OPEN.move(0, 0)
    centers = [0, round(x)]
    for _ in range(62):
        x, v = FLAT.move(x, v)
        centers.append(round(x))
    for p, n, goal in ((4, 28, 122), (32, 31, 135), (29, 3, 14), (26, 6, 27)):
        yield (
            centers[: p + 1],
            [x - centers[p] for x in centers[p + 1 : p + n]] + [goal],
        )


def trial(row, repair):
    """Check all gates at maximum thrust, optionally after one small run."""
    end = len(row.stones) - 1
    x = v = Q(0)
    for i in range(end):
        leg = Leg(i, i + 1, True, int(repair and not i))
        for t, (k, r, lo, hi) in enumerate(row.moves(leg)):
            push = Q(".03") if repair and i == t == 0 else r
            assert push <= r
            x += v + push
            v = k * (v + push)
            if not lo <= x <= hi:
                # Only a shortfall at the last pre-landing gate proves a loss.
                assert not repair and i == end - 1 and t == 11 and x < lo
                return False
    return True


class RowPhase(unittest.TestCase):
    def test_crossed_endings(self):
        cases = list(flat_cases())
        for i, (prefix, _) in enumerate(cases):
            for j, (_, suffix) in enumerate(cases):
                centers = prefix + [prefix[-1] + d for d in suffix]
                self.assertEqual(centers[1], 3)
                self.assertTrue(all(y - x in (4, 5) for x, y in pairwise(centers[1:])))
                row = Row([(x, 0) for x in centers], exact=True)
                self.assertEqual(trial(row, False), i >= j)
                if i < j:
                    self.assertTrue(trial(row, True))

    def test_period(self):
        a, b, c = FLAT.a, FLAT.b, FLAT.c
        f, h = b / (1 - a), c / (1 - a)
        alpha = PAIR.a
        beta = PAIR.b + (alpha - 1) * f
        gamma = PAIR.c + h * (alpha - 1)
        constant = PAIR.d + PAIR.c * f + h * beta
        self.assertTrue(0 < a < Q(".2") and 0 < alpha < Q(".05"))
        self.assertGreater(beta * gamma, 0)
        self.assertGreater(FLAT.cycle().denominator, 10000 * 2**74)
        block = PAIR
        for n in range(1, 9):
            block = block.then(FLAT)
            error = gamma * beta * a**n / (1 - alpha * a**n)
            self.assertEqual(block.cycle(), n * FLAT.cycle() + constant + error)
            self.assertGreater(block.cycle().denominator, 10000 * 2**230)

    def test_phases(self):
        for block in (FLAT, PAIR.then(FLAT)):
            distance = block.cycle()
            q = distance.denominator
            cases = list(phases(block, 16))
            for i, (m, r, _, _) in enumerate(cases):
                self.assertTrue(q <= m < 2 * q)
                self.assertTrue(4 * i <= q * r < 4 * i + 1)
                for j, (_, _, s, goal) in enumerate(cases):
                    self.assertTrue(1 <= s <= q)
                    margin = r + s * distance + Q(".76") - goal
                    self.assertLess(abs(margin), Q(".001"))
                    self.assertGreater(abs(margin) * q, Q(".9"))
                    self.assertEqual(margin > 0, i >= j)

    def test_gates(self):
        x, v = OPEN.move(0, 0)
        self.assertTrue(Q("2.64") < x < Q("2.65"))
        x, v = FLAT.move(x, v)
        self.assertTrue(Q("6.64") < x < Q("6.65"))
        low, high = Q(".27"), Q(".31")
        self.assertTrue(low < v < high)
        for flight, minimum, maximum in (
            (UP, "3.25", "3.44"),
            (DOWN, "4.83", "5.06"),
            (FLAT, "4.20", "4.42"),
        ):
            for initial in (low, high):
                distance, speed = flight.move(0, initial)
                self.assertTrue(low < speed < high)
                self.assertTrue(Q(minimum) < distance < Q(maximum))
        row = Row([(0, 0)], exact=True)
        self.assertLess(5 * (row.speed + row.run[1]) + 2 * row.rim, 4)
        extra = Q(".02") * (1 + row.run[0] / (1 - row.air[0]))
        self.assertLess(extra, Q(".142"))
        self.assertLess(Q(".56") + Q(".01") + extra, row.rim)
        # On a rise, check the two post-launch moves including launch,
        # starting just before the preceding touchdown.
        x, v = Q(".5") + Q(".01") + extra, row.speed
        for k, r in (row.air, row.jump, row.air):
            x += v + r
            v = k * (v + r)
        self.assertLess(x, 3 - row.clear)


if __name__ == "__main__":
    unittest.main()
