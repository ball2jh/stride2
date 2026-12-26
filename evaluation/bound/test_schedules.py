"""Compare backward suffixes with forward enumeration. Run as a script
to measure the two-height rows after removing roofs and sideways motion.
"""

import unittest
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from schedules import Leg, Region, Row, grow, hull
from test_roofs import PLAN, course, number, replay


def trace(poly, moves):
    for move in moves:
        poly = grow(poly, move)
        if not poly:
            break
    return poly


def exhaustive(row, runs, first_only=False):
    # No dominance tests or merging, even at equal times.
    arrivals = [[] for _ in row.stones]
    arrivals[0].append((0, [(0, 0)]))
    for i, batch in enumerate(arrivals):
        for ticks, p in batch:
            if first_only and ticks > min(t for t, _ in batch):
                continue
            for edge in row.departures(i):
                for d in range(runs + 1):
                    if not (i or d or edge.jump):
                        continue
                    leg = Leg(i, edge.end, edge.jump, d)
                    moves = list(row.moves(leg))
                    q = trace(p, moves)
                    if q:
                        arrivals[leg.end].append((ticks + len(moves), q))
    return min((t for t, _ in arrivals[-1]), default=None)


def check_path(row, result):
    ticks, path = result
    moves = []
    i = 0
    for leg in path:
        assert leg.start == i and (i or leg.jump or leg.runs)
        moves.extend(row.moves(leg))
        i = leg.end
    assert i == len(row.stones) - 1 and len(moves) == ticks
    assert trace([(0, 0)], moves)


# Three jumps per section. Fit a launch, five air headings together,
# then six together per jump. Aim to leave at the center at speed .25.
# Measure from east. The first section starts at rest.
ANGLES = [
    [-28.7266, 56.11, -12.2992, -7.7133, -4.25, -10.3455, 11.5508, 52.4917, -26.3986],
    [-36.2816, 86.3166, -74.4893, 15.1399, 5.3951, -1.6161, 3.4527, 52.2343, -25.2072],
    [1.0917, 5.3999, -76.3403, 60.2982, -42.4713, -48.7311, 16.6055, 36.445, -17.5993],
]


def keys(section):
    for i in (0, 3, 6):
        a, b, c = ANGLES[section][i : i + 3]
        yield f"wrj{a-90:.4f}"
        yield f"war{b-45:.4f}"
        yield from ["war"] * 4
        yield f"war{c-45:.4f}"
        yield from ["war"] * 5


def branching_course(choices):
    sections = [0] + list(choices)
    word = ",".join(key for i in sections for key in keys(i))
    lines = [f"# best {36*len(sections)} {word}", "start 0 0 0"]
    for i in range(len(sections)):
        for j in (2, 4, 6, 10):
            role = "goal" if j == 10 and i + 1 == len(sections) else "stone"
            lines.append(f"{role} {10*i+j} 0 0")
    return "\n".join(lines) + "\n"


def branch(n):
    return [(0, 0)] + [(10 * i + x, 0) for i in range(n) for x in (2, 4, 6, 10)]


class Schedules(unittest.TestCase):
    def test_interchangeable_skips(self):
        row = Row(branch(1), exact=True)
        # After every third jump hit the same post-landing state.
        v = Q(1, 4)
        for first, speed in [(1, 0), (1, v), (2, v)]:
            legs = [Leg(0, first, True), Leg(first, 3, True), Leg(3, 4, True)]
            p = trace([(0, speed)], (move for leg in legs for move in row.moves(leg)))
            self.assertTrue(Region(p).covers(Region([(10, v)]), 0))
        # Even a running approach cannot reach the stone six ahead.
        # Use the actual drag on the move which leaves the edge.
        cap = Q(".30")
        for k, r in (row.air, row.run):
            u = cap + r
            distance = u + 2 * row.rim
            speed = k * u
            self.assertLess(speed, cap)
            for k, r in [row.jump] + [row.air] * 10:
                distance += speed + r
                speed = k * (speed + r)
            self.assertLess(distance, 6)
            self.assertLess(speed, cap)

    def test_run_relation(self):
        row = Row([(0, 0)], exact=True)
        w, v = row.rim, row.speed
        k, r = row.run
        move = (k, r, -w, w)
        box = hull(product((-w, w), (-v, v)))
        # A first step must be able to remain over the stone. Cut the
        # two corners where braking at full strength would still fail.
        domain = hull(
            [
                (s * x, s * u)
                for s in [-1, 1]
                for x, u in [(w, r), (w + r - v, v), (-w, v)]
            ]
        )
        self.assertEqual(len(domain), 6)
        endpoints = trace(box, [move] * 16)
        self.assertEqual(len(set(endpoints)), 16)
        for start in domain:
            reachable = trace([start], [move] * 16)
            self.assertTrue(Region(reachable).covers(Region(endpoints), 0))
        # This particular endpoint still cannot be reached in 15 or less.
        target = max(endpoints)
        self.assertEqual(target[0], w)
        self.assertGreater(target[1], Q(".1531"))
        p = [(w + r - v, v)]
        for _ in range(15):
            p = grow(p, move)
            self.assertFalse(Region(p).covers(Region([target]), 0))
        self.assertLess(max(p)[1], Q(".1523"))

    def test_speed_cap(self):
        row = Row([(0, 0)], exact=True)
        # The landing tick and every supported run preserve the cap.
        for k, r in [row.air, row.run]:
            self.assertLess(k * (row.speed + r), row.speed)
        for jump, ticks in [(True, 9), (True, 12), (True, 14), (False, 5)]:
            v = row.speed
            distance = 0
            for i in range(ticks - 1):
                k, r = row.air if i else row.jump if jump else row.run
                distance += v + r
                v = k * (v + r)
            self.assertLess(v, row.speed)
            span = 2 * row.rim + row.speed + row.run[1] + distance
            self.assertLess(span, 7 if jump else 4)

    def test_short_rows(self):
        for gaps in product(product((2, 3), (0, 1)), repeat=3):
            stones = [(0, 0)]
            for dx, y in gaps:
                stones.append((stones[-1][0] + dx, y))
            row = Row(stones)
            result, _ = row.solve(max_runs=2)
            self.assertEqual(result and result[0], exhaustive(row, 2), stones)
            if result:
                check_path(row, result)

    def test_later_is_faster(self):
        row = Row([(0, 0), (2, 1), (4, 0)], exact=True)
        self.assertEqual(exhaustive(row, 3, first_only=True), 17)
        result, _ = row.solve()
        self.assertEqual(result, (16, (Leg(0, 1, True, 1), Leg(1, 2, False, 1))))
        check_path(row, result)

    def test_fifth_run(self):
        row = Row([(0, 0), (2, 0), (5, 0)], exact=True)
        self.assertEqual(exhaustive(row, 4), 24)
        result, _ = row.solve()
        self.assertEqual(result, (17, (Leg(0, 2, True, 5),)))
        check_path(row, result)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_interleaved(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "branches.course"
            for choices in [[1] * 64, [2] * 64, [1, 2] * 32, [2, 1] * 32] + [
                Random(seed).choices((1, 2), k=64) for seed in range(4, 16)
            ]:
                text = branching_course(choices)
                path.write_text(text)
                rows = replay(path, text.split()[3])
                self.assertEqual([int(s[0]) for s in rows if s[10] == "1"], [2340])
                self.assertEqual(
                    [int(s[0]) for s in rows if s[7] == "1"], list(range(12, 2341, 12))
                )
                for i, j in enumerate([1] + choices):
                    for tick, x in [(11, 4 if j == 2 else 2), (23, 6), (35, 10)]:
                        self.assertLess(
                            abs(number(rows[36 * i + tick - 1][1]) - 0.5 - 10 * i - x),
                            0.8,
                        )

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_sideways_skip(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "up.course"
            path.write_text("start 0 0 0\nstone 2 1 0\ngoal 4 0 0\n")
            over = replay(path, "war-45,wrj-90,war-45" + ",war" * 13)
            around = replay(path, "war,war,war,wrj-68.57936,war-77.97003" + ",war" * 10)
            self.assertEqual([int(s[0]) for s in over if s[7] == "1"], [1, 10, 11, 16])
            self.assertEqual([int(s[0]) for s in around if s[7] == "1"], [1, 2, 3, 15])
            self.assertEqual((over[-1][10], around[-1][10]), ("1", "1"))
            self.assertGreater(number(around[10][3]), 1.3)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_turn_first(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "skip.course"
            path.write_text("start 0 0 0\nstone 2 0 0\ngoal 5 0 0\n")
            for yaw, win in [(0, True), (-45, False), (35, False)]:
                word = f"war{yaw},war-45,war,war,war-45,wrj-90" + ",wr" * 11
                rows = replay(path, word)
                self.assertEqual(
                    [int(s[0]) for s in rows if s[10] == "1"], [17] if win else []
                )
                self.assertEqual(rows[4][7] == "1", yaw != -45)
                if win:
                    self.assertGreater(number(rows[4][1]), 1.3)
                    self.assertTrue(all(s[7] == "0" for s in rows[5:16]))


if __name__ == "__main__":
    row = Row(branch(65))
    result, counts = row.solve()
    check_path(row, result)
    print("branches", result[0], sum(counts), max(counts), flush=True)
    for seed in range(200, 208):
        stones = [
            tuple(map(int, s.split()[1:3]))
            for s in course(128, seed, "gap", "two")
            if not s.startswith("fill")
        ]
        row = Row(stones)
        result, counts = row.solve()
        check_path(row, result)
        print(seed, result[0], sum(counts), max(counts), flush=True)
