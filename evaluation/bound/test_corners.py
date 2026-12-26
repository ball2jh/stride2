"""Exact departures after passing the outside corner of a single post."""

import struct
import unittest
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

from corners import RUN, STRAIGHT, approach, exits, keys

PLAN = Path("scratch/bazel-bin/evaluation/plan/plan")


def garden(n, seed, missing):
    rng = Random(seed)
    floors, posts = set(), set()
    for x in range(-2, 2 * n + 3):
        for z in range(-2, 2 * n + 3):
            if (x == z == 0) or (x % 2 and z % 2):
                continue
            if rng.random() >= missing:
                group = floors if x % 2 or z % 2 else posts
                group.add(complex(x, z))
    return floors, posts, complex(2 * n - 1, 2 * n - 1)


def course(floors, posts, goal):
    def point(p, y):
        return f"{int(p.real)} {y} {int(p.imag)}"

    yield "start 0 0 0"
    for p in posts:
        yield f"fill {point(p, 1)} {point(p, 3)}"
    for p in floors:
        yield "stone " + point(p, 0)
    yield "goal " + point(goal, 0)


def replay(path, word):
    rows = check_output([PLAN, path, "--replay", word], text=True).splitlines()
    # Keep the raw position and velocity bits (including signed zeros),
    # flags and memory. Only the tick number is irrelevant.
    return [tuple(row.split()[1:]) for row in rows]


def number(bits):
    return struct.unpack("d", struct.pack("q", int(bits)))[0]


@unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
class Corners(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "corners.course"

    def test_order(self):
        self.path.write_text("start 0 0 0\nstone 1 0 0\nstone 2 1 0\ngoal 4 0 1\n")

        def run(angle, jump):
            word = f"wr-{angle},wr,wr,wr,wr-85,wr,wr-62,wrj-{jump},wr-90" + ",wr" * 10
            return replay(self.path, word)

        self.assertEqual(run(41, 120)[6][6], "0")  # Already off the floor.
        self.assertEqual(run(47, 120)[6][8], "1")  # Hard hit cancels sprint.
        for jump in (120, 141, 142):
            traces = [run(a, jump) for a in range(42, 47)]
            self.assertEqual(len({p[6] for p in traces}), 5)
            self.assertEqual(len({p[7] for p in traces}), 5 if jump == 142 else 1)
            for p in traces:
                self.assertEqual(number(p[7][3]) == 0, jump == 142)
                self.assertEqual(number(p[7][5]) == 0, jump != 142)
                self.assertEqual(p[-1][9] == "1", jump != 142)

    def test_two_ways_around(self):
        floors, posts, _ = garden(7, 0, 0)
        self.path.write_text("\n".join(course(floors, posts, 9 + 3j)))
        arrivals, departures = set(), set()
        for word in ("SSTT", "TTSS"):
            traces = []
            for offset in range(-5, 6):
                here = (3 + 1j, 1, 1j)
                route = list(keys(here, RUN))
                for move in word:
                    there, motion = list(exits(here))[int(move == "T")]
                    route.extend(keys(here, motion[:-1] + (motion[-1] + offset,)))
                    here = there
                self.assertEqual(here, (9 + 3j, 1, 1j))
                route.extend(keys(here, STRAIGHT))
                trace = replay(self.path, ",".join(route))
                self.assertEqual(trace[66][9], "1")
                traces.append(trace)
                arrivals.add(trace[54])
                departures.add(trace[55])
            # All eleven versions meet after each launch. The choice can
            # therefore be made independently at the four landings.
            for i in (19, 31, 43, 55):
                self.assertEqual(len({p[i] for p in traces}), 1)
        self.assertEqual((len(arrivals), len(departures)), (22, 1))

    def test_fifty_eight_landings(self):
        layout = garden(24, 103, 0.15)
        self.path.write_text("\n".join(course(*layout)))
        word = approach(*layout)
        self.assertIsNotNone(word)
        reference = replay(self.path, word)
        self.assertEqual(len(reference), 715)
        self.assertEqual(reference[-1][9], "1")
        for offset in range(-5, 6):
            if offset == 0:
                continue
            route = word.split(",")
            # Landing on tick 19, then every 12 ticks up to the goal.
            for i in range(18, len(route) - 1, 12):
                route[i] = f"wr{int(route[i][2:]) + offset}"
            actual = replay(self.path, ",".join(route))
            self.assertEqual(actual[19::12], reference[19::12])
            self.assertEqual(actual[-1], reference[-1])

    def test_missing_posts_and_floors(self):
        for n, seed, ticks in ((12, 5, 307), (24, 1, 583), (24, 4, 571)):
            with self.subTest(n=n, seed=seed):
                layout = garden(n, seed, 0.1)
                self.path.write_text("\n".join(course(*layout)))
                word = approach(*layout)
                self.assertIsNotNone(word)
                trace = replay(self.path, word)
                self.assertEqual(len(trace), ticks)
                self.assertEqual([i for i, p in enumerate(trace) if p[9] == "1"], [ticks - 1])


if __name__ == "__main__":
    unittest.main()
