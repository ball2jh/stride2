"""A 64-rise certificate, independent of the choices in the replay.

Run this file directly to print a course with a route for Stride.
"""

import unittest
from cmath import exp
from math import asin, degrees, floor, pi
from pathlib import Path

from contacts import START, check, falls, graph, potential, read

JUMPS = Path(__file__).resolve().parents[1] / "challenges/jumps"


def braid(n):
    """The closed form assigns a price to every block, even off the route."""
    label = {None: 0, START: 1, (3, 1, 0): 10, (7, 0, 0): 24}
    for i in range(n):
        x, t = 7 + 15 * i, 24 + 44 * i
        for z in (-1, 1):
            label[x + 4, i + 1, z] = t + 9
            label[x + 8, i + 1, z] = t + 21
        label[x + 4, i, 0] = t + 12
        label[x + 8, i, 0] = t + 23
        label[x + 12, i, 0] = t + 35
        label[x + 15, i + 1, 0] = t + 44
    return set(label) - {None}, (7 + 15 * n, n, 0), label


def route(early, side):
    """Aim at the high lane on the first or second jump of each group.

    This is only a proposal. Launch and air pushes share a heading, so
    opposing headings give the center of the circle of possible endpoints.
    Coast briefly to leave room for the following rise.
    """
    p = v = 0j
    keys = []

    def leg(n, x, z, coast=False):
        nonlocal p, v

        def advance(angle, skip, emit=False):
            q, u = p, v
            for j in range(n):
                if n == 1:
                    push, key, offset = 0.13, "war", 45
                elif j == 0:
                    push, key, offset = 0.3274, "wrj", 90
                else:
                    push, key, offset = (0.026 if j > skip else 0), "war", 45
                u += push * exp(1j * angle)
                if emit:
                    keys.append(
                        key + str(round(degrees(angle) - offset, 5)) if push else "x"
                    )
                q += u
                u *= 0.546 if j == 0 else 0.91
            return q, u

        center = (advance(0, 0)[0] + advance(pi, 0)[0]) / 2

        def aim(skip):
            radius = (advance(0, skip)[0] - center).real
            angle = asin((z - center.imag) / radius)
            return abs(advance(angle, skip)[0].real - x - 0.62), angle, skip

        _, angle, skip = min(aim(k) for k in range(7 if coast else 1))
        p, v = advance(angle, skip, True)

    leg(1, 0, 0)
    leg(9, 3, 0)
    leg(14, 7, 0)
    for i, first in enumerate(early):
        x = 7 + 15 * i
        leg(9 if first else 12, x + 4, 0.4 * side if first else 0)
        leg(12 if first else 9, x + 8, 0.4 * side)
        leg(14, x + 12, 0, True)
        leg(9, x + 15, 0, True)
    return keys


def course(early, side=1):
    blocks, goal, _ = braid(len(early))
    keys = route(early, side)
    lines = [f"# best {len(keys)} {','.join(keys)}"]
    for b in sorted(blocks):
        kind = "start" if b == START else "goal" if b == goal else "stone"
        lines.append(f"{kind} {b[0]} {b[1]} {b[2]}")
    return "\n".join(lines) + "\n"


class Contacts(unittest.TestCase):
    def test_closed_form(self):
        blocks, goal, label = braid(64)
        edges, wins = graph(blocks, goal)
        self.assertEqual(check(edges, wins, label), 2840)
        self.assertEqual(potential(edges, wins, 4096), label)
        label[goal] += 1
        with self.assertRaises(ValueError):
            check(edges, wins, label)

    def test_break_the_certificate(self):
        blocks, goal, label = braid(2)
        # With a closer stone the projected player can walk off and drop.
        blocks.add((5, 1, 0))
        edges, wins = graph(blocks, goal)
        self.assertLess(check(edges, wins, potential(edges, wins, 4096)), label[goal])

    def test_replays_need_distinct_schedules(self):
        def launches(first):
            return [i for i, k in enumerate(route([first], 1), 1) if "j" in k]

        self.assertEqual(launches(True), [2, 11, 25, 34, 46, 60])
        self.assertEqual(launches(False), [2, 11, 25, 37, 46, 60])

    def test_course_bounds(self):
        for name, lower in [
            ("chain/three-staircases", 153),
            ("chain/braided-stairs", 153),
            ("chain/stairs-up-gap-2", 46),
            ("basic/ceiling", 7),
            ("basic/stair-fork", 18),  # The actual turn needs 19.
        ]:
            edges, wins = graph(*read(JUMPS / (name + ".course")))
            self.assertEqual(check(edges, wins, potential(edges, wins, 4096)), lower)

    def test_integer_crossings(self):
        # Compare all six arcs with binary64 gravity at every starting
        # height. This checks flight times given the assumed collision,
        # not completeness of the contact graph.
        for jump, stop in [
            (False, 0),
            (True, 0),
            (True, -1),
            (True, 1),
            (True, 2),
            (True, 5),
        ]:
            arc = falls(jump, stop)
            for base in range(-64, 320):
                y = base + 1.0
                v = 0.41999998688697815 if jump else -0.0784000015258789
                for tick in range(1, 200):
                    old = y
                    if tick == abs(stop):
                        height = 1.5 if stop == 2 else 1.7999999523162842
                        if stop != -1:
                            y += (base + (4 if stop == 5 else 3)) - (y + height)
                        v = 0.0
                    else:
                        y += 0 if abs(v) < 0.003 else v
                    if y < old:
                        for face in range(floor(old), max(-64, floor(y)), -1):
                            self.assertEqual(arc[face - base - 1], tick)
                        if y < -63:
                            break
                    v = (v - 0.08) * 0.9800000190734863


if __name__ == "__main__":
    print(course([True, False] * 32), end="")
