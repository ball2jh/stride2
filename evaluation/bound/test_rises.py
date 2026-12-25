"""Print the branching climb and its replay, or check the potential as tests."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from rises import SPEED, START, ceiling, check, fits, layers, read, solve

N = 205


def gates(n):
    """Two lanes, with a crossing on every sixth rise after the first six."""
    blocks = {START}
    for y in range(1, n):
        beside = y >= 11 and y % 6 in (1, 5)
        blocks.add((2 * y, y, -3 if y == 1 or beside else -4))
        if y == 1:
            blocks.add((1, 1, 2))
        else:
            x = min(3 * y - 2, 2 * y + 4)
            blocks.add((x, y, 3 if beside else 4))
            blocks.add((x, y, 5 if beside else 6))
        if y >= 12 and y % 6 == 0:
            blocks.add((2 * y - 2, y, 0))
    goal = (2 * n, n, -4)
    return blocks | {goal}, goal


def course(n):
    blocks, goal = gates(n)
    route = ["war-90", "war", "wrj-158.29999"] + ["wr"] * 8
    route += ["wrj-99.589134", "war-54.589134"] + ["war"] * 7
    route += ["wrj-68"] + ["x"] * 8
    for y in range(4, n + 1):
        route += ["wrj-90"] + ["x"] * 7 + ["war-45" if y % 10 else "x"]
    lines = [f"# best {len(route)} {','.join(route)}"]
    for b in sorted(blocks):
        kind = "start" if b == START else "goal" if b == goal else "stone"
        lines.append(f"{kind} {b[0]} {b[1]} {b[2]}")
    return "\n".join(lines) + "\n"


class Rises(unittest.TestCase):
    def test_closed_form(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "gates.course"
            path.write_text(course(N))
            blocks, goal = read(path)
        self.assertEqual((blocks, goal), gates(N))
        rows = layers(blocks, goal)
        label = {b: 2 if b[2] < 0 else 0 for b in blocks}
        self.assertEqual(check(blocks, goal, label), 1847)
        self.assertEqual(solve(rows), label)
        self.assertEqual(check(blocks, goal, solve(rows, False)), 1845)
        self.assertEqual(check(blocks, goal, solve(rows, speed=395000)), 1846)

    def test_independent_gaps(self):
        # Take the last bridge. On levels 2 through 202 either positive
        # lane stone works. No paths need to be listed.
        blocks, goal = gates(N)
        previous = {START}
        choices = 1
        for y, row in enumerate(layers(blocks, goal)[1:], 1):
            if y == N:
                next_row = {goal}
            elif y == N - 2:
                next_row = {b for b in row if b[2] == 3}
            elif y == N - 1:
                next_row = {b for b in row if b[2] == 0}
            else:
                next_row = {b for b in row if b[2] > 0}
            choices *= len(next_row)
            for a in previous:
                for b in next_row:
                    self.assertTrue(fits(a, b, 0, SPEED))
            previous = next_row
        self.assertEqual(choices, 2**201)

    def test_two_crossings(self):
        folder = Path(__file__).resolve().parents[1] / "challenges/jumps/chain"
        blocks, goal = read(folder / "two-crossings.course")
        label = {b: 2 if b[2] < 0 else 0 for b in blocks}
        self.assertEqual(check(blocks, goal, label), 173)

    def test_turn(self):
        for i, j, bound in [(0, 0, 16858912), (1, 0, 17036644), (0, 1, 17551359)]:
            self.assertEqual(ceiling(False, i, j, SPEED), bound)

    def test_break_certificate(self):
        blocks, goal = gates(19)
        label = solve(layers(blocks, goal))
        with self.assertRaises(ValueError):
            check(blocks, goal, label | {(1, 1, 2): 1})
        # Moving a bridge one block can invalidate the price on its exit.
        old, new = (22, 12, 0), (23, 12, 0)
        blocks.remove(old)
        blocks.add(new)
        label[new] = label.pop(old)
        with self.assertRaisesRegex(ValueError, "unpaid rise"):
            check(blocks, goal, label)

    def test_reject_low_ceiling(self):
        blocks, goal = gates(19)
        with self.assertRaisesRegex(ValueError, "overhead"):
            layers(blocks | {(0, 4, 0)}, goal)


if __name__ == "__main__":
    print(course(N), end="")
