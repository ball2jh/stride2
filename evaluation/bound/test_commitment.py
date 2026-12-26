"""Exact control release without knowing the next stone or the goal."""

import unittest
from copy import deepcopy
from random import Random

from commitment import Horizon, Pilot, advance, intersect, motion, trace
from deadlines import START, Deadlines, Q
from schedules import Row, grow, hull, pull
from seams import seams
from test_deadlines import generated
from test_transducer import course


def mixed(n):
    rng = Random(202)
    stones = [(0, 0)]
    for _ in range(n):
        stones.append((stones[-1][0] + rng.choice((3, 4)), rng.getrandbits(1)))
    return stones


def replay(stones, legs, pushes):
    # Rebuild all absolute moves from the original row with goal gates.
    row = Row(stones, exact=True)
    x = v = 0
    i = 0
    commands = iter(pushes)
    for leg in legs:
        assert leg.start == i and leg in [
            type(leg)(e.start, e.end, e.jump, leg.runs) for e in row.departures(i)
        ]
        assert i or leg.jump or leg.runs
        for k, r, a, b in row.moves(leg):
            u = next(commands)
            assert abs(u) <= r
            x += v + u
            v = k * (v + u)
            assert a <= x <= b
        i = leg.end
    assert i == len(stones) - 1 and next(commands, None) is None
    assert len(pushes) == Deadlines(stones).solve()[0]


def run(stones):
    reader = Horizon()
    pilot = Pilot()
    schedule = []
    pushes = []
    log = []
    for i, stone in enumerate(stones[1:], 1):
        goal = i == len(stones) - 1
        shared = reader.extend(stone, goal=goal)
        assert shared is not None
        if shared:
            schedule.extend(shared)
            pushes.extend(pilot.fix(motion(reader.stones, shared, goal), goal))
            log.append((i, shared[-1].end, len(pushes), len(pilot.pending)))
    replay(stones, schedule, pushes)
    return log


class Commitment(unittest.TestCase):
    def test_chains(self):
        # Compare with a full hull on every tick, including a gate
        # degenerating to a segment, then a point, then empty.
        rng = Random(222)
        for _ in range(32):
            p = q = START
            for i in range(45):
                k = Q(rng.choice((546, 910)), 1000)
                r = Q(rng.choice((26, 130, 327)), 1000)
                x, v = rng.choice(p)
                d = Q(rng.randrange(0, 15), 10)
                move = (k, r, x + v - d, x + v + d)
                p = advance(p, move)
                q = grow(q, move)
                self.assertEqual(hull(p), hull(q))
        for gate in (0, 0, 10):
            move = (Q(1), Q(1), gate, gate)
            p = advance(p, move)
            q = grow(q, move)
            self.assertEqual(hull(p), hull(q))
            if not p:
                break

    def test_forced_disagreement(self):
        for word, expected in (("001010101", 75), ("001010111", 82)):
            log = run(course(word))
            # The first move depends on stone 7. Nothing previously
            # emitted could be withdrawn.
            self.assertGreaterEqual(log[0][0], 7)
            self.assertEqual(log[-1][2], expected)

    def test_cut(self):
        stones = mixed(7)
        reader = Horizon()
        for s in stones[1:]:
            shared = reader.extend(s)
        self.assertEqual(shared[-1].end, 6)
        moves = list(motion(stones, shared, False))
        pilot = Pilot()
        pushes = pilot.fix(moves)
        self.assertEqual((len(pushes), len(moves)), (42, 70))
        target = trace(START, moves)
        self.assertEqual(trace([pilot.state], pilot.pending), target)

        # Even two extremal requests at the exact same final position
        # force disjoint position intervals one tick later.
        self.assertEqual(target[0][0], target[-1][0])
        requests = []
        for point in (target[0], target[-1]):
            q = [point]
            for move in reversed(moves[43:]):
                q = pull(q, move)
            requests.append(intersect(trace(START, moves[:43]), q))
        a, b = requests
        self.assertLess(max(x for x, _ in a), Q(13331, 1000))
        self.assertGreater(min(x for x, _ in b), Q(13331, 1000))
        for dx, y in ((2, 0), (3, 1), (4, 0), (5, 0)):
            branch = deepcopy(reader)
            legs = branch.extend((stones[-1][0] + dx, y), goal=True)
            more = deepcopy(pilot).fix(motion(branch.stones, legs, True), True)
            replay(branch.stones, shared + legs, pushes + more)

    def test_impossible(self):
        reader = Horizon()
        self.assertIsNone(reader.extend((7, 0)))
        self.assertIsNone(Horizon().extend((6, 1), goal=True))
        with self.assertRaises(ValueError):
            Horizon().extend((1, 0))


if __name__ == "__main__":
    for stones in (mixed(32), generated(202, 32)):
        assert not list(seams(stones))
        print(run(stones), flush=True)
