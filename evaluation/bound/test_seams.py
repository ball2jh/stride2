"""Check the exact product at every allowed entrance and exit."""

import sys
import unittest
from itertools import product
from pathlib import Path
from random import Random
from time import perf_counter

from contacts import falls
from deadlines import Deadlines, meet, outside
from schedules import Region, Row, hull
from seams import (
    BOX,
    RIM,
    SPEED,
    Q,
    envelope,
    exits,
    flight,
    seams,
    section,
    shift,
    solve,
)
from test_row_phase import FLAT, OPEN, flat_cases
from test_schedules import check_path


def common(count):
    jump = flight(((0, 0), (3, 0)), True, 0)
    shared = BOX
    for points, launch in exits():
        incoming = flight(points, launch)
        d = points[-1][0]
        lo = -Q(13, 10) if launch else Q(84, 100)
        domain = hull(incoming.before(shift(BOX, d), (lo, Q(13, 10), SPEED)))
        for p in domain:
            q = shift(incoming.arrive([p]), -d)
            for _ in range(count):
                q = shift(jump.arrive(q), -3)
            q = hull(q)
            assert len(q) >= 3
            for a, b in zip(q, q[1:] + q[:1]):
                shared = outside(shared, b, a)
                assert len(shared) >= 3
    return shared


class Seams(unittest.TestCase):
    def test_product(self):
        shared = common(3)
        self.assertEqual(len(shared), 8)
        self.assertTrue(Region(envelope()).covers(Region(shared), 0))
        for points, launch in exits():
            for r in range(18):
                edge = flight(points, launch, r)
                outer = edge.arrive(envelope())
                if outer:
                    inner = edge.arrive(shared)
                    self.assertTrue(
                        inner and Region(inner).covers(Region(outer), 0),
                        (points, launch, r),
                    )

    def test_speed(self):
        # Pre-touchdown cap, including launch with up to .33 already
        # carried into the jump. The departure moves preserve .33.
        row = Row([(0, 0)], exact=True)
        self.assertEqual((RIM, SPEED), (row.rim, row.speed))
        self.assertLess(RIM + SPEED + row.run[1], Q(13, 10))
        cap = Q(315, 1000)
        for jump, ticks in ((True, 9), (True, 12), (True, 14), (False, 5)):
            v = SPEED
            for i in range(ticks - 1):
                k, r = row.air if i else row.jump if jump else row.run
                v = k * (v + r)
            self.assertLess(v, cap)
        self.assertLess(2 * RIM + 5 * (SPEED + row.run[1]), 4)
        for mode in (row.air, row.run):
            self.assertLess(mode[0] * (cap + mode[1]), cap)
            v = cap
            distance = 2 * RIM
            for k, r in (mode, row.jump, *([row.air] * 10)):
                distance += v + r
                v = k * (v + r)
            self.assertLess(distance, 6)

    def test_short(self):
        for dy, first, last in product((0, 1), (3, 4), (3, 4)):
            stones = (
                [(0, 0)]
                + [(first + 3 * i, dy) for i in range(4)]
                + [(first + 9 + last, dy)]
            )
            self.assertEqual(list(seams(stones)), [1])
            ans = solve(stones)
            check_path(Row(stones, exact=True), ans)
            expected, _ = Row(stones, exact=True).solve()
            self.assertEqual(ans[0], expected[0])

    def test_phase_reset(self):
        # See ROW_PHASE.md. The last flat of every long prefix gives
        # this speed range. One extra jump erases all their penalties.
        for v in (Q(27, 100), Q(31, 100)):
            self.assertTrue(Q(287, 1000) < FLAT.move(0, v)[1] < Q(296, 1000))
        edge = flight(((0, 0), (4, 0)), True, 0)
        target = [(Q(18, 100), Q(275, 1000))]
        for x, v in product((-1, 1), (287, 296)):
            p = [(Q(x, 1000), Q(v, 1000))]
            self.assertTrue(meet(shift(edge.arrive(p), -4), target))
        row = Row([(0, 0)], exact=True)
        k = row.air[0]
        loss = Q(21, 1000) * (1 + k + k * row.jump[0] / (1 - k))
        self.assertGreater(Q(179, 1000) - loss, Q(22, 1000))
        lead = Q(181, 1000)
        self.assertLess(Q(56, 100) + lead, RIM)
        x, v = Q(1, 2) + lead, SPEED
        for k, r in (row.air, row.jump, row.air):
            x += v + r
            v = k * (v + r)
        self.assertLess(x, 3 - row.clear)

    def test_short_phase_reset(self):
        # These four prefixes lie outside the long construction's
        # small residual box. Find the same state from each one and
        # check each suffix once. That proves all sixteen splices.
        edge = flight(((0, 0), (4, 0)), True, 0)
        target = (Q(42, 100), Q(28, 100))
        row = Row([(0, 0)], exact=True)
        for prefix, suffix in flat_cases():
            x, v = OPEN.move(0, 0)
            for _ in prefix[2:]:
                x, v = FLAT.move(x, v)
            p = [(Q(x) - prefix[-1], Q(v))]
            self.assertTrue(meet(shift(edge.arrive(p), -4), [target]))
            x, v = target
            for center in suffix:
                x, v = FLAT.move(x, v)
                self.assertLess(abs(x - center), RIM)
            self.assertLess(abs(x + v + row.air[1] - suffix[-1]), RIM)

    def test_compulsory(self):
        low = [(3 * i, 0) for i in range(6)]
        high = [(x, 1) for x, _ in low]
        for stones in (
            low[:-1],
            low[1:],
            [(0, 1)] + low[1:],
            high[:-1] + [(15, 0)],
            [(1, 0)] + low[1:],
            low[:-1] + [(14, 0)],
            [(-2, 0)] + low,
            low + [(17, 0)],
        ):
            self.assertEqual(list(seams(stones)), [])
        self.assertEqual(list(seams([(3 * i, 0) for i in range(11)])), [1, 5])

    def test_sections(self):
        # Adjacent cuts share a flight. The second example has a five-block
        # rise in the middle section of the first failed long trial.
        bad = [(0, 0), (4, 1), (7, 0), (12, 1), (15, 0), (19, 1)]
        blocked = (
            [(3 * i, 0) for i in range(4)]
            + [(12 + x, h) for x, h in bad]
            + [(31 + 3 * i, 1) for i in range(1, 5)]
        )
        self.assertEqual(list(seams(blocked)), [1, 9])
        self.assertIsNone(solve(blocked))
        for stones in (
            [(0, 0)],
            [(0, 0), (7, 1)],
            [(3 * i, 0) for i in range(11)],
            irregular(2, 202),
            irregular(2, 9),
            blocked,
        ):
            answer = solve(stones)
            self.assertEqual(solve(stones, trace=False), answer and answer[0])
            full = Deadlines(stones).solve()
            self.assertEqual(answer and answer[0], full and full[0])
            if answer:
                check_path(Row(stones, exact=True), answer)


def irregular(n, seed):
    rng = Random(seed)
    stones = [(0, 0)]
    for _ in range(n):
        y = rng.getrandbits(1)
        for d, h in [
            (4, y),
            (3, y),
            (3, y),
            (3, y),
            (4, 1),
            (3, rng.getrandbits(1)),
            (rng.choice((2, 3, 4)), rng.getrandbits(1)),
            (3, 0),
        ]:
            stones.append((stones[-1][0] + d, h))
    return stones


def measure():
    stones = irregular(125000, 202)
    section.cache_clear()
    start = perf_counter()
    ticks, path = solve(stones)
    print(
        ticks,
        "ticks in",
        perf_counter() - start,
        "seconds",
        section.cache_info(),
        flush=True,
    )
    count = i = 0
    for e in path:
        assert e.start == i and e.end > i
        count += e.runs + falls(e.jump, 0)[stones[e.end][1] - stones[i][1]]
        i = e.end
    assert count == ticks and i == len(stones) - 1
    assert solve(stones, trace=False) == ticks
    print(
        stones[-1][0],
        "blocks",
        len(path),
        "legs",
        sum(e.runs for e in path),
        "runs",
        sum(not e.jump for e in path),
        "falls",
    )
    section.cache_clear()
    for p, _ in flat_cases():
        for _, q in flat_cases():
            xs = p + [p[-1] + d for d in (3, 6, 9)] + [p[-1] + 9 + d for d in q]
            stones = [(x, 0) for x in xs]
            assert list(seams(stones)) == [len(p) - 1]
            assert solve(stones)[0] == 12 * (len(xs) - 1)
    print("16 splices", section.cache_info())


if __name__ == "__main__":
    measure()
    if len(sys.argv) > 1:
        import seams as machine
        from test_transducer import record

        folder = Path(sys.argv[1])
        folder.mkdir(parents=True, exist_ok=True)
        for n in (4, 16, 32):
            for seed in range(8):
                path = folder / f"{n}-{seed}.course"
                print(path, record(machine, irregular(n, seed), path), flush=True)
