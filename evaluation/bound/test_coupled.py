"""Check the window solver, or generate the three-rise grid and long slalom.

    python evaluation/bound/test_coupled.py scratch/window-routes

The full experiment needs NumPy and SciPy. It writes courses with proposed
routes for replay. All horizontal witnesses are checked before writing.
"""

import unittest
from fractions import Fraction as Q
from importlib.util import find_spec
from itertools import combinations, product
from math import atan2, degrees
from pathlib import Path

from bends import Leg, dot
from separate import AIR, JUMP, RADIUS, UNIT, check, separate
from test_slalom import course
from turns import FIRST, RISE

if find_spec("numpy") and find_spec("scipy"):
    import numpy as np
    from coupled import Chain
else:
    Chain = None

STONE = Q(RADIUS, UNIT)
TICKS = [(546, 32740)] + [(910, 2600)] * 8


def square(center, radius):
    return center, (radius, radius)


def rises(points):
    return Chain(
        [Leg.from_ticks(FIRST)] + [Leg.from_ticks(RISE)] * (len(points) - 1),
        [square(p, STONE) for p in points],
    )


def impulses(legs):
    """Response at each gate to one full push on one tick."""
    for i in range(sum(map(len, legs))):
        x = v = j = 0
        column = []
        for leg in legs:
            for drag, push in leg:
                if i == j:
                    v += Q(push, UNIT)
                x += v
                v *= Q(drag, 1000)
                j += 1
            column.append(x)
        yield column


class Projection(unittest.TestCase):
    def test_every_axis(self):
        # Two point targets in the interiors of the two landing boxes.
        # A projected path is a sum of segments in the plane of the two
        # landing coordinates. Test all facet normals of that polygon.
        columns = list(impulses([FIRST, RISE]))
        for a, b in columns:
            p = b, -a
            cap = sum(abs(dot(p, c)) for c in columns)
            need = (1201 * b - 799 * a) ** 2 + (1463 * b - 4201 * a) ** 2
            self.assertLess(need, (997 * cap) ** 2)
        # Even with free resets, a single two-dimensional score excludes
        # the boxes at full strength, not just those particular points.
        need, cap = check(FIRST + RISE, [(8, 2, 1), (17, 0, 5)], [(3, 0), (-1, 2)])
        self.assertGreater(need, cap)

    def test_all_axes_on_three_rises(self):
        # Project the landing boxes too. The new segments point along the
        # three coordinate axes in the space of checkpoint positions.
        columns = list(impulses([FIRST, RISE, RISE]))
        basis = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        normals = set()
        for a, b in combinations(columns + basis, 2):
            p = [a[j - 2] * b[j - 1] - a[j - 1] * b[j - 2] for j in range(3)]
            if any(p):
                first = next(x for x in p if x)
                normals.add(tuple(Q(x, first) for x in p))
        self.assertEqual(len(normals), 101)
        # For each normal take the worst direction in the horizontal plane.
        # Compare the support of the pushes with the distance to a square.
        failed = set()
        single = set()
        for p in normals:
            cap = sum(abs(dot(p, c)) for c in columns)
            pad = STONE * sum(map(abs, p))
            for points in grid():
                gaps = [max(0, abs(dot(p, t)) - pad) for t in zip(*points)]
                if dot(gaps, gaps) > cap * cap:
                    failed.add(tuple(points))
                    if p in basis:
                        single.add(tuple(points))
        self.assertEqual(len(single), 20)
        self.assertEqual(failed, single)


@unittest.skipIf(Chain is None, "Requires NumPy and SciPy")
class Windows(unittest.TestCase):
    def test_point_and_box(self):
        step = Leg.from_ticks([(0, UNIT)])
        for c, w, expected in [
            ((0, 0), (0, 0), 0),
            ((4, -6), (1, 2), 5),
            ((3, 4), (0, 0), 5),
        ]:
            result = Chain([step], [(c, w)]).bounds()
            self.assertLessEqual(result.lower, expected)
            self.assertGreaterEqual(result.upper, expected)
            self.assertLess(result.upper - result.lower, Q(2, 10**6))

    def test_shared_budget(self):
        for points, lo, hi in [
            ([(2, 1), (0, 5)], "1.019639", "1.019641"),
            (
                [(1, 2), (4, 0), (7, 2), (10, 0), (13, 3), (17, 2)],
                "1.000527",
                "1.000529",
            ),
        ]:
            bounds = rises(points).bounds()
            self.assertLess(Q(lo), bounds.lower)
            self.assertLessEqual(bounds.lower, bounds.upper)
            self.assertLess(bounds.upper, Q(hi))

    def test_full_length(self):
        points = [(1, 1), (3, -1), (7, 2)]
        self.assertIsNotNone(route(points))
        self.assertIsNotNone(
            route([(2 * i, (-1) ** (i + 1)) for i in range(1, 11)], True)
        )

    def test_forward(self):
        segments = [FIRST, [AIR], [JUMP, (0, 2800), AIR], RISE]
        boxes = [
            ((1, 2), (0, STONE)),
            ((1, 3), (1, 0)),
            ((2, 1), (1, 2)),
            ((5, 5), (0, 0)),
        ]
        result = Chain(list(map(Leg.from_ticks, segments)), boxes).bounds()
        self.assertLessEqual(result.lower, result.upper)
        self.assertLess(result.upper - result.lower, Q(1, 10000))
        # Independent replay from the start, including a forced speed reset.
        u = iter(result.controls)
        x, z, v, w = 0, 0, 0, 0
        for leg, ((a, b), (r, s)) in zip(segments, boxes, strict=True):
            for k, power in leg:
                dx, dz = next(u)
                self.assertLessEqual(dx * dx + dz * dz, result.upper**2)
                v += Q(power, UNIT) * dx
                w += Q(power, UNIT) * dz
                x, z = x + v, z + w
                v, w = v * Q(k, 1000), w * Q(k, 1000)
            self.assertLessEqual(abs(x - a), r)
            self.assertLessEqual(abs(z - b), s)


def climb(points, rods):
    # The feet must clear the next stone. Stay outside one face through
    # the second tick, and keep the last overlap through the landing move.
    legs = []
    boxes = []
    for i, (a, b) in enumerate(points):
        legs.append(Leg.from_ticks((TICKS[-1:] if i else []) + TICKS[:2]))
        if i == 0 and a == 1:
            boxes.append(((a, b - Q("2.802")), (4, 2)))
        else:
            boxes.append(((a - Q("2.802"), b), (2, 4)))
        legs.append(Leg.from_ticks(TICKS[2:8]))
        rod = rods and 4 <= i < len(points) - 1
        boxes.append(square((a, b), Q(".423" if rod else ".798")))
    legs.append(Leg.from_ticks(TICKS[-1:]))
    boxes.append(square(points[-1], Q(".798")))
    return Chain(legs, boxes)


def unit(x, z):
    """Rational point on the unit circle close to the suggested heading."""
    sign = 1 if x >= 0 else -1
    t = Q(round(z / (np.hypot(x, z) + abs(x)) * 10**9), 10**9) if x or z else Q(0)
    return sign * (1 - t * t) / (1 + t * t), 2 * t / (1 + t * t)


def headings(chain):
    x, _ = chain.solve(1e-4)
    if np.min(chain.slack(1, x)) <= 0:
        return
    reward = x.copy()
    n = chain.n
    reward[n:] = 0
    for i in range(16):
        if i == 1:
            # Reward transverse pushes with alternating signs.
            u = x[:n].reshape(-1, 2)
            reward[:n] = (
                u[:, ::-1] * [1, -1] * (-1) ** np.arange(len(u))[:, None]
            ).ravel()
        elif i >= 2:
            reward[:n] = np.random.default_rng(i).normal(size=n)
        y, _ = chain.solve(start=x, reward=reward)
        yield [unit(a, b) for a, b in y[:n].reshape(-1, 2)]


def fits(chain, controls):
    """Check the exact full-length pushes. Enclose motion on a fine grid."""
    if len(controls) * 2 != chain.n or any(dot(u, u) != 1 for u in controls):
        return False
    scale = 10**10

    def move(axis, lower):
        x = v = 0
        j = 0
        for leg, (c, w) in zip(chain.legs, chain.windows, strict=True):
            for _ in leg.here:
                k, r = TICKS[j % 9]
                v += scale * r * controls[j][axis] // UNIT + (0 if lower else 1)
                x += v
                v = k * v // 1000 + (0 if lower else 1)
                j += 1
            # Return half the .002 inset after taking unit headings.
            allowance = w[axis] + Q(1, 1000)
            if (lower and x < scale * (c[axis] - allowance)) or (
                not lower and x > scale * (c[axis] + allowance)
            ):
                return False
        return True

    for axis in (0, 1):
        if not move(axis, True) or not move(axis, False):
            return False
    return True


def route(points, rods=False):
    chain = climb(points, rods)
    for controls in headings(chain):
        if fits(chain, controls):
            keys = []
            for j, (a, b) in enumerate(controls):
                jump = j % 9 == 0
                yaw = degrees(atan2(b, a)) - (90 if jump else 45)
                keys.append(("wrj" if jump else "war") + str(round(yaw, 6)))
            return f"# best {len(keys)} " + ",".join(keys)
    return None


def grid():
    for x, z, a, b, c, d in product(
        (1, 2), (1, 2), (2, 3), range(-3, 1), (2, 3, 4), range(4)
    ):
        yield [(x, z), (x + a, z + b), (x + a + c, z + b + d)]


def experiment(folder):
    folder.mkdir()
    cuts = 0
    for i, points in enumerate(grid()):
        contacts = [(8 + 9 * j, *p) for j, p in enumerate(points)]
        steps = FIRST + RISE * 2
        keys = route(points)
        if keys is None:
            bounds = rises(points).bounds()
            weights = separate(steps, contacts)
            if weights is None:
                print("undecided", i, points, flush=True)
                continue
            need, cap = check(steps, contacts, weights)
            if need <= cap or bounds.lower <= 1:
                raise ArithmeticError("invalid certificate")
            cuts += 1
            continue
        blocks = [
            f"{'stone' if j < 3 else 'goal'} {a} {j} {b}"
            for j, (a, b) in enumerate(points, 1)
        ]
        (folder / f"{i}.course").write_text(
            "\n".join([keys, "start 0 0 0", *blocks]) + "\n"
        )
    witnesses = len(list(folder.glob("*.course")))
    print(cuts, "exclusions,", witnesses, "witnesses")
    if (cuts, witnesses) != (94, 290):
        raise ValueError("incomplete three-rise grid")
    points = [(2 * i, (-1) ** (i + 1)) for i in range(1, 257)]
    keys = route(points, True)
    if keys is None:
        raise ValueError("slalom fit failed")
    (folder / "rods.course").write_text(
        keys + "\n" + course(len(points)).split("\n", 1)[1]
    )


if __name__ == "__main__":
    import sys

    experiment(Path(sys.argv[1]))
