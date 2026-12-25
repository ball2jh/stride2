"""Compare dominance with complete timing trees, then check the long row."""

import unittest
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from contacts import UNIT, read, travel
from rhythm import PERIOD, RIM, earliest, successors, supported
from test_sequences import chain

PLAN = Path("scratch/bazel-bin/evaluation/plan/plan")


class Rhythm(unittest.TestCase):
    def test_edges(self):
        for i in (-2, 0, 3):
            x = i * PERIOD
            self.assertEqual(supported(x - RIM, RIM), x - RIM)
            self.assertEqual(supported(x - RIM - 1, RIM), x - PERIOD + RIM)
            self.assertEqual(supported(x + RIM + 1, RIM), x + RIM)

    def test_dominance(self):
        for durations in ((3,), (1, 3), (1, 3, 6)):
            pending = {0: [(0, 0)]}
            for gaps in range(1, 5):
                while True:
                    t = min(pending)
                    row = pending.pop(t)
                    for x, v in row:
                        for dt, end, speed in successors(x, v, durations, RIM):
                            pending.setdefault(t + dt, []).append((end, speed))
                    if max(row)[0] >= gaps * PERIOD - RIM:
                        break
                self.assertEqual(t, earliest(gaps, durations))

    def test_short_jumps(self):
        # The speed bound is preserved by a whole cycle. Three
        # consecutive advances then miss by less than a milliblock.
        distance, _, speed = travel(353131, True, 3)
        self.assertLessEqual(speed, 353131)
        self.assertLess(3 * distance, 6 * UNIT - 2 * RIM)
        self.assertEqual(earliest(128, (3,)), 579)
        self.assertEqual(earliest(128, rim=801000), 540)

    def test_row(self):
        course = (
            Path(__file__).resolve().parents[1] / "challenges/jumps/ceiling/row.course"
        )
        blocks, goal = read(course)
        self.assertEqual(goal, (256, 0, 0))
        self.assertEqual(
            {b for b in blocks if b[1] != 3}, {(x, 0, 0) for x in range(0, 257, 2)}
        )
        self.assertTrue(all((x, 3, 0) in blocks for x in range(257)))
        self.assertEqual(earliest(128), 555)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_diagonal_start(self):
        # The first three gaps all turn the same way. An axis alone
        # schedules the third landing too early to reach its corner.
        with TemporaryDirectory() as directory:
            course = Path(directory) / "bend.course"
            course.write_text("\n".join(chain(128, 2, 3, 22)) + "\n")
            result = check_output([PLAN, course, "--limit", "100000"], text=True)
            first = next(
                line for line in result.splitlines() if line.startswith("route ")
            )
            _, ticks, _, steps, _, word = first.split()
            self.assertLessEqual(int(steps), 100000)
            self.assertLessEqual(int(ticks), earliest(128, (3,)))
            replay = check_output([PLAN, course, "--replay", word], text=True)
            wins = [
                i
                for i, row in enumerate(replay.splitlines(), 1)
                if row.split()[10] == "1"
            ]
            self.assertEqual(wins, [int(ticks)])
