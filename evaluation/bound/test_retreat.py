"""Retreat on a single stone. See FINDINGS.md for the argument about the tick."""

import struct
import unittest
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from test_roofs import PLAN, number, replay

COURSE = """start 0 0 0
stone 0 0 3
goal 5 0 3
"""


# Opposite corners in (x, z, vx, vz), with the rest as at touchdown.
SHORT = (1.171, 2.71, .006, .10), (1.195, 3.35, .0074, .23)
LONG = (1.291, 2.71, .010, .10), (1.299, 3.35, .012, .23)


def ending(back):
    return back + ["war-45"] * 3 + ["wrj-90", "war-45"] + ["war"] * 10


def route(yaw, back):
    return ",".join([f"wrj-{yaw}", "wr10"] + ["wr"] * 10 + ending(back))


def corner(path, point, back):
    x, z, vx, vz = point
    motion = (x, 1.0, z, vx, -0.0784000015258789, vz)
    bits = [str(struct.unpack("q", struct.pack("d", n))[0]) for n in motion]
    start = " ".join(bits + ["1", "1", "0"])
    word = ",".join(ending(back))
    trace = check_output([PLAN, path, "--from", start, "--replay", word], text=True)
    return [row.split() for row in trace.splitlines()]


# Integer millionths. Round up and give an extra unit for each move and drag.
def carry(move, drag=546001):
    return (move * drag + 999999) // 1000000 + 1


def reach(x, v):
    for t in range(11):
        move = v + (330100 if t == 0 else 26100)
        x += move + 1
        v = carry(move, 546001 if t == 0 else 910001)
    return x


class Retreat(unittest.TestCase):
    def test_strip(self):
        # Stay at x >= 1.17. If still within reach of the floor at
        # x <= 1.301, the last two air moves together advance at most .131.
        # Allow a millionth per move for snapping. Edge holds cannot
        # shorten moves 10 to 12, even if sneak is down.
        air = carry((131000 + 2 + 26100) // 2, 910001)
        self.assertLess(air, 73000)
        # A jump back to this block may land beyond the edge.
        self.assertLess(carry(73000 + 26100, 910001), 91000)

        # Ground step ending inside, without sneak. Even discarding
        # a whole tiny move changes the observed length by < .00032.
        self.assertLess(carry(131000 + 320), 73000)
        # From inside, last tick's sneak slows the next push.
        step = max(73000 + 130100, 112000 + 55300)
        self.assertLess(carry(step), 112000)
        self.assertLess(1301000 + step + 1, 1505000)
        self.assertLess(reach(1505000, 112000), 4699000)

        # After the first retreat, at most two more runs cannot suffice.
        first = 130100
        second = carry(first) + 130100
        self.assertLess(1170000 + first + second + 2, 1505000)
        self.assertLess(carry(second), 112000)

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_two_arrivals(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "retreat.course"
            path.write_text(COURSE)
            short = ["war135"]
            long = ["war135", "war68"]
            for yaw, back, other, box in [(34.6, short, long, SHORT), (39, long, short, LONG)]:
                wrong = replay(path, route(yaw, other))
                self.assertFalse(any(r[10] == "1" for r in wrong))
                rows = replay(path, route(yaw, back))
                self.assertEqual(len(rows), 27 + len(back))
                self.assertEqual([i for i, r in enumerate(rows, 1) if r[10] == "1"], [len(rows)])
                self.assertTrue(all(r[7] == "1" for r in rows[11:-12]))
                for i, low, high in zip((1, 3, 4, 6), *box, strict=True):
                    self.assertTrue(low <= number(rows[11][i]) <= high)
                crossing = next(i for i, r in enumerate(rows[12:], 1) if number(r[1]) < 1.17)
                self.assertEqual(crossing, len(back))

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_shared_endings(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "retreat.course"
            path.write_text(COURSE)
            for (low, high), back in [(SHORT, ["war135"]), (LONG, ["war135", "war68"])]:
                self.assertTrue(1.17 <= low[0] <= high[0] <= 1.299)
                self.assertTrue(.003 < low[2] <= high[2] <= .073)
                if len(back) == 2:
                    self.assertGreater(low[0] + low[2] - .1301, 1.17)
                # Both endpoints stay on the same branch of the tick.
                # Between them each component is monotone in its inputs.
                lo = corner(path, low, back)
                hi = corner(path, high, back)
                self.assertEqual(len(lo), len(back) + 15)
                for i, (a, b) in enumerate(zip(lo, hi, strict=True)):
                    self.assertEqual(a[7:], b[7:])
                    self.assertEqual(a[7], str(int(i < len(lo) - 12 or i == len(lo) - 1)))
                    self.assertEqual(a[10], str(int(i == len(lo) - 1)))
                    self.assertTrue(number(b[4]) < -.03 or number(a[4]) > .03)
                    self.assertGreater(number(a[6]), .001)
                    self.assertTrue(2.701 < number(a[3]) <= number(b[3]) < 4.299)
                    if i < len(lo) - 13:
                        self.assertTrue(.9 < number(a[1]) <= number(b[1]) < 1.29999)
                    if i >= len(lo) - 2:
                        self.assertTrue(4.701 < number(a[1]) <= number(b[1]) < 6.299)


if __name__ == "__main__":
    unittest.main()
