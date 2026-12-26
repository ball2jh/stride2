"""Check every mixture of two fixed input sequences on level stone.

Run directly to print a course with 169 forks and an alternating route.
"""

import unittest
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from test_roofs import PLAN, number, replay
from test_schedules import branching_course, keys
from windows import lower, read


def fork_keys(side):
    # Degrees from east. Fit two jumps back to the center line with
    # speed (.22, 0). The opening starts from rest, the rest mirror.
    if side:
        angles = [
            49.65458, -53.94845, -19.63888, 16.93047,
            -51.97763, 75.38095, -4.61296, 10.07721,
        ]
        angles = [side * a for a in angles]
    else:
        angles = [
            -0.00494, -0.0008, 0.02059, 0.17374,
            -22.36381, 102.08886, -2.67009, -13.19037,
        ]
    for i in (0, 4):
        a, b, c, d = angles[i : i + 4]
        yield f"wrj{a-90:.5f}"
        for angle, count in [(b, 4), (c, 4), (d, 3)]:
            yield f"war{angle-45:.5f}"
            yield from ["war"] * (count - 1)


def forks(choices):
    sections = [0, *choices]
    word = ",".join(key for side in sections for key in fork_keys(side))
    lines = [f"# best {24*len(sections)} {word}", "start 0 0 0"]
    for i in range(len(sections)):
        for z in ((-1, 1) if i else (0,)):
            lines.append(f"stone {6*i+3} 0 {z}")
        kind = "goal" if i + 1 == len(sections) else "stone"
        lines.append(f"{kind} {6*i+6} 0 0")
    return "\n".join(lines) + "\n"


def corners(ends):
    # Use the original bits. Speeds can be negative, so order by value.
    for choose in (min, max):
        state = ends[0][1:10]
        for j in (1, 3, 4, 6):
            state[j - 1] = choose((row[j] for row in ends), key=number)
        yield " ".join(state)


class Forks(unittest.TestCase):
    def test_time(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "forks.course"
            path.write_text(forks([1] * 169))
            self.assertEqual(lower(*read(path)), 4080)

    def check_section(self, path, starts, word, points, index, last):
        traces = []
        for start in starts:
            out = check_output([PLAN, path, "--from", start, "--replay", word], text=True)
            traces.append([s.split() for s in out.splitlines()])
        lo, hi = traces
        self.assertEqual(len(lo), 12 * len(points))
        for t, (a, b) in enumerate(zip(lo, hi, strict=True), 1):
            # On level stone without a speed reset or tiny component,
            # each rounded horizontal update preserves order. Check the
            # hypotheses again before using the next box.
            self.assertEqual(a[7:10], [str(int(t % 12 == 0)), "1", "0"])
            self.assertEqual(a[7:11], b[7:11])
            self.assertEqual((a[2], a[5]), (b[2], b[5]))  # height and vertical speed
            if t % 12:
                self.assertGreater(number(a[2]), 1.0)
            else:
                self.assertEqual(number(a[2]), 1.0)
            for j in (1, 3, 4, 6):
                self.assertLessEqual(number(a[j]), number(b[j]))
            self.assertGreater(number(a[4]), 0.1)
            self.assertTrue(number(a[6]) > 5e-7 or number(b[6]) < -5e-7)
            self.assertEqual(a[10] == "1", last and t == len(lo))
            # Support uses the footprint BEFORE the landing move.
            # Check the final footprint as well for the goal.
            if t % 12 == 11 or t == len(lo):
                x, z = points[(t - 1) // 12]
                center = index * points[-1][0] + x + 0.5
                for row in (a, b):
                    self.assertLess(abs(number(row[1]) - center), 0.57)
                    self.assertLess(abs(number(row[3]) - 0.5 - z), 0.57)
        return lo[-1], hi[-1]

    def check_all(self, text, controls, count, landings):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "row.course"
            path.write_text(text)
            opening = replay(path, ",".join(controls(0)))
            self.assertEqual(len(opening), 12 * len(next(iter(landings.values()))))
            ends = [opening[-1]]
            self.assertEqual(ends[0][7:10], ["1", "1", "0"])
            self.assertGreater(number(ends[0][4]), 0.1)
            for i in range(1, count + 1):
                starts = list(corners(ends))
                ends = []
                for choice, points in landings.items():
                    word = ",".join(controls(choice))
                    ends.extend(self.check_section(path, starts, word, points, i, i == count))

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_all_forks(self):
        self.check_all(
            forks([1] * 169), fork_keys, 169,
            {side: [(3, side), (6, 0)] for side in (-1, 1)},
        )

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_all_skips(self):
        self.check_all(
            branching_course([1] * 64), keys, 64,
            {j: [(2 * j, 0), (6, 0), (10, 0)] for j in (1, 2)},
        )


if __name__ == "__main__":
    print(forks([1, -1] * 84 + [1]), end="")
