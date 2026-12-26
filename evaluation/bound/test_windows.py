"""Run directly to print the 64-section course with its winning keys."""

import unittest
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from contacts import START, falls, read
from windows import (
    POINT,
    arcs,
    contains,
    expand,
    footprint,
    graph,
    intersect,
    lower,
    successors,
)

JUMPS = Path(__file__).resolve().parents[1] / "challenges/jumps"
PLAN = Path("scratch/bazel-bin/evaluation/plan/plan")


def banks(n, pillar=4):
    blocks = {(0, 0, z) for z in [*range(7), 11, 16]}
    for i in range(n):
        z = 16 + 22 * i
        blocks.update((0, 0, z + j) for j in [*range(5, 13), 17, 22])
        blocks.update((pillar, y, z + 3) for y in (0, 1))
    return blocks, (0, 0, 16 + 22 * n)


def route(n):
    def jump(ease):
        return ["wrj0"] + ["wr0"] * ease + ["war45"] * (11 - ease)

    keys = jump(0) * 4
    for i in range(n):
        keys += ["war45"] * (4 if i == 0 else 3)
        # Ease off early to hit the far edge of the eight-block bank.
        for ease in (11, 11, 3) if i == 0 else (11 if i == 1 else 9, 0, 0):
            keys += jump(ease)
        keys += jump(0) * 2
    return keys


def course(n):
    blocks, goal = banks(n)
    keys = route(n)
    lines = [f"# best {len(keys)} {','.join(keys)}"]
    for b in sorted(blocks):
        kind = "start" if b == START else "goal" if b == goal else "stone"
        lines.append(f"{kind} {b[0]} {b[1]} {b[2]}")
    return "\n".join(lines) + "\n"


class Windows(unittest.TestCase):
    def test_two_kinds_of_overlap(self):
        # The axes alone overlap. The diagonal separates.
        p = expand(POINT, 260000)
        q = footprint((1, 0, 1))
        self.assertIsNone(intersect(p, q))
        self.assertTrue(contains(expand(POINT, 300000), p))
        self.assertIsNotNone(intersect(expand(POINT, 300000), q))

    def test_heights(self):
        for y in range(-64, 320):
            paths = arcs(y)
            for (jump, gate), times in paths.items():
                if gate == (0, y + 2):  # Short pose, 0.4 above the floor.
                    self.assertEqual(times[y], 4)
                    continue
                stop = 0 if not gate else -1 if gate[1] is None else gate[0] + 1
                for b, t in times.items():
                    if b >= -64:
                        self.assertEqual(falls(jump, stop)[b - y], t)

    def test_retry(self):
        # A bottom face can supply the step height without a floor at b.
        b = (1, 0, 0)
        blocks = {START, (1, 1, 0)}
        args = graph(blocks)
        ground = list(successors(*args, START, expand(POINT, 150000), 0))
        self.assertIn((1, b), [(n, k) for n, k, _, _ in ground])
        self.assertNotIn(b, [k for n, k, _, _ in ground if n > 1])
        self.assertIn((2, START), [(n, k) for n, k, _, _ in ground])

    def test_complete_trees(self):
        # No speed bins, merging or dominance. Every generated state must
        # still be covered by the lower bound at that time.
        for name in ("basic/bridge", "basic/ceiling", "chain/1-1-1-1"):
            blocks, goal = read(JUMPS / (name + ".course"))
            bound = lower(blocks, goal, horizon=15)
            args = graph(blocks)
            pending = [(0, START, POINT, 0)]
            while pending:
                t, b, p, v = pending.pop()
                if b[1] == goal[1]:
                    self.assertIsNone(intersect(p, footprint(goal)))
                for n, k, q, w in successors(*args, b, p, v):
                    if t + n < bound:
                        pending.append((t + n, k, q, w))

    def test_courses(self):
        for name, ticks in [
            ("chain/4-4-4", 64),
            ("chain/reversal", 62),
            ("chain/up-down", 47),
            ("chain/long-short-turn", 47),
            ("basic/turn", 25),  # Scalar speed misses a tick on the turn.
        ]:
            self.assertEqual(lower(*read(JUMPS / (name + ".course"))), ticks)

    def test_long_course(self):
        for n in (1, 4, 64):
            self.assertEqual(len(route(n)), 49 + 63 * n)
            self.assertEqual(lower(*banks(n)), len(route(n)))
        self.assertEqual(lower(*banks(4), horizon=200), 200)
        self.assertEqual(lower(*banks(4, pillar=3)), 294)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_replay(self):
        with TemporaryDirectory() as folder:
            file = Path(folder) / "banks.course"
            for n in (1, 2, 4, 8, 16, 32, 64):
                file.write_text(course(n))
                word = ",".join(route(n))
                rows = check_output([PLAN, file, "--replay", word], text=True)
                wins = [
                    int(r.split()[0]) for r in rows.splitlines() if r.split()[10] == "1"
                ]
                self.assertEqual(wins, [49 + 63 * n])


if __name__ == "__main__":
    print(course(64), end="")
