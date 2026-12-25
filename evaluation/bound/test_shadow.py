"""Round a continuous slalom by turning two air pushes per rise.

Run with python -m unittest discover -s evaluation/bound. As a script,
pass the plan binary to feed back the simulated state once per rise.
The resulting course and its route go to stdout. With --naive, print
just the input prefix through the first missed landing.
"""

import struct
import subprocess
import sys
import tempfile
import unittest
from cmath import phase, rect
from fractions import Fraction as Q
from math import prod, sqrt, tau
from pathlib import Path

from test_slalom import RISES, course, headings

K = [0.546000063419342] + [0.9100000262260437] * 8
R = [0.2 + 0.9800000190734863 * 0.1300000101327896] + [
    sqrt(2) * 0.7071067094802856 * 0.025999998673796654
] * 8
STEP = tau / 65536


def gains(drag):
    """Solve w[i] = 1 + k[i] w[i+1] on a repeating schedule."""
    w = 0
    for k in reversed(drag):
        w = 1 + k * w
    start = w / (1 - prod(drag))
    weights = []
    w = start
    for k in reversed(drag):
        w = 1 + k * w
        weights.append(w)
    return weights[::-1]


W = gains(K)


def cross(a, b):
    return (a.conjugate() * b).imag


def turn(pushes, weights, debt, i, j):
    """Turn two pushes to cancel the weighted error to first order."""
    p, q = 1j * weights[i] * pushes[i], 1j * weights[j] * pushes[j]
    det = cross(p, q)
    angles = list(map(phase, pushes))
    angles[i] -= cross(debt, q) / det
    angles[j] -= cross(p, debt) / det
    return angles


def reference(rise):
    # Mirrored half-steps plus a slight bias. Nearest yaw rounds both
    # signs south, although the continuous path barely drifts south.
    sign = 1 if rise % 2 else -1
    for j, n in enumerate(headings(rise)):
        index = sign * n + (sign * 0.5 + 0.002 if j == 5 else 0)
        yield rect(R[j], STEP * index)


def fly(x, v, pushes):
    for k, u in zip(K, pushes, strict=True):
        x += v + u
        v = k * (v + u)
        yield x, v


def keys(angles):
    for j, a in enumerate(angles):
        index = round(a / STEP)
        yield ("wrj" if j == 0 else "war") + str(index * 360 / 65536 - (90 if j == 0 else 45))


def number(bits):
    return struct.unpack("d", struct.pack("q", int(bits)))[0]


def replay(binary, path, feedback):
    state = []
    x = 0j
    v = 0j
    debt = 0j
    route = []
    worst = 0
    for rise in range(1, RISES + 1):
        pushes = list(reference(rise))
        angles = turn(pushes, W, debt if feedback else 0j, 4, 8)
        word = list(keys(angles))
        route.extend(word)
        lines = subprocess.check_output(
            [binary, path, *state, "--replay", ",".join(word)], text=True
        ).splitlines()
        ideal = fly(x, v, pushes)
        for j, ((x, v), line) in enumerate(zip(ideal, lines, strict=True)):
            fields = line.split()
            if int(fields[7]) != (j == 8):
                tick = 9 * (rise - 1) + j + 1
                if not feedback and tick == 630:
                    return route
                raise ValueError(f"ground differs on tick {tick}")
            actual = complex(number(fields[1]) - 0.5, number(fields[3]) - 0.5)
            velocity = complex(number(fields[4]), number(fields[6]))
            worst = max(worst, abs(actual - x))
            debt = actual - x + W[(j + 1) % 9] * (velocity - v)
        if feedback and (abs(debt) > 0.00017 or worst > 0.000345):
            raise ValueError(f"outside error bound at rise {rise}")
        state = ["--from", " ".join(fields[1:10] + fields[11:])]
    if not feedback:
        raise ValueError("expected a miss on tick 630")
    if fields[10] != "1":
        raise ValueError("missed goal")
    print(f"maximum position error {worst:.9g}", file=sys.stderr)
    return route


class Shadow(unittest.TestCase):
    def test_disk_bound(self):
        # Rounded outward. Use 0, backward diagonal, sprint diagonal
        # and (on launches) sprint forward, all at arbitrary headings.
        air = 1 / (1 - Q(K[1]))
        ground = 1 + Q(K[0]) * air
        eta = Q(".000317")
        error = Q(".0000481") * Q(".328") + eta
        self.assertLess(error + Q(".003001"), Q(".00334"))
        diagonal = Q(0.7071067094802856)
        walk = diagonal * Q(0.10000000149011612)
        run = diagonal * Q(0.1300000101327896)
        self.assertLess(Q(".09999") ** 2, 2 * walk**2)
        self.assertLess(2 * walk**2, Q(".101") ** 2)
        self.assertLess(2 * run**2, Q(".131") ** 2)
        kick = (Q(".2") + run) ** 2 + run**2
        self.assertLess(Q(".306") ** 2, kick)
        self.assertLess(kick, Q(".30606") ** 2)
        gap = (Q(".30606") - Q(".09999")) / 2
        bound = max(ground * (gap + error), air * (Q(".014") + error))
        self.assertLess(bound + air * eta, Q(".735"))

    def test_periodic_bound(self):
        # All rounding and movement allowances here are hypotheses.
        k = list(map(Q, K))
        w = gains(k)
        r = list(map(Q, R))
        a = [wi * ri for wi, ri in zip(w, r)]
        for i, wi in enumerate(w):
            self.assertEqual(wi, 1 + k[i] * w[(i + 1) % 9])
        self.assertLess(sum(a), Q("3.42"))
        self.assertGreater(min(a[4], a[8]), Q(".16"))
        debt = Q(".00017")
        turn = debt / Q(".99")
        noise = sum(a) * Q(".0000481") + 9 * Q(".0000002")
        remainder = turn**2 / Q(".16")
        self.assertLess(noise + remainder, debt)
        self.assertLess(turn + debt + max(w) * Q(".0000002"), Q(".000345"))

    def test_rounding(self):
        # Ideal table angles, free motion. Actual game bits are tested
        # separately by evaluation/vanilla/Shadow.java.
        for feedback in (False, True):
            x = v = y = speed = debt = 0j
            worst = 0
            for rise in range(1, RISES + 1):
                pushes = list(reference(rise))
                angles = turn(pushes, W, debt if feedback else 0j, 4, 8)
                rounded = [rect(r, round(a / STEP) * STEP) for a, r in zip(angles, R)]
                ideal, actual = fly(x, v, pushes), fly(y, speed, rounded)
                for (x, v), (y, speed) in zip(ideal, actual, strict=True):
                    worst = max(worst, abs(y - x))
                debt = y - x + W[0] * (speed - v)
            if feedback:
                self.assertLess(worst, 0.00002)
            else:
                self.assertGreater(worst, 0.002)

    def test_continuous_slalom(self):
        x = v = 0j
        for rise in range(1, RISES + 1):
            pushes = list(reference(rise))
            self.assertGreater(abs(cross(pushes[4], pushes[8])), 0.99 * R[4] * R[8])
            ideal = fly(x, v, pushes)
            for j, (x, v) in enumerate(ideal):
                self.assertGreater(abs(v), 0.17)
                if j == 7 or (rise == RISES and j == 8):
                    width = 0.425 if 4 < rise < RISES else 0.8
                    self.assertLess(abs(x.real - 2 * rise), width - 0.00036)
                    self.assertLess(abs(x.imag - (1 if rise % 2 else -1)), width - 0.00036)


if __name__ == "__main__":
    _, binary, *options = sys.argv
    _, layout = course(RISES).split("\n", 1)
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "slalom.course"
        path.write_text(layout)
        route = replay(binary, path, "--naive" not in options)
        if "--naive" in options:
            print(",".join(route))
        else:
            print(f"# best {len(route)} {','.join(route)}")
            print(layout, end="")
