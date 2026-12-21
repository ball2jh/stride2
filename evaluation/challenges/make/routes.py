#!/usr/bin/env python3
"""Generate fresh routing courses with a recorded route for each.

usage: routes.py SEED OUT [COUNT]

Run from the repository root after `./stride check`. Use a new seed whenever
the held-out set has influenced a design. Half the families plant a random
jump sequence and put a block under each landing. The rest lay out blocks
first and keep only courses the planner can solve with a large budget.
"""
import itertools
import math
import random
import re
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PLAN = Path("scratch/bazel-bin/evaluation/plan/plan").resolve()
CODES = "0123456789abcdefghijklmnopqrstuv"  # bits: yaw 0-7, left 8, jump 16
TEXT = {
    "flow": "Stepping stones along a gentle curve.",
    "edge": "Stepping stones that force landings on block edges.",
    "hairpin": "Stepping stones that double back on themselves.",
    "chicane": "Stepping stones that swing left and right.",
    "fork": "A tempting line of stones toward the goal is a dead end.",
    "steps": "Jumps between ledges at changing heights.",
    "maze": "A walled maze. Walls are too high to jump.",
    "scatter": "Random stones with no planned route.",
    "one-way": "Dropping down looks direct but leaves no way back up.",
    "shortcut": "A hard direct jump competes with a long easy walk.",
    "tower": "Climb a spiral of single blocks around a pillar.",
    "islands": "Small islands at changing heights, with decoys.",
    "pillars": "An open floor crowded with posts and walls.",
}


def floor(x0, x1, z0, z1, y=0):
    xs, zs = sorted((x0, x1)), sorted((z0, z1))
    return {(x, y, z) for x in range(xs[0], xs[1] + 1) for z in range(zs[0], zs[1] + 1)}


def boxes(cells):
    """Cover cells with few boxes, longest runs first."""
    left, out = set(cells), []
    for x, y, z in sorted(cells, key=lambda p: (p[1], p[2], p[0])):
        if (x, y, z) not in left:
            continue
        a = b = 0
        while (x + a + 1, y, z) in left:
            a += 1
        while all((x + i, y, z + b + 1) in left for i in range(a + 1)):
            b += 1
        left -= {(x + i, y, z + k) for i in range(a + 1) for k in range(b + 1)}
        out.append(f"stone {x} {y} {z}" if a == b == 0 else f"fill {x} {y} {z}  {x + a} {y} {z + b}")
    return out


def course(blocks, goal):
    return "\n".join(["start 0 0 0", "goal %d %d %d" % goal, *boxes(set(blocks) - {(0, 0, 0), goal})]) + "\n"


class Lab:
    """Replay inputs and search on temporary courses."""

    def __init__(self, folder):
        self.file = Path(folder) / f".trial-{id(self)}.course"

    def run(self, blocks, goal, *options):
        self.file.write_text(course(blocks, goal))
        return subprocess.run([PLAN, self.file, *options], capture_output=True, text=True).stdout.splitlines()

    def replay(self, blocks, word, goal=(500, -60, 500)):
        """Feet positions, ground flag and goal flag after each tick."""
        number = lambda bits: struct.unpack("d", struct.pack("q", int(bits)))[0]
        rows = [line.split() for line in self.run(blocks, goal, "--grid", "--replay", word)]
        return [(*map(number, row[1:4]), row[7] == "1", row[10] == "1") for row in rows]

    def solve(self, blocks, goal):
        routes = []
        for options in (["--limit", "300000"], ["--limit", "3000000"]):
            routes += [r for r in self.run(blocks, goal, "--horizon", "600", *options) if r.startswith("route ")]
        return min((r.split()[-1] for r in routes), key=lambda w: w.count(","), default=None)


def under(state):
    span = lambda v: range(math.floor(v - 0.29999), math.floor(v + 0.29999) + 1)
    return set(itertools.product(span(state[0]), span(state[2])))


def planted(rng, kind, lab):
    """Choose jumps first, then support each landing."""
    count, side, turn = rng.randint(7, 13), rng.choice((-1, 1)), rng.randrange(8)
    word = ""
    for i in range(count):
        t = i / (count - 1)
        bend = {
            "flow": round(math.sin(7 * t) * 0.88),
            "hairpin": round(4 * min(1, max(0, (t - 0.28) / 0.44))),
            "chicane": [1, 2, 1, -1, -2, -1][i % 6],
            "fork": 2 if t < 0.38 else 0 if t < 0.77 else -1,
            "edge": rng.choice([-1, 0, 0, 1]),
        }[kind]
        launch = (turn + side * bend) % 8
        cut, late = rng.randint(3, 9), (launch + rng.choice((-1, 1))) % 8
        for tick in range(12):
            code = launch if tick < cut else late
            if tick and rng.random() < 0.32:
                code = 8 + (code + 1) % 8
            word += CODES[code + (0 if tick else 16)]
    states = lab.replay(floor(-60, 60, -60, 60), word)
    if len(states) != len(word) or sum(s[3] for s in states) != count:
        return None
    blocks, last = {(0, 0, 0)}, None
    for i in range(11, len(states), 12):
        options = under(states[i - 1]) & under(states[i])
        if kind == "edge" and i != len(states) - 1:
            options = under(states[i - 1]) - under(states[i]) or options
        if not options:
            return None
        x, z = rng.choice(sorted(options))
        last = (x, 0, z)
        if last in blocks:
            return None
        blocks.add(last)
    far = math.hypot(last[0], last[2])
    if far < 6:
        return None
    if kind == "fork":
        blocks |= {(round(3 * j * last[0] / far), 0, round(3 * j * last[2] / far)) for j in range(1, max(2, int(far / 3 - 2)))}
    return blocks, last


def steps(rng, lab):
    blocks, spot = {(0, 0, 0)}, (0, 0, 0)
    for _ in range(rng.randint(3, 6)):
        rise, reach = rng.choice((-2, -1, 0, 1)), rng.uniform(2.5, 4.3)
        angle = rng.uniform(-1.2, 1.2)
        spot = (round(spot[0] + reach * math.sin(angle)), spot[1] + rise, round(spot[2] + reach * math.cos(angle)))
        blocks.add(spot)
    return blocks, spot


def maze(rng, lab):
    size, wide = rng.choice((4, 5, 6)), 3
    seen, doors, stack = {(0, 0)}, set(), [(0, 0)]
    while stack:
        x, z = stack[-1]
        near = [(x + a, z + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        near = [c for c in near if min(c) >= 0 and max(c) < size and c not in seen]
        if not near:
            stack.pop()
            continue
        door = rng.choice(near)
        seen.add(door)
        doors.add(frozenset(((x, z), door)))
        stack.append(door)
    end = wide * size - 1
    blocks = floor(-2, end, -2, end)
    for x, z in itertools.product(range(-2, end + 1), repeat=2):
        cell, on_x, on_z = ((x + 2) // wide, (z + 2) // wide), (x + 2) % wide == 0, (z + 2) % wide == 0
        west, north = (cell[0] - 1, cell[1]), (cell[0], cell[1] - 1)
        shut = lambda other: frozenset((other, cell)) not in doors
        if (on_x and on_z) or (on_x and shut(west)) or (on_z and shut(north)):
            blocks |= {(x, y, z) for y in (1, 2, 3)}
    return blocks, (wide * (size - 1), 0, wide * (size - 1))


def scatter(rng, lab):
    length, density = rng.randint(14, 26), rng.choice((0.06, 0.08, 0.11))
    cells = itertools.product(range(-7, 8), range(-3, length))
    blocks = {(x, rng.choice((0, 0, 0, 0, 1, -1)), z) for x, z in cells if rng.random() < density and abs(x) + abs(z) > 1}
    return blocks, (rng.randint(-5, 5), 0, length)


def one_way(rng, lab):
    length, side = rng.randint(12, 18), rng.choice((-1, 1))
    blocks = floor(-1, 1, 0, 4) | floor(-1, 1, 8, length, -3) | floor(side, 6 * side, 4, 4)
    blocks |= {(6 * side, 0, z) for z in range(4, length + 1, rng.choice((2, 3)))}
    return blocks | floor(3 * side, 6 * side, length + 2, length + 3) | floor(-1, 1, length + 2, length + 3), (0, 0, length + 3)


def shortcut(rng, lab):
    gap, far, side = rng.choice((3, 4)), rng.randint(6, 11), rng.choice((-1, 1))
    blocks = floor(-1, 1, 0, 7) | floor(-1, 1, 8 + gap, 14 + gap) | floor(0, side * far, 0, 1)
    blocks |= floor(side * far, side * (far - 1), 0, 12 + gap) | floor(0, side * far, 12 + gap, 13 + gap)
    return blocks, (0, 0, 13 + gap)


def tower(rng, lab):
    ring = [(2, 0), (2, 2), (0, 2), (-2, 2), (-2, 0), (-2, -2), (0, -2), (2, -2)]
    height, first, way = rng.randint(6, 12), rng.randrange(8), rng.choice((1, -1))
    x, z = -ring[first][0], -ring[first][1]
    climb = [ring[(first + way * i) % 8] for i in range(height + 1)]
    steps_up = {(x + a, i, z + b) for i, (a, b) in enumerate(climb)}
    return {(x, y, z) for y in range(height + 1)} | steps_up, (x + climb[-1][0], height, z + climb[-1][1])


def islands(rng, lab):
    blocks, spot = set(), (0, 0, 0)
    for _ in range(rng.randint(5, 8)):
        angle, reach = rng.uniform(-1.1, 1.1), rng.uniform(4.5, 6.5)
        y = max(0, spot[1] + rng.choice((-1, 0, 0, 1)))
        spot = (round(spot[0] + reach * math.sin(angle)), y, round(spot[2] + reach * math.cos(angle)))
        m = rng.choice((0, 1, 1))
        blocks |= floor(spot[0] - m, spot[0] + rng.choice((0, m)), spot[2] - m, spot[2] + rng.choice((0, m)), y) | {spot}
        if rng.random() < 0.4:
            blocks.add((spot[0] + rng.choice((-4, 4)), y, spot[2] + 1))
    return blocks, spot


def pillars(rng, lab):
    length = rng.randint(20, 32)
    blocks = floor(-8, 8, -1, length)
    for _ in range(rng.randint(18, 34)):
        x, z, (dx, dz) = rng.randint(-8, 8), rng.randint(2, length - 2), rng.choice(((1, 0), (0, 1)))
        for i in range(rng.choice((1, 1, 2, 4, 6))):
            if abs(x + dx * i) <= 8 and z + dz * i < length - 1:
                blocks |= {(x + dx * i, y, z + dz * i) for y in (1, 2, 3)}
    return blocks, (rng.randint(-6, 6), 0, length)


FAMILIES = {k: (lambda rng, lab, k=k: planted(rng, k, lab)) for k in ("flow", "edge", "hairpin", "chicane", "fork")}
FAMILIES |= {"steps": steps, "maze": maze, "scatter": scatter, "one-way": one_way}
FAMILIES |= {"shortcut": shortcut, "tower": tower, "islands": islands, "pillars": pillars}


def clear(blocks, goal):
    heads = {(x, y + h, z) for x, y, z in ((0, 0, 0), goal) for h in (1, 2)}
    return goal != (0, 0, 0) and not heads & blocks


def family(job):
    kind, seed, out, count = job
    rng, lab, seen = random.Random(f"{seed}/{kind}"), Lab(out), set()
    known = {re.sub(r"#.*\n", "", f.read_text()) for f in Path("evaluation/challenges").rglob("*.course")}
    while len(seen) < count:
        made = FAMILIES[kind](rng, lab)
        if not made or not clear(made[0] | {(0, 0, 0)}, made[1]):
            continue
        text = course(*made)
        if text in seen or text in known:
            continue
        route = lab.solve(*made)
        if route:
            seen.add(text)
            n = len(seen)
            head = f"# {kind.capitalize()} {n}\n# {TEXT[kind]}\n# best {route.count(',') + 1} {route}\n"
            path = Path(out) / kind / f"{n}.course"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(head + text)
    lab.file.unlink(missing_ok=True)
    return f"{kind} {count}"


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    each = int(sys.argv[3]) if len(sys.argv) == 4 else 6
    with ThreadPoolExecutor() as pool:
        for line in pool.map(family, [(k, sys.argv[1], folder, each) for k in FAMILIES]):
            print(line)
