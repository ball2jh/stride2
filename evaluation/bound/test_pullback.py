"""Check the incoming regions against a scalar sweep and a Minecraft corner."""

import struct
import unittest
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from pullback import Region, pullback
from test_roofs import PLAN, number, replay


def direct(point, tape, tolerance):
    p, v = list(point[:2]), point[2:]
    for push, drag, walls, gate in tape:
        v = [a + b for a, b in zip(v, push)]
        for i in (0, 1) if abs(v[0]) >= abs(v[1]) else (1, 0):
            end = p[i] + v[i]
            wanted = end
            for wall in walls:
                lo, hi = wall[1 - i]
                if lo < p[1 - i] < hi:
                    a, b = wall[i]
                    if p[i] <= a:
                        end = min(end, a)
                    if p[i] >= b:
                        end = max(end, b)
            if wanted != end and abs(wanted - end) >= tolerance:
                v[i] = 0
            v[i] *= drag
            p[i] = end
        if gate and any(not lo <= x <= hi for (lo, hi), x in zip(gate, p)):
            return None
    return tuple(zip(p, v))


def image(state, point):
    return tuple(axis.at(point[i], point[i + 2]) for i, axis in enumerate(state))


class Pullback(unittest.TestCase):
    def test_sweep(self):
        # Enter from all sides, including ties, exact touches, tiny clips,
        # a second wall obstructing the same sweep, and zero drag.
        box = Region.box((0, 1), (0, 1), (-1, 1), (-1, 1))
        walls = (((2, 3), (-1, 3)), ((1, 2), (1, 2)), ((-2, 0), (-3, 0)))
        tape = [
            ((Q(1, 8), Q(1, 8)), Q(1, 2), walls, None),
            ((1, 0), 0, walls, None),
            ((-1, -1), 1, walls, ((-1, 1), (-1, 1))),
        ]
        grid = list(product((0, Q(1, 2), 1), repeat=2))
        for n in range(1, 4):
            for tol in (0, Q(1, 4)):
                regions = pullback(box, tape[:n], tol)
                for cell, state in regions:
                    point = cell.sample()
                    self.assertTrue(cell.contains(point))
                    self.assertEqual(image(state, point), direct(point, tape[:n], tol))
                for p, (vx, vz) in product(grid, product((-1, 0, 1), repeat=2)):
                    point = (*p, vx, vz)
                    expected = direct(point, tape[:n], tol)
                    actual = [
                        image(state, point)
                        for cell, state in regions
                        if cell.contains(point)
                    ]
                    self.assertEqual(actual, [] if expected is None else [expected])

    def test_tolerance(self):
        box = Region.box((0, 1), (0, 0), (1, 1), (0, 0))
        walls = (((1, 2), (-1, 1)),)
        for ticks in (1, 2):
            regions = pullback(box, [((0, 0), 1, walls, None)] * ticks, Q(1, 4))
            self.assertEqual(len(regions), 3)
            for x in (0, Q(1, 8), Q(1, 4), 1):
                point = x, 0, 1, 0
                # A touch and a small overshoot both preserve speed on
                # the first tick. Equality with the tolerance kills it.
                speed = int(ticks == 1 and x < Q(1, 4))
                self.assertEqual(
                    [
                        image(state, point)
                        for cell, state in regions
                        if cell.contains(point)
                    ],
                    [((1, speed), (0, 0))],
                )

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_corner(self):
        # Sample the pushes on their own from rest. The model gets no
        # information about when the walls will stop either axis.
        with TemporaryDirectory() as directory:
            path = Path(directory) / "corner.course"
            path.write_text("start 0 0 0\nstone 1 0 0\nstone 2 1 0\ngoal 4 0 1\n")

            def push(keys, air=False):
                if air:
                    bits = str(struct.unpack("q", struct.pack("d", 5.0))[0])
                    start = f"0 {bits} 0 0 0 0 0 0 0"
                    row = check_output(
                        [PLAN, path, "--from", start, "--replay", keys], text=True
                    ).split()
                    origin = 0
                else:
                    row = replay(path, keys)[0]
                    origin = Q(1, 2)
                return tuple(Q(number(row[i])) - origin for i in (1, 3))

            ground, air = Q(0.546000063419342), Q(0.9100000262260437)
            half = Q(0.30000001192092896)
            wall = (((2 - half, 3 + half), (-half, 1 + half)),)
            # After rounding the corner, Z is on the face. Tick 9 loses
            # sprint, tick 10 restarts it. Require goal overlap before
            # landing and after moving on the landing tick.
            goal = ((4 - half, 5 + half), (1 - half, 2 + half))
            box = Region.box(
                (Q("1.51"), Q("1.57")),
                (Q("1.24"), Q("1.30")),
                (Q("0.13"), Q("0.14")),
                (Q("0.038"), Q("0.041")),
            )
            for suffix, counts in (
                ("wr-90", [17, 0, 0, 0, 0, 0, 0]),
                ("war-45", [17, 17, 15, 10, 4, 0, 0]),
            ):
                slow = push(suffix.replace("r", ""), True)
                fast = push(suffix, True)
                for yaw, count in zip(
                    (141.59, 141.62, 141.65, 141.7, 141.75, 141.8, 141.83), counts
                ):
                    tape = (
                        [
                            (push("wr-62"), ground, wall, None),
                            (push(f"wrj-{yaw}"), ground, wall, ((Q("1.8"), 2), (1, 2))),
                            (slow, air, wall, None),
                        ]
                        + [(fast, air, (), None)] * 8
                        + [(fast, air, (), goal)] * 2
                    )
                    regions = pullback(box, tape, Q(9.999999747378752e-6))
                    # At -141.8 all 17 approaches miss. The preimage
                    # nevertheless has a sliver left at high incoming vz.
                    extra = suffix == "war-45" and yaw == 141.8
                    self.assertEqual(len(regions), int(count > 0 or extra))
                    trials = [(42 + i / 4, "", i < count) for i in range(17)]
                    if extra:
                        ((cell, _),) = regions
                        lower, strict = cell.speeds[1][0]
                        self.assertFalse(strict)
                        self.assertTrue(Q("0.040603") < lower < Q("0.040616"))
                        trials.extend([(42, "-84.74", True), (42, "-84.75", False)])
                    for approach, sixth, expected in trials:
                        word = (
                            f"wr-{approach},wr,wr,wr,wr-85,wr{sixth},wr-62,wrj-{yaw},{suffix}"
                            + ("," + suffix.split("-")[0]) * 10
                        )
                        rows = replay(path, word)
                        point = tuple(Q(number(rows[5][j])) for j in (1, 3, 4, 6))
                        self.assertTrue(box.contains(point))
                        predicted = any(cell.contains(point) for cell, _ in regions)
                        self.assertEqual(predicted, expected)
                        self.assertEqual(predicted, rows[-1][10] == "1")


if __name__ == "__main__":
    unittest.main()
