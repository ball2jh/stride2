"""Exact certificates for arbitrary mixtures of horizontal jump displacements."""

import sys
import unittest
from collections import defaultdict
from importlib.util import find_spec
from itertools import pairwise, product
from math import atan2, degrees, inf
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

from bends import Leg, dot
from freepaths import (
    AIR,
    CAP,
    JUMP,
    RIM,
    TIMES,
    VERTICES,
    Q,
    bounds,
    flight,
    free,
    letters,
)
from schedules import hull
from steering import norm
from test_coupled import impulses
from test_roofs import PLAN

if find_spec("numpy"):
    import numpy as np

SCALE = 10**6
# Shared arrivals in millionths, one opening and one later representative
# for each vertex orbit. Inward coordinates use the positive quadrant.
# See FREEPATHS.md for the program that chose these rational states.
STATES = {
    (9, 2, 2): ((-694256, -694256, 136091, 136091), (-755001, -755001, 146975, 146975)),
    (12, 3, 2): (
        (-760000, -744935, 148477, 144359),
        (-760000, -598164, 149817, 113976),
    ),
    (14, 3, 2): ((-563488, -388335, 111008, 76043), (-726090, -482196, 141695, 94142)),
    (15, 3, 3): (
        (-698527, -630193, 136792, 123851),
        (-705278, -705326, 137542, 138018),
    ),
    (15, 4, 1): ((-760000, -402436, 158543, 75481), (-760000, -365182, 153820, 68019)),
    (17, 4, 2): ((-664325, -372402, 130260, 73182), (-759315, -485772, 149414, 93996)),
    (18, 4, 3): (
        (-734971, -536768, 142324, 107546),
        (-758959, -672681, 148318, 130908),
    ),
    (19, 4, 3): ((-609131, -440234, 119918, 86676), (-750190, -599078, 146419, 117006)),
    (19, 5, 1): ((-756176, -336575, 151788, 63796), (-760000, -349299, 158786, 64901)),
    (20, 5, 2): ((-744267, -354024, 144965, 68850), (-759200, -543833, 151584, 105034)),
    (20, 4, 4): (
        (-705444, -734180, 138859, 142505),
        (-759511, -759511, 147695, 147695),
    ),
    (21, 5, 3): (
        (-760000, -588403, 148597, 115428),
        (-759888, -716227, 148365, 138898),
    ),
}
RISE = {
    (1, 1): (-755001, -755001, 146975, 146975),
    (1, -1): (-750099, -605739, 147104, 118487),
    (-1, 1): (-605739, -750099, 118487, 147104),
    (-1, -1): (-581842, -581842, 113883, 113883),
}


def swap(s):
    x, z, u, v = s
    return z, x, v, u


def transitions():
    """Fix the new center in the first octant. Apply the eight symmetries
    to every possible previous state, including the two ways to arrive
    at a mixed-sign rise. Coordinates are relative to the old center.
    """
    start = (0, 0, 0, 0)
    sources = {state for pair in STATES.values() for state in pair} | set(RISE.values())
    for (n, x, z), (opening, later) in STATES.items():
        yield True, n, start, (x, z), opening
        for s in sources:
            for sx, sz in product((1, -1), repeat=2):
                target = RISE[sx, sz] if n == 9 else later
                for p, q, u, v in (s, swap(s)):
                    yield False, n, (p * sx, q * sz, u * sx, v * sz), (x, z), target


def guesses(m, rhs):
    """Douglas-Rachford between the affine endpoint and the push discs.
    The result is only a proposal. See verify() for the exact calculation.
    """
    inverse = m.T @ np.linalg.inv(m @ m.T)
    z = inverse @ rhs
    for _ in range(300):
        c = z / np.maximum(1, np.linalg.norm(z, axis=2) / 0.998)[:, :, None]
        u = 2 * c - z
        u += inverse @ (rhs - m @ u)
        if np.linalg.norm(u, axis=2).max() < 0.99995:
            return np.rint(u * 10**8).astype(np.int64).tolist()
        z += u - c
    raise AssertionError("no proposal")


def verify(leg, batch, *, propose=guesses):
    # Solve for the first and last push exactly after rounding the rest.
    h, q = leg.here, leg.following
    assert not q[0] and q[-1] > 0
    demands = []
    for src, (x, z), dst in batch:
        req = []
        for axis, step in enumerate((x, z)):
            p, v = src[axis::2]
            y, w = dst[axis::2]
            assert abs(y) <= RIM * SCALE
            assert abs(y + w) + 26000 < 800000  # any final air push stays over
            d = Q(step * SCALE + y - p, SCALE) / leg.carry
            req.append((d - Q(v, SCALE), Q(w, SCALE) - leg.drag * d))
        demands.append(tuple(zip(*req)))
    words = propose(np.array((h, q), float), np.array(demands, float))
    for ((a, b), (c, d)), word in zip(demands, words, strict=True):
        for j, (u, v) in enumerate(((a, c), (b, d))):
            p = [Q(pair[j], 10**8) for pair in word]
            p[0] = p[-1] = 0
            p[-1] = (v - dot(p, q)) / q[-1]
            p[0] = (u - dot(p, h)) / h[0]
            word[0][j] = p[0]
            word[-1][j] = p[-1]
        for i in range(1, len(word) - 1):
            word[i] = [Q(a, 10**8) for a in word[i]]
        assert all(x * x + z * z <= 1 for x, z in word)
    return words


def excludes(steps, weights):
    # Price the checkpoints. Ignore the gates after touchdown.
    x = z = 0
    need = 0
    ticks = []
    for (n, dx, dz), w in zip(steps, weights, strict=True):
        x += dx
        z += dz
        need += dot((x, z), w) - RIM * sum(map(abs, w))
        ticks.append((AIR,) * bool(ticks) + (JUMP,) + (AIR,) * (n - 2))
    cost = sum(norm(*(dot(u, v) for v in zip(*weights))) for u in impulses(ticks))
    return need > cost


class FreePaths(unittest.TestCase):
    def test_steady_range(self):
        # In free level jumps from rest the pre-touchdown speed stays
        # below the fixed point for aligned pushes. Skipping every other
        # stone on a (2,1) diagonal eventually costs too much landing room.
        first = flight(12, True)
        leg = flight(12, False)
        speed = (leg.drag * sum(leg.here) + sum(leg.following)) / (1 - leg.drag)
        self.assertLess(first.drag * sum(first.here) + sum(first.following), speed)
        distance = leg.carry * (speed + sum(leg.here))
        self.assertLess(Q("4.3225"), distance)
        self.assertLess(distance, Q("4.3226"))
        # In the running hull only (4,2) costs more than this.
        # Two such jumps cost less than .30 extra, three cost more.
        self.assertTrue(16 <= (distance - Q(".30")) ** 2 < 17)
        self.assertTrue(18 < distance**2 < 20)
        self.assertTrue((distance + Q(".10")) ** 2 < 20 < (distance + Q(".15")) ** 2)
        room = Q("1.60")
        self.assertGreater((60 - room) ** 2 + (30 - room) ** 2, (15 * distance) ** 2)

    def test_alphabet(self):
        self.assertEqual(set(TIMES.values()), set(VERTICES))
        self.assertEqual(len(set(transitions())), 2316)
        for n, vertices in VERTICES.items():
            poly = hull(free(n))
            self.assertEqual(
                set(poly),
                {
                    (x * a, z * b)
                    for p in vertices
                    for x, z in (p, p[::-1])
                    for a, b in product((1, -1), repeat=2)
                },
            )
            self.assertEqual({(x, z) for t, x, z in STATES if t == n}, set(vertices))
            for first in (True, False):
                leg = flight(n, first)
                before = 0 if first else CAP
                self.assertLess(
                    leg.drag * (before + sum(leg.here)) + sum(leg.following), CAP
                )

    @unittest.skipUnless(find_spec("numpy"), "need NumPy for proposals")
    def test_every_turn(self):
        batches = defaultdict(set)
        self.assertEqual(RISE[1, -1], swap(RISE[-1, 1]))
        self.assertEqual(RISE[1, 1], STATES[9, 2, 2][1])
        for s in (RISE[1, 1], RISE[-1, -1], STATES[9, 2, 2][0]):
            self.assertEqual(s, swap(s))
        for first, n, src, dst, end in transitions():
            batches[first, n].add((src, dst, end))
        for key, batch in batches.items():
            verify(flight(key[1], key[0]), sorted(batch))

    def test_reverse(self):
        # A two-checkpoint separating inequality. Ignore post-landing gates.
        for n, (x, z), a, b in (
            (17, (4, 3), (1000, 679), (-155, -103)),
            (19, (5, 2), (1000, 255), (-266, -55)),
        ):
            self.assertTrue(excludes(((n, x, z), (n, -x, -z)), (a, b)))

    def test_unique_maximum(self):
        # Inserting any excluded displacement obliges dropping at least
        # one distinct retained displacement and one more outside that set.
        charged = set()
        extra = set()
        banned = set()
        for (n, x, z), (m, a, b), (r, c, d), first, second in (
            (
                (17, 4, 3),
                (21, -5, -3),
                (20, -4, -4),
                ((1000, 651), (-181, -97), (28, 15)),
                ((1000, 726), (-166, -135), (26, 19)),
            ),
            (
                (19, 5, 2),
                (19, -5, 1),
                (15, -4, 1),
                ((1000, 143), (-368, 0), (94, 25)),
                ((1000, 139), (-375, 0), (88, 26)),
            ),
        ):
            for middle, weights in (((m, a, b), first), ((r, c, d), second)):
                self.assertTrue(excludes(((n, x, z), middle, (n, x, z)), weights))
            for swap_axes, s, t in product((0, 1), (1, -1), (1, -1)):
                for group, k, u, v in (
                    (banned, n, x, z),
                    (charged, m, a, b),
                    (extra, r, c, d),
                ):
                    group.add(
                        (k, s * (v if swap_axes else u), t * (u if swap_axes else v))
                    )
        good = {(n, x, z) for n in TIMES.values() for x, z in free(n)}
        all_open = {(n, x, z) for n in TIMES.values() for x, z in letters(n, True)}
        self.assertEqual(len(good), 621)
        self.assertEqual(banned, all_open - good)
        self.assertEqual(len(charged), 16)
        self.assertTrue(charged <= good and extra <= good and not charged & extra)

    def test_bounds(self):
        o = (0, 0, 0)
        goal = (6, 0, 0)
        self.assertEqual(bounds({o}, o, o), (0, 0, (o,)))
        self.assertEqual(bounds({o, goal}, o, goal), (inf, inf, ()))
        self.assertEqual(bounds({o, (4, 0, 0)}, o, (4, 0, 0)), (24, inf, ()))
        p = (3, 0, 2)
        self.assertEqual(bounds({o, p, goal}, o, goal), (24, 24, (o, p, goal)))

    def test_mixed(self):
        for seed in range(16):
            stones = generate(seed)
            lower, upper, path = bounds(stones, stones[0], stones[-1])
            self.assertEqual((lower, upper), (568, 568))
            self.assertEqual(sum(TIMES[b[1] - a[1]] for a, b in pairwise(path)), upper)
            for a, b in pairwise(path):
                self.assertIn((b[0] - a[0], b[2] - a[2]), free(TIMES[b[1] - a[1]]))

    def check_finish(self, stones, ticks):
        from test_roofs import replay

        with TemporaryDirectory() as directory:
            file = Path(directory) / "turns.course"
            file.write_text(layout(stones))
            out = check_output([PLAN, file, "--limit", "100000"], text=True)
            routes = [s.split() for s in out.splitlines() if s.startswith("route ")]
            self.assertTrue(routes)
            self.assertLessEqual(int(routes[-1][3]), 100000)
            trace = replay(file, routes[-1][-1])
            self.assertEqual(len(trace), int(routes[-1][1]))
            self.assertLessEqual(len(trace), ticks)
            self.assertEqual(trace[-1][10], "1")

    def check_route(self, turns, *, rise=2, split_flats=False):
        stones = [(0, 0, 0)]
        for seed, turn in enumerate(turns):
            a, _, b = stones[-1]
            piece = generate(seed, rise=rise, split_flats=split_flats)
            for x, y, z in piece[1:]:
                for _ in range(turn):
                    x, z = -z, x
                stones.append((a + x, y, b + z))
        self.check_finish(stones, len(turns) * 568)

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_switchbacks(self):
        # Seven courses in a row nearly fill the default horizon. Rotate the
        # pieces so that a shortest path can also cut across the corners.
        for turns in [(0,) * 7, (0, 1, 2, 1, 0, 1, 2)]:
            self.check_route(turns)

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_carried_rises(self):
        # Each rise spans three columns, too far from rest at the
        # center. The level approach lets us carry speed into every
        # staircase and keep the same timing as the two-column rises.
        # In the second case the same time also calls for skipping the
        # middle stones on four-column level jumps.
        for n, split in product((3, 7), (False, True)):
            with self.subTest(pieces=n, split=split):
                self.check_route((0,) * n, rise=3, split_flats=split)

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_revisit_landing(self):
        # After 120 jumps the next rise misses narrowly if the previous
        # landing is fixed. Let the new window choose that landing too.
        stones = [(0, 0, 0), (3, 0, -2), (8, -5, -3), (11, -5, -5)]
        for seed in range(873, 878):
            a, b, c = stones[-1]
            piece = generate(seed, rise=3)
            stones.extend((a + x, b + y, c + z) for x, y, z in piece[1:])
        self.check_finish(stones, 12 + 19 + 12 + 5 * 568)

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_approach(self):
        # Off-route shapes, roofs and a distant outlier must not disable
        # the open jumps. Stretch the first gap to require a run-up too.
        from test_roofs import replay

        stones = [(0, 0, 0)]
        for seed in range(7):
            a, _, b = stones[-1]
            stones.extend((a + x, y, b + z) for x, y, z in generate(seed)[1:])
        scenery = (
            "stone 5 0 1000\nstone 5 4 1000\nstone 5000 0 0\n"
            "shape slab 0,8,16 0,0,0,16,8,16\nslab 6 0 1000\n"
        )
        with TemporaryDirectory() as folder:
            file = Path(folder) / "approach.course"
            for extra in (0, 1):
                route = [(0, 0, 0)] + [(x + extra, y, z) for x, y, z in stones[1:]]
                file.write_text(layout(route) + scenery)
                out = check_output([PLAN, file, "--limit", "100000"], text=True)
                rows = [r.split() for r in out.splitlines() if r.startswith("route ")]
                self.assertTrue(rows)
                trace = replay(file, rows[-1][-1])
                self.assertLessEqual(len(trace), 7 * 568 + 2 * extra)
                self.assertEqual(trace[-1][10], "1")
                self.assertEqual(trace[0][7], str(extra))


def generate(seed, *, rise=2, split_flats=False):
    rng = Random(seed)
    steps = [(3, 0, z) for z in (1, 0)]
    heights = list(range(1, 8))
    rng.shuffle(heights)
    for h in heights:
        s = rng.choice([-1, 1])
        for _ in range(h):
            steps.append((rise, 1, rng.choice([-2, -1, 1, 2])))
        x, z = {
            1: (3, 2),
            2: (4, 1),
            3: (4, 2),
            4: (4, 3),
            5: (5, 1),
            6: (5, 2),
            7: (5, 3),
        }[h]
        steps.extend([(3, 0, 2 * s), (x, -h, z * s), (3, 0, 2 * s)])
    x = y = z = 0
    stones = [(x, y, z)]
    for i, (a, b, c) in enumerate(steps):
        if split_flats and i and b == 0:
            stones.append((x + 2, y, z + c // 2))
            a = 4
        x += a
        y += b
        z += c
        if b == 1 and steps[i + 1][1] == 1 and rng.random() < 0.8:
            stones.append((x, y, z + rng.choice([-2, -1, 1, 2])))
        stones.append((x, y, z))
    return stones


def layout(stones):
    lines = [
        f"{'start' if i == 0 else 'goal' if i + 1 == len(stones) else 'stone'} {x} {y} {z}"
        for i, (x, y, z) in enumerate(stones)
    ]
    return "\n".join(lines) + "\n"


def refit(stones, path, file):
    from test_coupled import Chain, headings, square
    from test_roofs import replay

    legs = []
    boxes = []
    launch = []
    for a, b in pairwise(path):
        t = TIMES[b[1] - a[1]]
        if t == 9:
            # Before crossing a higher face, let the player rise clear.
            # These examples put every rising target two blocks east.
            legs.extend(
                [
                    Leg.from_ticks((JUMP, AIR)),
                    Leg.from_ticks((AIR,) * (t - 3)),
                    Leg.from_ticks((AIR,)),
                ]
            )
            boxes.append(((a[0], a[2]), (1.15, 3)))
        else:
            legs.extend(
                [Leg.from_ticks((JUMP,) + (AIR,) * (t - 2)), Leg.from_ticks((AIR,))]
            )
        boxes.extend([square((b[0], b[2]), r) for r in (0.754, 0.787)])
        launch.extend([True] + [False] * (t - 1))
    chain = Chain(legs, boxes)
    text = layout(stones)
    file.write_text(text)
    for controls in headings(chain):
        keys = [
            ("wrj" if j else "war")
            + str(round(degrees(atan2(b, a)) - (90 if j else 45), 6))
            for (a, b), j in zip(controls, launch, strict=True)
        ]
        word = ",".join(keys)
        trace = replay(file, word)
        if [int(s[0]) for s in trace if s[10] == "1"] == [len(keys)]:
            file.write_text(f"# best {len(keys)} {word}\n" + text)
            return len(keys)

    raise AssertionError("no replay")


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    directory.mkdir(parents=True, exist_ok=True)
    for seed in range(16):
        stones = generate(seed)
        lower, upper, path = bounds(stones, stones[0], stones[-1])
        file = directory / f"{seed}.course"
        ticks = refit(stones, path, file)
        assert lower == upper == ticks
        print(file, ticks)
