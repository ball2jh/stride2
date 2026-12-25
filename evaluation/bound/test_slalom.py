"""A fixed schedule needing four runs of constant push direction per jump.

Run with python -m unittest discover -s evaluation/bound. To write the
256-rise Minecraft course and its route, run this file directly.
See FINDINGS.md for the model, choice of angles and separation argument.
"""

import unittest
from cmath import phase
from fractions import Fraction as Q
from itertools import combinations, pairwise
from math import cos, isqrt, sin, tau

from separate import AIR, JUMP, UNIT

RISES = 256
TICKS = [JUMP] + [AIR] * 8


def pattern(sideways):
    """Price an indefinitely repeated jump, reflecting z between jumps."""
    q = 0j
    # A pass reduces the error by .546 * .91**8. This is just a proposal.
    for _ in range(24):
        q = q.conjugate()
        prices = []
        for j in reversed(range(9)):
            q = complex(1, sideways if j < 8 else -sideways) + TICKS[j][0] / 1000 * q
            prices.append(q * (0.3274 if j == 0 else 0.026))
    prices.reverse()

    def parts(cuts):
        return pairwise((0, *cuts, 9))

    def score(cuts):
        return sum(abs(sum(prices[i:j])) for i, j in parts(cuts))

    cuts = max(combinations(range(1, 9), 3), key=score)
    indices = []
    for i, j in parts(cuts):
        angle = phase(sum(prices[i:j]))
        indices.extend([round(angle * 65536 / tau)] * (j - i))
    return indices


# Table indices measured from east toward south. Mirror every other jump.
PATTERN = pattern(3.638)


def headings(rise):
    return [5100] * 3 + PATTERN[3:] if rise == 1 else PATTERN


def course(rises):
    route = []
    blocks = [
        "start 0 0 0",
        "shape end_rod[facing=up] 0,16 6,0,6,10,16,10 washed dam=no",
    ]
    for i in range(1, rises + 1):
        sign = 1 if i % 2 else -1
        item = "stone" if i <= 4 else "end_rod[facing=up]"
        if i == rises:
            item = "goal"
        blocks.append(f"{item} {2 * i} {i} {sign}")
        previous = None
        for j, index in enumerate(headings(i)):
            keys, offset = ("wrj", 90) if j == 0 else ("war", 45)
            yaw = round(sign * index * 360 / 65536 - offset, 4)
            route.append(keys + (str(yaw) if yaw != previous else ""))
            previous = yaw
    return f"# best {len(route)} {','.join(route)}\n" + "\n".join(blocks) + "\n"


def three_runs(row):
    """Upper bound in integer units. Allow any throttle on every tick."""

    # For a shared heading each tick either earns its full price or
    # switches off. For a given subset point along the sum of its prices.
    def best(part):
        sums = [(0, 0)]
        for x, z in part:
            sums += [(a + x, b + z) for a, b in sums]
        return 1 + isqrt(max(x * x + z * z for x, z in sums))

    # Splitting a run never hurts, so use exactly three nonempty parts.
    prefix = [best(row[:j]) for j in range(9)]
    suffix = [best(row[j:]) for j in range(9)]
    return max(
        prefix[i] + best(row[i:j]) + suffix[j]
        for i in range(1, 8)
        for j in range(i + 1, 9)
    )


def separation():
    """Price rod-to-rod moves by (1, ±3.6), tapering at both ends."""
    scale = 10**8
    # Weights in fortieths. Rod i to i+1 starts just before landing i.
    weights = [0] * (RISES + 1)
    for i in range(5, RISES - 1):
        weights[i] = min(i - 4, RISES - 1 - i, 8)
    # Horizontal displacement earns the weight on its leg. Carry the
    # remaining price of speed backwards exactly, rounding down only
    # the two components handed to three_runs (error < 2 per tick).
    x = z = 0
    den = 1
    cap = 0
    for i in range(RISES, 0, -1):
        row = []
        for j in reversed(range(9)):
            k, radius = TICKS[j]
            leg = i if j == 8 else i - 1
            w = weights[leg]
            den *= 1000
            x = k * x + den * 5 * w
            z = k * z + den * (18 if leg % 2 == 0 else -18) * w
            if i <= 5 or (i == 6 and j == 0):
                # A reset before this move adds a vector of length at
                # most .003 to the incoming speed. Later ones are ruled
                # out between rods or come after the last scored move.
                cap += 1 + (abs(x) + abs(z)) * 3 * scale // (1000 * den)
            factor = radius * scale
            row.append((x * factor // (den * UNIT), z * factor // (den * UNIT)))
        cap += three_runs(row) + 2 * len(row)
    # Each alternating z move needs 1.15. In x the differences telescope
    # to 2 per move less at most .425 at each end of the weighted climb.
    need = sum(weights) * (5 * 200 + 18 * 115) - 40 * 85
    return need * scale // 100, cap, 40 * scale


class Slalom(unittest.TestCase):
    def test_no_resets_between_rods(self):
        # Speed just before landing is at most .31 by induction.
        speed = Q(31, 100)
        v = speed
        for k, radius in [AIR] + TICKS[:8]:
            v = (v + Q(radius, UNIT)) * Q(k, 1000)
        self.assertLess(v, speed)

        # First reset after launch, following j air moves. Bound the
        # preceding moves backwards from the cutoff. The previous
        # landing move is outside that stretch and bounded separately.
        air = Q(AIR[1], UNIT)
        drag = Q(AIR[0], 1000)
        launch = Q(JUMP[0], 1000)
        cutoff = Q(3, 1000)
        side = Q(115, 100)
        for j in range(8):
            v = cutoff
            distance = speed + air
            for _ in range(j):
                distance += v / drag
                v = v / drag + air
            distance += v / launch
            v = 0
            for _ in range(7 - j):
                distance += v + air
                v = (v + air) * drag
            self.assertLess(distance**2, 2 * side**2)

        # Reset after the landing move itself. Its length belongs to
        # the following chord. The preceding eight moves had no reset.
        v = cutoff / drag + air
        before = speed + air
        for _ in range(7):
            before += v / drag
            v = v / drag + air
        before += v / launch
        jump = Q(JUMP[1], UNIT)
        after = cutoff / drag + jump
        v = jump * launch
        for _ in range(7):
            after += v + air
            v = (v + air) * drag
        # Each chord would advance less than half the required 3.15.
        self.assertLess(max(before, after) ** 2, side**2 + Q(315, 200) ** 2)

    def test_three_runs_miss(self):
        need, cap, unit = separation()
        self.assertEqual(need * 100, 149117 * unit)
        self.assertLess(cap * 1000, 1489569 * unit)

    def test_four_runs_fit(self):
        # Use integer vectors inside the discs. Only their lengths and
        # the exact forward recurrence matter, irrespective of libm.
        scale = 10**8
        den = scale * UNIT
        x = z = vx = vz = 0
        for i in range(1, RISES + 1):
            sign = 1 if i % 2 else -1
            angles = headings(i)
            self.assertEqual(sum(a != b for a, b in pairwise(angles)), 3)
            for j, (index, (k, radius)) in enumerate(zip(angles, TICKS, strict=True)):
                angle = sign * index * tau / 65536
                a, b = int(scale * cos(angle)), int(scale * sin(angle))
                self.assertLessEqual(a * a + b * b, scale * scale)
                push = 32740 if j == 0 else 2600
                self.assertLessEqual(push, radius)
                vx += a * push * (den // (scale * UNIT))
                vz += b * push * (den // (scale * UNIT))
                x += vx
                z += vz
                if j == 7 or (i == RISES and j == 8):
                    width = 425 if 4 < i < RISES else 800
                    self.assertLess(1000 * abs(x - 2 * i * den), width * den)
                    self.assertLess(1000 * abs(z - sign * den), width * den)
                vx, vz = k * vx, k * vz
                x, z, den = 1000 * x, 1000 * z, 1000 * den
                self.assertGreater(1000**2 * (vx * vx + vz * vz), (3 * den) ** 2)


if __name__ == "__main__":
    print(course(RISES), end="")
