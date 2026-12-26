"""Two-dimensional schedules. Run directly to measure the branching courses.

Give a directory to also save the refitted courses for Minecraft replay.
"""

import sys
import unittest
from functools import cache
from importlib.util import find_spec
from itertools import product
from math import atan2, degrees
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from test_roofs import PLAN, replay

if find_spec("numpy") and find_spec("scipy"):
    import numpy as np
    from sections import Flight, Net, backward
    from test_coupled import Chain, Leg, headings, square
else:
    Flight = None

AIR = (910, 2600)
JUMP = (546, 32740)


@cache
def jump(first, ticks=12):
    # Each checkpoint precedes touchdown. The ending pays for that move.
    return Flight([AIR] * (not first) + [JUMP] + [AIR] * (ticks - 2))


def forks(n):
    return [0j, 3, 6] + [
        6 * i + offset for i in range(1, n + 1) for offset in (3 - 1j, 3 + 1j, 6)
    ]


def braid(n):
    rng = Random(12)
    return (
        [0j]
        + [
            2 * i + 1j * z
            for i in range(1, n)
            for z in (rng.choice([-2, -1]), rng.choice([1, 2]))
        ]
        + [2 * n]
    )


def moving(n):
    stones = braid(n)
    rng = Random(119)
    z = 0
    for i in range(1, len(stones) - 1, 2):
        z += rng.choice([-1, 1])
        stones[i] += 1j * z
        stones[i + 1] += 1j * z
    stones[-1] += 1j * z
    return stones


def wandering(n, seed):
    rng = Random(seed)
    z = 0
    stones = [0j]
    for i in range(1, n):
        z += rng.choice([-1, 0, 1])
        for side in (rng.choice([-2, -1]), rng.choice([1, 2])):
            stones.append(2 * i + 1j * (z + side))
    return stones + [2 * n + 1j * z]


def centered(center, radius):
    # The centers of 6 x 6 cells cover the entire speed square within
    # the same error as the 7 x 7 corners. Also keep rest and straight
    # cruising in all four directions. No preferred course orientation.
    line = np.arange(-5, 6, 2) * 0.05
    speeds = np.r_[(line[:, None] + 1j * line).ravel(), 0, 0.25, -0.25, 0.25j, -0.25j]
    line = np.array([-radius, 0, radius])
    points = center + (line[:, None] + 1j * line).ravel()
    return Net(
        np.repeat(points, len(speeds)),
        np.tile(speeds, len(points)),
        np.sqrt(2) * radius / 2,
        np.sqrt(2) * 0.05,
    )


def course(stones, sampling="cruise"):
    nets = [Net.point(0, 0)]
    for s in stones[1:]:
        r = 0.40 if s == stones[-1] else 0.76
        nets.append(
            centered(s, r) if sampling == "centered" else Net.box(s, r, 0.30, 3, 7)
        )
    # Move only the two extreme samples on each speed axis. The .30
    # endpoints are still within .05 and no interior gap exceeds .10.
    if sampling in ("cruise", "turning"):
        for net in nets[1:]:
            net.v = net.v.real.clip(-0.25, 0.25) + 1j * net.v.imag.clip(-0.25, 0.25)
    elif sampling not in ("uniform", "centered"):
        raise ValueError("unknown speed grid")
    # A halfway sideways speed while cruising east. Keep the old net too.
    if sampling == "turning":
        for net in nets[1:]:
            points = np.unique(net.p)
            net.p = np.r_[net.p, np.repeat(points, 2)]
            net.v = np.r_[net.v, np.tile([0.25 + 0.05j, 0.25 - 0.05j], len(points))]
    edges = []
    for i, s in enumerate(stones):
        f = jump(i == 0)
        # Even with .30 incoming x speed the span is below six blocks.
        assert 1.52 + f.carry * (0.30 + f.h) < 6
        for j in range(i + 1, len(stones)):
            if stones[j].real - s.real >= 6:
                break
            if stones[j].real > s.real:
                edges.append((i, j, f))
    return nets, edges


def advance(p, v, flight, controls):
    for (k, r), u in zip(flight.ticks, controls, strict=True):
        v += u * r / 100000
        p += v
        v *= k / 1000
    return p, v


def path(stones, table):
    p = v = 0j
    points = []
    for j, col, flight, controls in table.trace():
        assert max(abs(controls)) <= 1 + 1e-9
        p, v = advance(p, v, flight, controls)
        assert abs(p - table.nets[j].p[col]) < 1e-8
        assert abs(v - table.nets[j].v[col]) < 1e-8
        points.append(stones[j])
    # A zero push on the final landing stays on the goal.
    offset = p + v - stones[-1]
    assert max(abs(offset.real), abs(offset.imag)) <= 0.70 + 1e-8
    assert 12 * len(points) == table.costs[0][0] + 1
    return points


def check_replay(stones, points):
    # Only the schedule is reused. Refit all headings to the key strengths.
    legs = [Leg.from_ticks(jump(i == 0).ticks) for i in range(len(points))]
    boxes = [square((p.real, p.imag), 0.75) for p in points + [points[-1]]]
    chain = Chain(legs + [Leg.from_ticks([AIR])], boxes)
    lines = ["start 0 0 0"]
    for p in stones[1:]:
        role = "goal" if p == stones[-1] else "stone"
        lines.append(f"{role} {int(p.real)} 0 {int(p.imag)}")
    with TemporaryDirectory() as directory:
        file = Path(directory) / "level.course"
        file.write_text("\n".join(lines) + "\n")
        for controls in headings(chain):
            keys = []
            for i, (a, b) in enumerate(controls):
                launch = i % 12 == 0
                angle = degrees(atan2(b, a)) - (90 if launch else 45)
                keys.append(("wrj" if launch else "war") + str(round(angle, 6)))
            word = ",".join(keys)
            trace = replay(file, word)
            if [int(s[0]) for s in trace if s[10] == "1"] == [12 * len(points)]:
                return f"# best {len(keys)} {word}\n" + file.read_text()
    raise AssertionError("no replay")


@unittest.skipUnless(Flight, "NumPy and SciPy required")
class Sections(unittest.TestCase):
    def test_flight(self):
        rng = np.random.default_rng(12)
        for f in [
            jump(True, 9),
            jump(False, 9),
            jump(True),
            jump(False),
            Flight([AIR, AIR]),
        ]:
            self.assertLessEqual(f.bound.max(), 1.025)
            for _ in range(64):
                p, v = rng.normal(size=2) + 1j * rng.normal(size=2)
                controls = np.exp(1j * rng.uniform(-np.pi, np.pi, len(f.ticks)))
                y, w = advance(p, v, f, controls)
                r, _ = f.residual(p, v, y, w)
                self.assertTrue(np.all(f.normals @ r <= f.bound + 1e-10))
                # Go to the boundary of the inner hull along the same ray.
                t = 1 / max(f.normals @ r)
                y, w = advance(p, v, f, controls * t)
                u = f.witness(p, v, y, w)
                self.assertLessEqual(max(abs(u)), 1 + 1e-9)
                np.testing.assert_allclose(advance(p, v, f, u), (y, w), atol=1e-10)

    def test_position_and_momentum(self):
        p, v = zip(*product((0j, 0.5), (0j, 0.2)))
        nets = [
            Net(np.array(p), np.array(v)),
            Net.box(2 + 0.6j, 0.30, 0.30, 3, 7),
            Net.box(4, 0, 0.30, 2, 7),
        ]
        edges = [(0, 1, jump(False)), (1, 2, jump(False)), (0, 2, jump(False))]
        for outer in (False, True):
            table = backward(nets, edges, outer)
            self.assertEqual(list(table.costs[0]), [24, 24, 24, 12])
            source = Net.point(0.54 + 0.03j, 0.205)
            self.assertEqual(table.query(0, source)[0][0], 12)
            if not outer:
                [(j, col, f, u)] = table.trace(source=source)
                np.testing.assert_allclose(
                    advance(source.p[0], source.v[0], f, u),
                    (nets[j].p[col], nets[j].v[col]),
                    atol=1e-10,
                )

    def test_parallel_timings(self):
        # Only check the endpoints. No intervening support or height gates.
        nets = [
            Net(np.array([0j, 0.5]), np.array([0.2, 0.2])),
            Net.box(4, 0, 0.3, 2, 7),
        ]
        edges = [
            (0, 1, Flight([AIR] + [(546, 13000)] * runs + [JUMP] + [AIR] * 10))
            for runs in (2, 1, 0)
        ]
        self.assertEqual(list(backward(nets, edges).costs[0]), [14, 12])
        self.assertEqual(list(backward(nets, edges, True).costs[0]), [13, 12])

    def test_rounding(self):
        # Every sampled pair of actual pushes must give an outer edge
        # between the rounded endpoints, including simultaneous errors.
        rng = np.random.default_rng(83)
        f = jump(False)
        for _ in range(50):
            p, v = rng.random(2) + 1j * rng.random(2)
            u = np.exp(1j * rng.uniform(-np.pi, np.pi, len(f.ticks)))
            y, w = advance(p, v, f, u)
            nets = []
            for a, b in ((p, v), (y, w)):
                da, db = rng.normal(size=2) + 1j * rng.normal(size=2)
                net = Net.point(a + 0.02 * da, b + 0.01 * db)
                net.dp, net.dv = 0.02 * abs(da), 0.01 * abs(db)
                nets.append(net)
            self.assertEqual(backward(nets, [(0, 1, f)], True).costs[0][0], 12)

    def test_branch(self):
        for stones, times in ((forks(4), (120, 120)), (braid(16), (108, 108))):
            graph = course(stones)
            lower = backward(*graph, outer=True)
            upper = backward(*graph)
            self.assertEqual((lower.costs[0][0] + 1, upper.costs[0][0] + 1), times)
            path(stones, upper)

    def test_centered(self):
        net = centered(0, 0.76)
        self.assertEqual(len(net.v), 369)
        self.assertEqual(set(net.v), set(1j * net.v))
        # Both grids have the same worst distance, but neither contains
        # the other. Each can carry a schedule that the other misses.
        for seed, cruise, middle in [(3, 216, 204), (31, 204, 216)]:
            stones = wandering(32, seed)
            for name, expected in [("cruise", cruise), ("centered", middle)]:
                table = backward(*course(stones, name))
                self.assertEqual(table.costs[0][0] + 1, expected)
                path(stones, table)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_replay(self):
        stones = braid(16)
        check_replay(stones, path(stones, backward(*course(stones))))


def measure(folder=None):
    def refit(name, stones, points):
        if PLAN.is_file():
            text = check_replay(stones, points)
            if folder:
                (folder / (name + ".course")).write_text(text)

    if folder:
        folder.mkdir(parents=True, exist_ok=True)
    # Sufficient push slack for every interior flight, independent
    # of the course. A negative bound gives no guarantee at all.
    net = centered(0, 0.76)
    flight = jump(False)
    error = flight.rounding(net, net)
    for factor in (1, 2, 4, 8, 16):
        rho = np.min((1 - error / factor) / flight.bound)
        print("spacing divided by", factor, "sufficient push fraction", rho)
    for build, n in [(braid, n) for n in (4, 8, 16, 32, 64, 128)] + [
        (moving, 64),
        (forks, 169),
    ]:
        stones = build(n)
        nets, edges = course(stones)
        lower = backward(nets, edges, True)
        upper = backward(nets, edges)
        points = path(stones, upper)
        count = sum(np.isfinite(c).sum() for c in upper.costs)
        print(
            build.__name__,
            n,
            len(edges),
            count,
            lower.costs[0][0] + 1,
            upper.costs[0][0] + 1,
            flush=True,
        )
        if n == 64:
            uniform = backward(*course(stones, "uniform"))
            print("uniform", uniform.costs[0][0] + 1, flush=True)
        if n in (16, 64, 169):
            name = f"{build.__name__}-{n}"
            refit(name, stones, points)
            graph = course(stones, "centered")
            middle = backward(*graph)
            print(
                "centered",
                backward(*graph, outer=True).costs[0][0] + 1,
                middle.costs[0][0] + 1,
                flush=True,
            )
            refit(name + "-centered", stones, path(stones, middle))
        if build is moving:
            refined = backward(*course(stones, "turning"))
            print("turning", refined.costs[0][0] + 1, flush=True)
            refit("moving-turning", stones, path(stones, refined))

    for seed in range(64):
        stones = wandering(32, seed)
        graph = course(stones, "centered")
        middle = backward(*graph)
        print(
            "wandering",
            seed,
            backward(*graph, outer=True).costs[0][0] + 1,
            backward(*course(stones)).costs[0][0] + 1,
            middle.costs[0][0] + 1,
            flush=True,
        )
        refit(f"wandering-{seed}", stones, path(stones, middle))


if __name__ == "__main__":
    measure(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
