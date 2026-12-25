"""Check a platform potential using the last two rises on clear stone climbs.

Prices are extra ticks above nine per level, saturated at two. The proof
connecting the finite tests to World::tick is in engine/BOUNDS.md.
"""

import argparse
from functools import cache
from itertools import product
from math import ceil, floor
from pathlib import Path

from chords import SCALE
from chords import check as score
from contacts import AIR, JUMP, PAD, RUN, START, UNIT, distance, read

SPEED = 305100


def layers(blocks, goal):
    """Also guard the head of a player who steps back up across a gap."""
    n = goal[1]
    if not 1 <= n <= 319 or START not in blocks:
        raise ValueError("expected an ascent from the origin")
    rows = [set() for _ in range(n + 1)]
    for x, y, z in blocks:
        if not 0 <= y <= n:
            raise ValueError("outside the climb")
        rows[y].add((x, y, z))
    if rows[0] != {START} or rows[n] != {goal}:
        raise ValueError("expected just the start and goal on their levels")
    for x, y, z in blocks:
        for above in rows[y + 3 : y + 5]:
            if any(max(abs(x - a), abs(z - b)) < 4 for a, _, b in above):
                raise ValueError("possible overhead block")
    return rows


def arc(start, run):
    return (() if start else (AIR,)) + (RUN,) * run + (JUMP,) + (AIR,) * 7


def advance(speed, steps):
    length = 0
    for k, push in steps:
        u = speed + push
        length += u + 1
        speed = (u * k + UNIT - 1) // UNIT
    return length, speed


@cache
def physics():
    """Check speed, head clearance and all possible vertical floor snaps."""
    for kind in (RUN, AIR, JUMP):
        if advance(395000, [kind])[1] > 395000:
            return False
    for landing in (AIR, RUN):
        length, _ = advance(395000, [landing, JUMP, AIR, AIR, AIR])
        if length + 2 * PAD >= 4 * UNIT:
            return False
    for start, run in product((True, False), (0, 1)):
        if advance(0 if start else SPEED, arc(start, run))[1] > SPEED:
            return False

    # Free jump, fall from rest and all low head hits. An upward retry
    # of height zero falls from rest. A swimming pose can hit at +0.4.
    for h in range(1, 321):
        for stop in (None, 0, 0.6000000238418579, 1.5, 1.7999999523162842):
            y = float(h)
            v = -0.0784000015258789 if stop == 0 else 0.41999998688697815
            tick = 0
            crossing = None
            while y >= 1:
                tick += 1
                if abs(v) < 0.003:
                    return False
                d = v
                if stop and v > 0:
                    gap = h + (1 if stop < 1 else 2) - (y + stop)
                    if gap < v:
                        d = gap
                        v = 0.0
                if d * d <= 1e-7:
                    return False
                if d < 0:
                    if y >= h + 1 and d < (h + 1) - y:
                        crossing = tick
                    # Even a fall of several blocks can be stopped at any
                    # crossed face. Check the tiny-move exception in put.
                    if 0 < y - floor(y) <= 0.000317 or 0 < ceil(y) - y <= 1e-7:
                        return False
                y += d
                v = (v - 0.08) * 0.9800000190734863
            if crossing != (9 if stop is None else None):
                return False
    return True


@cache
def reach(start, run, speed):
    length, _ = advance(0 if start else speed, arc(start, run))
    return length**2


def fits(a, b, run, speed):
    start = a == START
    return distance(a, b, PAD if start else 2 * PAD) <= reach(start, run, speed)


@cache
def ceiling(start, i, j, speed):
    """Bound x0 - 3 x1 + 2 x2 + z0 - z2 and all its symmetries."""
    first = arc(start, i)
    steps = first + arc(False, j)
    if not start:
        steps = ((AIR[0], AIR[1] + speed),) + steps[1:]
    ticks = [(0, 0, 0), (len(first), 0, 0), (len(steps), 0, 0)]
    need, cap = score(steps, ticks, [(1, 1), (-3, 0), (2, -1)])
    # Undo the footprint allowance charged at spawn.
    return (cap - need) // SCALE - (2 * PAD if start else 0)


def turns(a, b, c, i, j, speed):
    def value(x, z):
        return abs(a[x] - 3 * b[x] + 2 * c[x]) + abs(a[z] - c[z])

    return max(value(0, 2), value(2, 0)) * UNIT <= ceiling(a == START, i, j, speed)


def minimum(rows, label, h, c, directional=True, speed=SPEED):
    """The cheapest admissible local predecessor, with at most one run."""
    best = 2
    for b in rows[h - 1]:
        for j in range(2 - label[b]):
            if label[b] + j >= best or not fits(b, c, j, speed):
                continue
            if h == 1 or not directional:
                best = label[b] + j
                continue
            for a in rows[h - 2]:
                for i in range(2 - j):
                    price = max(label[b], label[a] + i) + j
                    if price >= best or not fits(a, b, i, speed):
                        continue
                    if turns(a, b, c, i, j, speed):
                        best = price
    return best


def solve(rows, directional=True, speed=SPEED):
    label = {START: 0}
    for h in range(1, len(rows)):
        for c in rows[h]:
            label[c] = minimum(rows, label, h, c, directional, speed)
    return label


def check(blocks, goal, label):
    rows = layers(blocks, goal)
    if not physics():
        raise ArithmeticError("movement invariant failed")
    if (
        label.keys() != blocks
        or label[START] != 0
        or any(type(v) is not int or not 0 <= v <= 2 for v in label.values())
    ):
        raise ValueError("invalid prices")
    for h in range(1, len(rows)):
        for c in rows[h]:
            if label[c] > minimum(rows, label, h, c):
                raise ValueError(("unpaid rise", c))
    return 9 * goal[1] + label[goal]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", type=Path)
    mode.add_argument("--check", type=Path)
    args = parser.parse_args()
    blocks, goal = read(args.course)
    if args.check:
        digits = map(int, args.check.read_text().strip())
        label = dict(zip(sorted(blocks), digits, strict=True))
    else:
        label = solve(layers(blocks, goal))
    print("lower", check(blocks, goal, label), "prices", len(label))
    if args.write:
        args.write.write_text("".join(str(label[b]) for b in sorted(blocks)) + "\n")
