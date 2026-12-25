"""Compare the two survivors per wall with tick-by-tick enumeration."""

import unittest
from fractions import Fraction as Q
from itertools import product
from random import Random

from separate import AIR, JUMP, UNIT
from walls import Wall, path


def play(state, ticks, wall, word):
    # Normal position, its incoming speed, and the previous wall position.
    n, v, t = state
    u = 0
    for (drag, radius), (a, b) in zip(ticks, word, strict=True):
        v += a * wall.sign * Q(radius, UNIT)
        u += b * Q(radius, UNIT)
        n += v
        t += u
        if wall.sign * (n - wall.face) >= 0:
            n, v = wall.face, 0
        v *= Q(drag, 1000)
        u *= Q(drag, 1000)
    if n == wall.face and wall.low <= t <= wall.high:
        return t, u, n


def exhaustive(stages):
    states = {(0, 0, 0)}
    for ticks, walls, words in stages:
        found = set()
        for state, wall, word in product(states, walls, words):
            for signs in product((-1, 1), repeat=len(ticks)):
                controls = [(s * a, b) for s, (a, b) in zip(signs, word)]
                end = play(state, ticks, wall, controls)
                if end is not None:
                    found.add(end)
        states = found
    return states


class Alternating(unittest.TestCase):
    def test_signed_words(self):
        rng = Random(81)
        wins = 0
        for _ in range(40):
            stages = []
            for i in range(4):
                # Keep every previous window between the next two walls.
                d = Q(10 + i, 100)
                walls = [Wall(s * d, s, -d, d) for s in (-1, 1)]
                moves = [(-1, 0), (0, 1), (0, -1), (Q(3, 5), Q(4, 5)), (Q(3, 5), Q(-4, 5))]
                words = rng.sample(list(product(moves, repeat=2)), 6)
                stages.append(([JUMP, AIR], walls, words))
            ends = exhaustive(stages)
            result = path((0, 0), stages)
            self.assertEqual(bool(ends), result is not None)
            if result:
                wins += 1
                state = (0, 0, 0)
                for (wall, word), (ticks, _, _) in zip(result, stages, strict=True):
                    state = play(state, ticks, wall, word)
                self.assertIn(state, ends)
        self.assertTrue(0 < wins < 40)

    def test_look_ahead_before_discarding(self):
        # The nearer arrival has no speed. The other coasts into the next
        # wall on its first tick and is still there after its second.
        tick = (1000, UNIT)
        slow = [(0, Q(3, 5)), (Q(4, 5), -Q(3, 5))]
        fast = [(1, 0), (0, Q(1, 2))]
        first = ([tick, tick], [Wall(Q(1, 2), 1, 0, 1)], [slow, fast])
        second = ([tick, tick], [Wall(1, 1, 0, 1)], [[(0, 0), (0, 0)]])
        self.assertEqual(path((0, 0), [first, second])[0][1], fast)

    def test_no_phantom_middle(self):
        # No word can reach the middle of this window.
        tick = (1000, UNIT)
        choices = [[(Q(3, 5), s * Q(4, 5))] for s in (-1, 1)]
        self.assertIsNone(path((0, 0), [([tick], [Wall(Q(1, 2), 1, 0, 0)], choices)]))
