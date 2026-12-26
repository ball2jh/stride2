"""Inspect the displacement tables and write full routes for Minecraft.

Run this script with an empty output directory to check all precisions
and generate sixteen complete traces representing 16**32 key strings.
"""

import sys
import unittest
from importlib.util import find_spec
from itertools import product
from pathlib import Path
from random import Random
from struct import pack, unpack
from subprocess import check_output
from tempfile import TemporaryDirectory

from contacts import read
from test_roofs import PLAN, number, replay

if find_spec("numpy"):
    from anchor import (
        PUSH,
        K,
        N,
        anchors,
        choices,
        coverage,
        keys,
        parities,
        play,
        reset,
    )


def bits(n):
    return str(unpack("q", pack("d", n))[0])


def player(x, z, vx=0, vz=0):
    return [bits(a) for a in (x, 1, z, vx, -0.0784000015258789, vz)] + ["1", "1", "0"]


def samples(path, x, z):
    path.write_text("start 0 0 0\n" + f"stone {x} 4 {z}\n" + "goal 7 0 7\n")
    assert (x, 4, z) in set(anchors(read(path)[0]))
    rng = Random(7)
    ends = set()
    for i in range(60):
        dx, dz = (rng.uniform(-0.79999, 0.79999) for _ in range(2))
        if i < 4:
            dx, dz = [-0.79999, 0.79999][i // 2], [-0.79999, 0.79999][i % 2]
        state = player(
            x + 0.5 + dx,
            z + 0.5 + dz,
            0.22 if dx > 0 else -0.22,
            0.22 if dz > 0 else -0.22,
        )
        state[1] = bits(5)
        word, final = reset(path, state, (x, 4, z))
        assert len(word) <= 99
        ends.add(tuple(final))
    assert len(ends) == 1


def headings(folder):
    """Check the impulse table under all 65,536 game headings."""
    text = "start 0 0 0\ngoal 0 0 3\n"
    for first in range(0, N // 2, 1024):
        path = folder / f"heading-{first}.course"
        path.write_text(text)
        order = [k for a in range(first, first + 1024) for k in (a, a + N // 2)]
        word = ",".join(["c"] + keys(order) + ["x"] * 10 + ["wrj0"] + ["wr"] * 11)
        rows = replay(path, word)
        vx = vz = 0.0
        for k, row in zip(order, rows[1 : 1 + len(order)], strict=True):
            x, z = PUSH[k]
            vx, vz = K * (vx + x), K * (vz + z)
            assert vx * vx + vz * vz > 0.003**2
            assert (vx, vz) == (number(row[4]), number(row[6]))
            assert row[7:10] == ["1", "0", "0"]
        assert [int(row[0]) for row in rows if row[10] == "1"] == [len(rows)]
        path.write_text(f"# best {len(rows)} {word}\n" + text)


def examples(folder, n=32):
    course = ["start 0 0 0"]
    stones = [(0, 0, 0)]
    for i in range(n):
        x, _, z = stones[-1]
        if i % 2:
            x += 3
        else:
            z += 3
        stones.append((x, 0, z))
        course.append(f"stone {x} 0 {z}")
    course.append(f"goal {x + 5} 0 {z}")
    text = "\n".join(course) + "\n"
    folder.mkdir(parents=True, exist_ok=True)
    routes = [[] for _ in range(16)]
    with TemporaryDirectory() as d:
        path = Path(d) / "trial.course"
        path.write_text(text)
        assert set(stones) <= set(anchors(read(path)[0]))
        for i, (x, _, z) in enumerate(stones[1:]):
            a, _, b = stones[i]
            arrived = set()
            left = set()
            for route, (yaw, sign) in zip(
                routes,
                product((0, 7, 21, 28, 34.6, 39, 39.2, 39.3), (-1, 1)),
                strict=True,
            ):
                angle = -90 if i % 2 else 0
                jump = [f"wrj{angle - sign * yaw}"] + [f"wr{angle + sign * 10}"] * 11
                raw = check_output(
                    [
                        PLAN,
                        path,
                        "--from",
                        " ".join(player(a + 0.5, b + 0.5)),
                        "--replay",
                        ",".join(jump),
                    ],
                    text=True,
                )
                row = raw.splitlines()[-1].split()
                state = row[1:10] + row[11:]
                assert row[7] == "1"
                arrived.add(tuple(state))
                keys, final = reset(path, state, (x, 0, z))
                assert len(keys) <= 99
                left.add(tuple(final))
                route.extend(jump + keys + ["x0"] * (99 - len(keys)))
            assert (len(arrived), len(left)) == (16, 1)
        # From rest the 5-block finish begins with a step backwards.
        for j, route in enumerate(routes):
            route += ["w90"] + ["war-45"] * 5 + ["wrj-90", "war-45"] + ["war"] * 10
            word = ",".join(route)
            rows = replay(path, word)
            assert [int(r[0]) for r in rows if r[10] == "1"] == [len(route)]
            for i, (x, _, z) in enumerate(stones[1:], 1):
                row = rows[i * 111 - 1]
                assert (number(row[1]), number(row[3])) == (x + 0.5, z + 0.5)
                assert row[4:] == [
                    "0",
                    "-4633058300709086167",
                    "0",
                    "1",
                    "0",
                    "0",
                    "0",
                    "0:0:0:0:0:0:0:0:-:-",
                ]
            (folder / f"{j}.course").write_text(f"# best {len(route)} {word}\n" + text)


@unittest.skipUnless(
    PLAN.is_file() and find_spec("numpy"), "Build //evaluation/plan and install NumPy"
)
class Anchor(unittest.TestCase):
    def test_approaches(self):
        with TemporaryDirectory() as d:
            examples(Path(d), 1)

    def test_third_heading(self):
        # One approach where the first heading ends in the last millionth
        # on X and the second does the same on Z.
        with TemporaryDirectory() as directory:
            path = Path(directory) / "edge.course"
            path.write_text("start 0 0 0\ngoal 7 0 7\n")
            spawn = player(1.16929591575162, 1.0989967384207033, 0.25, 0.25)
            a, b, c = choices(spawn)
            self.assertGreater(number(play(path, spawn, [a])[0]), 1.299999)
            self.assertGreater(number(play(path, spawn, [b])[2]), 1.299999)
            word, final = reset(path, spawn, (0, 0, 0))
            self.assertEqual(word[0], c)
            self.assertEqual(final[:3], player(0.5, 0.5)[:3])
            self.assertLessEqual(len(word), 99)

    def test_geometry(self):
        stones = {(0, 0, 0), (1, -1, 0), (3, 0, 0), (4, 2, -1), (8, 0, 0), (7, 0, 1)}
        self.assertEqual(set(anchors(stones)), {(0, 0, 0), (4, 2, -1)})


if __name__ == "__main__":
    for b in range(28, 54):
        coverage(b)
        for c in range(28, 54):
            parities(b, c)
    print("All grids covered", flush=True)
    examples(Path(sys.argv[1]))
    print("Replayed all 16 courses", flush=True)
    headings(Path(sys.argv[1]))
    with TemporaryDirectory() as d:
        for stone in (
            (0, 0),
            (-1, -1),
            (-1, 0),
            (0, -1),
            (1, -3),
            (3, -2),
            (-3, -2),
            (127, 2887),
            (2500000, 2700000),
        ):
            samples(Path(d) / "trial.course", *stone)
    print("Checked 540 synthetic approaches")
