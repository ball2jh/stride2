"""Run directly for 64 wandering rows and a repeated fork. An optional
directory saves the selected schedules refit to legal keys for replay.
"""

import sys
import unittest
from collections import Counter
from fractions import Fraction as Q
from importlib.util import find_spec
from pathlib import Path

from test_sections import AIR, JUMP, PLAN, check_replay, wandering

if find_spec("numpy") and find_spec("scipy"):
    import numpy as np
    from fragments import ZERO, Cut, Matcher, extract, graph, margins, plan, shortest
else:
    plan = None


def level(stones):
    """The same boxes and edge order as test_sections.course, without a net."""
    boxes = [(ZERO, ZERO)]
    edges = []
    for i, s in enumerate(stones):
        if i:
            radius = Q(".4") if i == len(stones) - 1 else Q(".76")
            boxes.append(((int(s.real), int(s.imag)), (radius, radius)))
        ticks = [AIR] * (i > 0) + [JUMP] + [AIR] * 10
        for j in range(i + 1, len(stones)):
            if stones[j].real - s.real >= 6:
                break
            if stones[j].real > s.real:
                edges.append((i, j, ticks))
    return graph(boxes, edges)


def diamonds(n):
    return [0j] + [6 * i + p for i in range(n) for p in (3 + 4j, 3, 6)]


def count_paths(out, cuts):
    matcher = Matcher(cuts)
    counts = [Counter() for _ in out]
    counts[0][matcher.transition(0, None)] = 1
    for i, edges in enumerate(out):
        for j, e in edges:
            assert j > i
            for k, ways in counts[i].items():
                end = matcher.transition(k, e)
                if end not in matcher.dead:
                    counts[j][end] += ways
    return sum(counts[-1].values())


def replay_controls(path, proof):
    """Recheck both coordinates at every window with the tick recurrence."""
    for axis in (0, 1):
        x = v = center = 0
        moves = iter(proof.controls)
        for _, e in path:
            for k, r in e.ticks:
                v += Q(r, 100000) * next(moves)[axis]
                x += v
                v *= Q(k, 1000)
            center += e.delta[axis]
            assert abs(center - x) <= e.after[axis]
        assert next(moves, None) is None


@unittest.skipUnless(plan, "NumPy and SciPy required")
class Fragments(unittest.TestCase):
    def test_revisit(self):
        # Back up, then reach the very same launch point with momentum.
        boxes = [(ZERO, ZERO), ((Q(-1, 20), 0), ZERO), ((Q(31, 10), 0), (Q(2, 5),) * 2)]
        run = [(546, 13000)]
        out = graph(boxes, [(0, 2, [JUMP] + [AIR] * 10), (0, 1, run), (1, 0, run)])
        path, proof, cuts = plan(out)
        self.assertEqual([i for i, _ in path], [1, 0, 2])
        self.assertEqual(len(cuts), 1)
        self.assertIsNone(cuts[0].pattern[0])
        self.assertEqual(cuts[0].word[0], path[-1][1])
        replay_controls(path, proof)

    def test_translate(self):
        out = level(diamonds(32))
        _, proof, cuts = plan(out)
        self.assertEqual(count_paths(out, ()), 2**32)
        self.assertEqual(count_paths(out, cuts), 1)
        self.assertLessEqual(len(cuts), 10)
        self.assertTrue(all(c.verified() for c in cuts))
        self.assertLessEqual(proof.upper, 1)
        # The same rules should reject translated copies beyond the training course.
        self.assertEqual(count_paths(level(diamonds(169)), cuts), 1)

    def test_wandering(self):
        for seed in (3, 31, 41):
            out = level(wandering(32, seed))
            self.assertEqual(len(shortest(out, ())), 16)
            path, proof, cuts = plan(out)
            self.assertEqual(len(path), 17)
            self.assertTrue(all(c.verified() for c in cuts))
            self.assertLessEqual(proof.upper, 1)
            replay_controls(path, proof)

    def test_two_axes(self):
        from turns import FIRST, RISE

        r = (Q(".80001"),) * 2
        out = graph(
            [(ZERO, ZERO), ((2, 1), r), ((0, 5), r)], [(0, 1, FIRST), (1, 2, RISE)]
        )
        path, proof, cuts = plan(out)
        self.assertIsNone(path)
        self.assertIsNone(proof)
        self.assertEqual(len(cuts), 1)
        self.assertTrue(cuts[0].verified())
        self.assertEqual(len(cuts[0].word), 2)
        path, proof, cuts = plan(out, slack=Q(".02"))
        self.assertGreater(proof.lower, 1)
        self.assertLess(proof.upper, Q("1.02"))
        replay_controls(path, proof)

    def test_shortest_violation(self):
        # Compare the linear scan with every pair of cuts. Include arbitrary
        # prices, non-square windows and both scheduled and absent resets.
        rng = np.random.default_rng(811)
        for _ in range(50):
            boxes = [(ZERO, ZERO)] + [
                (
                    tuple(map(int, rng.integers(-3, 4, 2))),
                    tuple(Q(int(x), 10) for x in rng.integers(0, 10, 2)),
                )
                for _ in range(8)
            ]
            out = graph(
                boxes,
                [
                    (i, i + 1, [(int(rng.choice([0, 546, 910])), 100000), (910, 2600)])
                    for i in range(8)
                ],
            )
            word = tuple(e for _, e in shortest(out, ()))
            p = rng.integers(-5, 6, (8, 2))
            winning = []
            for a in range(8):
                for b in range(a + 1, 9):
                    values = tuple(tuple(map(int, row)) for row in p[a:b])
                    prices = (ZERO,) + values if a else values
                    part = word[max(0, a - 1) : b]
                    need, cost = margins(part, prices)
                    if need > cost:
                        winning.append(b - a)
            found = extract(word, p.astype(float))
            if winning:
                self.assertTrue(found)
                self.assertLessEqual(len(found[0].word), min(winning) + 1)
            else:
                self.assertFalse(found)

    def test_long_failure(self):
        # The first w steps fit, and every interior span of w fits too.
        w = 16
        dx = 1 + Q(1, w)
        boxes = [(ZERO, ZERO)] + [((i * dx, 0), (1, 1)) for i in range(1, 2 * w + 1)]
        out = graph(boxes, [(i, i + 1, [(0, 100000)]) for i in range(2 * w)])
        word = tuple(e for _, e in shortest(out, ()))
        found = extract(word, np.tile([1.0, 0.0], (2 * w, 1)))
        self.assertEqual(len(found[0].word), w + 1)
        self.assertTrue(found[0].verified())
        self.assertFalse(Cut(word[:w], ((1, 0),) * w).verified())
        path, _, cuts = plan(out)
        self.assertIsNone(path)
        self.assertGreater(len(cuts[0].word), w)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_replay(self):
        stones = wandering(32, 41)
        path, _, _ = plan(level(stones))
        check_replay(stones, [stones[j] for j, _ in path])


def measure(folder=None):
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
    cold = Counter()
    for seed in range(65):
        stones = wandering(32, seed) if seed < 64 else diamonds(169)
        out = level(stones)
        path, proof, cuts = plan(out)
        assert all(c.verified() for c in cuts)
        assert proof.upper <= 1
        if seed < 64:
            assert len(path) == 17
            cold[len(cuts)] += 1
        else:
            assert count_paths(out, ()) == 2**169
            assert count_paths(out, cuts) == 1
        print(seed, len(path) * 12, float(proof.upper), [len(c.word) for c in cuts])
        if folder:
            text = check_replay(stones, [stones[j] for j, _ in path])
            (folder / f"{seed:02}.course").write_text(text)
    print("wandering cuts per course", cold)
    cuts = []
    warm = Counter()
    for seed in range(64):
        n = len(cuts)
        path, _, cuts = plan(level(wandering(32, seed)), cuts=cuts)
        assert len(path) == 17
        warm[len(cuts) - n] += 1
    print("new cuts in seed order", warm)


if __name__ == "__main__":
    measure(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
