"""Can one open-floor timing reproduce every endpoint of another?

    python -m unittest discover -s evaluation/bound -p test_timings.py
    python evaluation/bound/test_timings.py    # include the 72-tick count

From rest, real push discs, no clipping, resets or intermediate windows.
See FINDINGS.md for why a scalar support comparison works for turns too.
"""

import unittest
from fractions import Fraction
from itertools import combinations, product

RUN = ((546, 13000),)
JUMP = ((546, 32740),) + ((910, 2600),) * 11
UNIT = 100000


def extend(columns, steps):
    # All columns share denominator UNIT * 1000 ** ticks. Each is the
    # (position, velocity) response to one full push along either axis.
    scale = 1000 ** len(columns)
    for drag, radius in steps:
        columns = [((x + v) * 1000, v * drag) for x, v in columns]
        columns.append((scale * radius * 1000, scale * radius * drag))
        scale *= 1000
    return columns


def flight(word):
    return extend([], sum((RUN if c == "r" else JUMP for c in word), ()))


def support(columns, x, v):
    return sum(abs(x * w - v * y) for y, w in columns)


def covers(a, b, numerator=1, denominator=1):
    """Can timing a, enlarged by numerator/denominator, cover timing b?"""
    # As the normal (-v,x) turns through the edge normals of a, each
    # column of b switches sign just once. Both lists have rising v/x.
    ax, av = map(sum, zip(*a))
    bx, bv = map(sum, zip(*b))
    j = 0
    for x, v in a:
        while j < len(b):
            y, w = b[j]
            if x * w >= v * y:
                break
            bx -= 2 * y
            bv -= 2 * w
            j += 1
        if (x * av - v * ax) * numerator < (x * bv - v * bx) * denominator:
            return False
        ax -= 2 * x
        av -= 2 * v
    return True


def frontier(ticks):
    """Keep precisely the schedules no other single schedule covers."""
    layers = [[[]]]
    for t in range(1, ticks + 1):
        runs = [extend(a, RUN) for a in layers[-1]]
        if t < 12:
            layers.append(runs)
            continue
        jumps = [extend(a, JUMP) for a in layers[-12]]
        # Identical suffixes cancel in the support inequality. Compare
        # only different endings. A run cannot match a jump's top speed.
        assert max(sum(v for x, v in a) for a in runs) < min(
            sum(v for x, v in a) for a in jumps
        )
        # Try the normal perpendicular to the launch column first.
        x, v = jumps[0][-12]
        ranked = sorted(((support(a, x, v), a) for a in jumps), reverse=True)
        keep = jumps.copy()
        for b in runs:
            need = support(b, x, v)
            for score, a in ranked:
                if score < need:
                    keep.append(b)
                    break
                if covers(a, b):
                    break
            else:
                keep.append(b)
        layers.append(keep)
        layers[t - 12] = None
    return layers[-1]


def sampled():
    # Survivors of study/sets:scratch/convex/domin.py, open floor,
    # 72 ticks, 25 x 25 directions, tolerance 1e-9.
    yield flight("j" * 6)
    for i in range(4, 12):
        yield flight("r" * i + "j" * 5 + "r" * (12 - i))
    for end in (0, 1):
        for i in range(6, 12 - end):
            yield flight("r" * i + "j" * 4 + "r" * (12 - i - end) + "j" + "r" * end)


class Timings(unittest.TestCase):
    def test_four_steering_vectors(self):
        # A group shares one push as a fraction of each tick's radius.
        # Check the best fixed partition, allowing every possible turn.
        for n, best, lower in [(9, (1, 3, 6), 104504), (12, (2, 5, 8), 104869)]:
            full = extend([], JUMP[:n])

            def loss(cuts, full=full, n=n):
                grouped = [
                    tuple(map(sum, zip(*full[i:j])))
                    for i, j in zip((0, *cuts), (*cuts, n))
                ]
                return max(
                    Fraction(support(full, x, v), support(grouped, x, v))
                    for x, v in grouped
                )

            factor, cuts = min((loss(c), c) for c in combinations(range(1, n), 3))
            self.assertEqual(cuts, best)
            self.assertLess(lower, factor * 100000)
            self.assertLess(factor * 100000, lower + 1)

    def test_sweep(self):
        for a, b in product(frontier(24), repeat=2):
            for n, d in ((1, 1), (11, 10)):
                self.assertEqual(
                    covers(a, b, n, d),
                    all(n * support(a, x, v) >= d * support(b, x, v) for x, v in a),
                )

    def test_count(self):
        self.assertEqual(len(frontier(36)), 118)
        self.assertEqual(len(frontier(38)), 156)

    def test_missed_turn(self):
        columns = flight("rrrrrjjjrrrrrrrjj")
        # Forty pushes east, six south, then twenty-six west.
        score = sum(
            s * (x - 556 * v)
            for (x, v), s in zip(columns, [1] * 40 + [0] * 6 + [-1] * 26, strict=True)
        )
        scale = UNIT * 1000**72
        self.assertGreater(Fraction(score, scale), Fraction("162.737"))
        old = list(sampled())
        self.assertEqual(len(old), 20)
        best = max(support(a, 556, 1) for a in old)
        self.assertLess(Fraction(best, scale), Fraction("161.571"))

    def test_extra_strength(self):
        b = flight("rrrrjjjjrrrrrrjrr")
        self.assertFalse(any(covers(a, b, 103002, 100000) for a in sampled()))


if __name__ == "__main__":
    labels = frontier(72)
    print(len(labels), "undominated schedules", flush=True)
    assert len(labels) == 6062
    old = list(sampled())
    for b in labels:
        assert any(covers(a, b, 103003, 100000) for a in old)
    print("The 20 sampled schedules cover all endpoints with 3.003% extra push.")
