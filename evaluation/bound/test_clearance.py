"""Static cube certificates. Run directly with a fresh directory for replay."""

import sys
import unittest
from importlib.util import find_spec
from itertools import product
from math import atan2, degrees
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

from bends import Leg
from freepaths import AIR, JUMP, TIMES, free
from test_freepaths import generate, layout, refit, transitions
from test_roofs import PLAN, replay

if find_spec("numpy"):
    from clearance import ORIGIN, mask, resets, solve


@unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
class Staircase(unittest.TestCase):
    def test_inside_turn(self):
        # At a reversal the stone two rises ahead sits directly in
        # front of the player. Clearing the first rise is not enough.
        rng = Random(0)
        stairs = [(0, 0, 0)]
        for i in range(1, 257):
            stairs.append((i, i, stairs[-1][2] + rng.choice([-2, 2])))
        with TemporaryDirectory() as folder:
            file = Path(folder) / "stairs.course"
            for stones in (stairs, [(z, y, -x) for x, y, z in stairs]):
                file.write_text(layout(stones))
                out = check_output([PLAN, file, "--limit", "100000"], text=True)
                routes = [s.split() for s in out.splitlines() if s.startswith("route ")]
                self.assertTrue(routes)
                trace = replay(file, routes[0][-1])
                self.assertEqual(len(trace), 256 * 9)
                self.assertEqual(trace[-1][10], "1")
                self.assertTrue(all(t[9] == "0" for t in trace))


@unittest.skipUnless(find_spec("numpy"), "need NumPy for proposals")
class Clearance(unittest.TestCase):
    def test_masks(self):
        for _, _, source, _, target in transitions():
            for p in (source, target):
                for x, v in zip(p[:2], p[2:]):
                    self.assertLessEqual(abs(x), 760000)
                    self.assertLessEqual(abs(5 * v + x), 35000)
        for first in (False, True):
            rejected = set()
            for h, n in TIMES.items():
                for x, z in free(n):
                    p = x, h, z
                    m = mask(p, first)
                    if m is None:
                        rejected.add(p)
                        continue
                    self.assertNotIn(ORIGIN, m)
                    self.assertNotIn(p, m)
            self.assertEqual(rejected, {(0, h, 0) for h in (1, -1, -2, -3)})

    def test_forward(self):
        # No need to test longer words. Every mask sees at most one
        # previous and one following column. Each neighbor is safe.
        words = [(x, h, z) for h, n in TIMES.items() for x, z in free(n) if x > 0]
        self.assertEqual(len(words), 271)
        for p in words:
            x, h, z = p
            cover = mask(p) | mask(p, True)
            self.assertTrue(all(-2 < i < x + 2 for i, j, k in cover))
            for q in words:
                a, b, c = q
                self.assertNotIn((x + a, h + b, z + c), cover)
                self.assertNotIn((-a, -b, -c), mask(p, resets(q)))

    def test_return_to_rest(self):
        mid, goal = (1, -2, 0), (4, -2, 2)
        self.assertTrue(resets(mid))
        self.assertIn((-1, 2, 0), mask((3, 0, 2)))
        self.assertNotIn((-1, 2, 0), mask((3, 0, 2), True))
        course = (ORIGIN, mid, goal)
        self.assertEqual(solve(course, ORIGIN, goal), (27, 27, course))
        # An overhead block is a real restriction on an otherwise free jump.
        self.assertIn((0, 3, 0), mask((3, 0, 2), True))
        self.assertEqual(
            solve((ORIGIN, (0, 3, 0), (3, 0, 2)), ORIGIN, (3, 0, 2))[2], ()
        )

    def test_mixed(self):
        for seed in range(16):
            stones = generate(seed)
            self.assertEqual(solve(stones, stones[0], stones[-1])[:2], (568, 568))


def controls(h, x, z):
    from test_coupled import Chain, headings, square

    n = TIMES[h]
    for launch, control, offset in [(JUMP, "wrj", 90), ((546, 9800), "sj", -90)]:
        stations = {}
        if h == 1:
            stations[2] = ((x - 1.6, 0), (0.785, 2))
        if not x and h < 0:
            for i in range(11, 17):
                stations[i] = ((1.5, 0), (0.685, 2))
        elif h < 0:
            stations[11] = ((x + 1, 0), (x + 0.18, 7))
        stations[n - 1] = square((x, z), 0.757)
        stations[n] = square((x, z), 0.789)
        ticks = [launch] + [AIR] * (n - 1)
        legs = [
            Leg.from_ticks(ticks[a:b]) for a, b in zip([0] + list(stations), stations)
        ]
        for u in headings(Chain(legs, list(stations.values()))):
            yield [
                (
                    control if i == 0 else "war",
                    degrees(atan2(b, a)),
                    offset if i == 0 else 45,
                )
                for i, (a, b) in enumerate(u)
            ]


def record(folder, h, x, z):
    n = TIMES[h]
    variants = {}
    for s, sx, sz in product([0, 1], [-1, 1], [-1, 1]):
        a, b = (z, x) if s else (x, z)
        a *= sx
        b *= sz
        file = folder / f"{h}_{a}_{b}.course"
        text = f"start 0 0 0\ngoal {a} {h} {b}\n"
        file.write_text(text)
        variants[a, b] = (s, sx, sz, file, text)
    for u in controls(h, x, z):
        for k, (s, sx, sz, file, text) in list(variants.items()):
            word = ",".join(
                key
                + str(
                    round(
                        (180 if sx < 0 else 0) + sx * sz * ((90 - v) if s else v) - o, 6
                    )
                )
                for key, v, o in u
            )
            rows = replay(file, word)
            if [int(s[0]) for s in rows if s[10] == "1"] == [n]:
                file.write_text(f"# best {n} {word}\n" + text)
                del variants[k]
        if not variants:
            return
    raise AssertionError(list(variants))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    for h, n in TIMES.items():
        for x, z in sorted(free(n)):
            if x >= z >= 0 and (x or h <= -4):
                record(folder, h, x, z)
    # A vertical holding jump comes back to the very same cube.
    (folder / "hold.course").write_text(
        "# best 12 j" + ",x" * 11 + "\nstart 0 0 0\ngoal 0 0 0\n"
    )
    course = (ORIGIN, (1, -2, 0), (4, -2, 2))
    refit(course, course, folder / "reset.course")
