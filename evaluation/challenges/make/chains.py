#!/usr/bin/env python3
"""Cut long chains of jumps out of Minecraft saves, keeping every block.

usage: chains.py [--long] OUT SAVE...

Scenery offers many ways on. A parkour course offers few. So draw a generous
graph of the jumps between platforms, and look for two places with many
platforms between them that every way must cross. Neos, ladders, slabs and
panes all count as jumps here, and some of the jumps are too hard for anyone.
The planner then goes along the chain from one platform to the next, each time
from where it just landed. A chain ends where that fails, so every section
comes with a full route. The planner alone, not told of the platforms, often
finds none.

Look at the result. Neighbouring saves can hold the same build, and a route may
still find a way past the jumps. Needs numpy, scipy, networkx and a built
planner. `./stride challenge OUT --limit 40000000 --save` finds faster routes.
"""
import collections
import math
import random
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import networkx as nx
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

import maps
from routes import boxes

ROOT = Path(__file__).resolve().parents[3]
PLAN = ROOT / "scratch/bazel-bin/evaluation/plan/plan"
GROUND = 60  # Platforms with more places to stand are ground, not part of a chain.
LONGEST = 24  # Jumps.
FORCED = 0.7  # The part of them that cannot be avoided.
SHORTEST = 6
PATIENCE = 90  # Seconds to find a way along one chain.
SEARCH = 40  # Seconds to look for chains in one save. Slower machines see fewer.
PER_MAP = 4


def ask(sections):
    """Minecraft's shapes for lists of (x, y, z, block). None where a block has no fixed shape."""
    lines = []
    for blocks in sections:
        lines.append("section")
        lines += ["%d %d %d %s" % b for b in blocks]
    answer = subprocess.run([ROOT / "stride", "shape", "--map"], input="\n".join(lines) + "\n", capture_output=True,
                            text=True, check=True)
    parts = answer.stdout.split("section\n")[1:]
    assert len(parts) == len(sections)
    for part in parts:
        shapes, places, bad = {}, {}, False
        for line in part.splitlines():
            words = line.split()
            if words[0] == "shape":
                shapes[words[1]] = line
            elif words[0] == "bad":
                bad = True
            else:
                places[tuple(map(int, words[:3]))] = words[3]
        yield None if bad else (shapes, places)


class Map:
    """Where a player can stand, and which platforms those places make up."""

    def __init__(self, save, near=None):
        self.save = save
        _, self.blocks, (self.west, self.north) = maps.world(save, near)
        words = {number: word for word, number in maps.STATES.items()}
        self.word = lambda number: words.get(int(number)) or str(int(number))
        numbers = [n for n in np.unique(self.blocks) if n]
        size = int(max(numbers)) + 1
        top, top_box = np.zeros(size), np.zeros((size, 4))
        cube, full, shut, climb, wet = (np.zeros(size, bool) for _ in range(5))
        for n, answer in zip(numbers, ask([[(0, 0, 0, self.word(n))] for n in numbers])):
            if answer is None or not answer[1]:
                continue
            (shapes, places) = answer
            if places[0, 0, 0] == "stone":
                top[n], top_box[n], cube[n], full[n], shut[n] = 1, (0, 1, 0, 1), True, True, True
                continue
            traits = shapes[places[0, 0, 0]].split()[2:]
            climb[n] = "climb" in traits
            wet[n] = any(t.startswith(("water=", "lava")) for t in traits)
            solid = [[float(v) / 16 for v in t.split(",")] for t in traits if t.count(",") == 5]
            if solid:
                top[n] = max(b[4] for b in solid)
                high = [b for b in solid if b[4] == top[n]]
                top_box[n] = (min(b[0] for b in high), max(b[3] for b in high),
                              min(b[2] for b in high), max(b[5] for b in high))
                full[n] = any(b[0] <= 0 and b[2] <= 0 and b[3] >= 1 and b[5] >= 1 for b in solid)
                shut[n] = top[n] > 0.2 and not climb[n]
        grid = self.blocks
        self.shut = shut[grid]
        climbs, covers = climb[grid], full[grid]
        stands = climbs.copy()
        stands[:-2] |= (top[grid[:-2]] > 0) & ~covers[1:-1] & ~covers[2:] & ~wet[grid[1:-1]]
        self.cells = np.argwhere(stands)
        y, z, x = self.cells.T
        kinds = grid[y, z, x]
        self.climbs = climb[kinds]
        self.height = y + np.where(self.climbs, 0, top[kinds])
        self.box = np.where(self.climbs[:, None], (0, 1, 0, 1), top_box[kinds])
        above = [self.shut[np.minimum(y + i, 255), z, x] for i in (1, 2)]
        self.cube = cube[kinds] & ~above[0] & ~above[1]
        self.platform = self.join(climbs)
        self.size = np.bincount(self.platform)
        order = np.argsort(self.platform, kind="stable")
        self.members = np.split(order, np.cumsum(self.size)[:-1])

    def join(self, climbs):
        """Number the platforms. Walking or climbing leads from any place on one to all others."""
        y, z, x = self.cells.T
        number = np.full(self.blocks.shape, -1, np.int32)
        number[y, z, x] = np.arange(len(y))
        pairs = []
        for up, south, east in [(u, *side) for u in (-1, 0, 1) for side in ((0, 1), (1, 0))] + [(1, 0, 0)]:
            there = np.array([y + up, z + south, x + east])
            i = np.nonzero((there >= 0).all(0) & (there.T < self.blocks.shape).all(1))[0]
            j = number[tuple(there[:, i])]
            near = climbs[y[i], z[i], x[i]] if (south, east) == (0, 0) else \
                np.abs(self.height[i] - self.height[np.maximum(j, 0)]) <= 0.6
            pairs.append(np.stack([i, j])[:, (j >= 0) & near])
        i, j = np.concatenate(pairs, 1)
        return connected_components(coo_matrix((np.ones(len(i)), (i, j)), (len(y), len(y))), False)[1]

    def jumps(self):
        """Each pair of small platforms that a jump might join: how far it is, its rise and the way around walls."""
        small = np.nonzero(self.size[self.platform] <= GROUND)[0]
        scale = [0.45, 1, 1]
        tree = cKDTree(self.cells[small] * scale)
        near = tree.sparse_distance_matrix(tree, 6.6, output_type="coo_matrix")
        i, j = small[near.row], small[near.col]
        rise = self.height[j] - self.height[i]
        use = (self.platform[i] != self.platform[j]) & (rise <= 1.26) & (rise >= -12)
        i, j, rise = i[use], j[use], rise[use]

        def apart(cell, side):
            low, high = (self.cells[:, cell] + self.box[:, side + k] for k in (0, 1))
            return np.maximum(0, np.maximum(low[j] - high[i], low[i] - high[j]))

        gap = np.hypot(apart(2, 0), apart(1, 2))
        effort = gap / np.where(rise > 0.5, 3.45, np.where(rise > 0, 3.95, 4.45 - 0.38 * np.minimum(rise, 0)))
        use = np.nonzero(effort <= 1)[0]
        use = use[np.argsort(effort[use], kind="stable")]
        i, j, rise, gap, effort = i[use], j[use], rise[use], gap[use], effort[use]
        around = self.around(i, j)
        graph = nx.DiGraph()
        for a, b, *facts in zip(self.platform[i].tolist(), self.platform[j].tolist(), effort.tolist(), rise.tolist(),
                                around.tolist(), j.tolist()):
            cost = facts[0] + 0.35 * facts[2]
            if facts[2] < 9 and (not graph.has_edge(a, b) or graph[a][b]["cost"] > cost):
                graph.add_edge(a, b, cost=cost, effort=facts[0], rise=facts[1], around=facts[2], landing=facts[3])
        return graph

    def around(self, i, j):
        """How far to the side a path must bend to pass what stands between two places. 9 if none does."""
        start, way = self.cells[i][:, 1:], (self.cells[j] - self.cells[i])[:, 1:].astype(float)
        side = np.stack([-way[:, 1], way[:, 0]], 1) / np.maximum(np.hypot(*way.T), 0.1)[:, None]
        feet = np.ceil(np.maximum(self.height[i], self.height[j]) - 0.01).astype(int)
        best = np.full(len(i), 9)
        for bend in (2, -2, 1, -1, 0):
            free = np.ones(len(i), bool)
            for t in np.linspace(0.15, 0.85, 8):
                z, x = np.rint(start + t * way + side * bend * 4 * t * (1 - t)).astype(int).T
                z, x = np.clip(z, 0, self.shut.shape[1] - 1), np.clip(x, 0, self.shut.shape[2] - 1)
                for body in (0, 1):
                    free &= ~self.shut[np.minimum(feet + body, 255), z, x]
            best = np.where(free, abs(bend), best)
        return best

    def stand(self, platform):
        """The highest place on it that is not a ladder."""
        spots = [i for i in self.members[platform] if not self.climbs[i]]
        return max(spots, key=lambda i: self.height[i], default=None)

    def cube_on(self, platform):
        return next((i for i in self.members[platform] if self.cube[i]), None)


def chains(world, graph, rng):
    """Paths of platforms, best first. Most of each cannot be avoided."""
    found, middle = [], lambda p: world.cells[world.members[p]].mean(0)
    starts = [p for p in graph if world.cube_on(p) is not None]
    rng.shuffle(starts)
    until = time.time() + SEARCH
    for start in starts:
        if time.time() > until:
            break
        depth = nx.single_source_shortest_path_length(graph, start, cutoff=LONGEST)
        if len(depth) <= SHORTEST:
            continue
        near = graph.subgraph(depth)
        before, best = nx.immediate_dominators(near, start), None
        for end, length in depth.items():
            goal = world.stand(end)
            if length < SHORTEST or goal is None or world.height[goal] < world.height[world.cube_on(start)] - 3:
                continue
            forced, spot = 0, end
            while spot != start:
                forced, spot = forced + 1, before[spot]
            if forced < max(SHORTEST, FORCED * length):
                continue
            path = nx.shortest_path(near, start, end)
            hops = [near[a][b] for a, b in zip(path, path[1:])]
            steps = [tuple(np.rint(np.abs(middle(b) - middle(a))).astype(int)) for a, b in zip(path, path[1:])]
            # Fences, roofs and other patterns repeat the same step. Long falls skip the course.
            if len(set(steps)) < 0.55 * length or sum(h["rise"] < -3 for h in hops) > 1:
                continue
            hard = np.mean([h["effort"] ** 4 + 0.35 * h["around"] + 0.25 * (world.size[p] == 1)
                            for h, p in zip(hops, path[1:])])
            score = (0.35 + hard) * min(forced, 0.75 * LONGEST) ** 0.8 * (forced / length) ** 2
            if best is None or score > best[0]:
                best = score, path, [tuple(sorted(s[1:])) + s[:1] for s in steps]
        if best:
            found.append(best)
    found.sort(key=lambda f: -f[0])
    kept = []
    for _, path, steps in found:
        # Skip overlaps, and copies of the same build elsewhere.
        if all(len(set(path) & set(p)) <= 0.3 * min(len(path), len(p)) and steps != s for p, s in kept):
            kept.append((path, steps))
    return [path for path, _ in kept]


class Section:
    """The blocks around a chain, by the names of their shapes, measured from its first block."""

    def __init__(self, world, graph, path):
        cells = world.cells[np.concatenate([world.members[p] for p in path])]
        self.low = np.maximum(cells.min(0) - [8, 6, 6], 0)
        self.high = np.minimum(cells.max(0) + [5, 6, 6], np.array(world.blocks.shape) - 1)
        self.world, self.origin = world, world.cells[world.cube_on(path[0])]
        # Where to land on each platform. A ladder is no place to end a plan.
        landings = [world.cube_on(path[0])] + [graph[a][b]["landing"] for a, b in zip(path, path[1:])]
        landings = [world.stand(p) if world.climbs[spot] else spot for p, spot in zip(path, landings)]
        self.path = [p for p, spot in zip(path, landings) if spot is not None]
        self.spots = [spot for spot in landings if spot is not None]

    def raw(self):
        box = self.world.blocks[tuple(slice(a, b + 1) for a, b in zip(self.low, self.high))]
        for cell in np.argwhere(box):
            yield (*self.place(cell + self.low), self.world.word(box[tuple(cell)]))

    def place(self, cell, origin=None):
        y, z, x = cell - (self.origin if origin is None else origin)
        return int(x), int(y), int(z)

    def text(self, start, end, title=()):
        """A course from one place to another. Both are numbers of cells in the world."""
        origin = self.world.cells[start]
        shift = np.array(self.place(self.origin, origin))
        goal = self.place(self.world.cells[end], origin)
        kinds = collections.defaultdict(set)
        for place, name in self.places.items():
            kinds[name].add(tuple(int(v) for v in np.array(place) + shift))
        solid = kinds.pop("stone", set())
        near = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
        shell = {p for p in solid if not all((p[0] + a, p[1] + b, p[2] + c) in solid for a, b, c in near)}
        kind = next((name for name, places in kinds.items() if goal in places), None)
        if (0, 0, 0) not in solid or kind is None and goal not in solid:
            return None
        lines = [*title, *self.shapes.values(), "start 0 0 0",
                 "goal " + (f"{kind} " if kind else "") + "%d %d %d" % goal, *boxes(shell - {(0, 0, 0), goal})]
        for name, places in kinds.items():
            if places - {goal}:
                lines += [re.sub("^(stone|fill)", lambda _: name, b) for b in boxes(places - {goal})]
        return "\n".join(lines) + "\n"


def run(course, state, *options):
    start = ["--from", state] if state else []
    return subprocess.run([PLAN, course, *start, *options], capture_output=True, text=True, check=True).stdout


def follow(course, state, route):
    """Where a route leads, as the planner reads it, and whether that is on the ground."""
    words = run(course, state, "--replay", route).splitlines()[-1].split()
    return ",".join(words[1:10] + words[11:]), words[7] == "1"


def relay(section, spots, folder):
    """Plan from one platform to a later one again and again. Give the furthest it got, and the way there.

    Each plan starts just as the last one landed. Where none works, stop on
    the platform first. Sneaking keeps the player from sliding off."""
    until = time.time() + PATIENCE
    courses = []
    for number, spot in enumerate(spots):
        text = section.text(spots[0], spot)
        if text is None:
            break
        courses.append(folder / str(number))
        courses[-1].write_text(text)
    best, failed = (0, []), set()

    def onward(here, state, routes):
        nonlocal best
        best = max(best, (here, routes), key=lambda b: b[0])
        if here == len(courses) - 1:
            return True
        for stop in (False, True):
            if stop:
                if state is None:
                    return False
                rest = ",".join(["c"] * 12)
                state, grounded = follow(courses[here], state, rest)
                if not grounded:
                    return False
                routes = routes + [rest]
            # Looking further ahead makes faster routes, and keeps out of dead ends.
            for ahead, limit in ((3, "1500000"), (2, "1500000"), (1, "1500000"), (1, "12000000")):
                there = here + ahead
                if there >= len(courses) or (there, state, limit) in failed or time.time() > until:
                    continue
                found = re.findall(r"^route .* (\S+)$", run(courses[there], state, "--limit", limit), re.M)
                if found:
                    landed, _ = follow(courses[there], state, found[-1])
                    if onward(there, landed, routes + [alone(found[-1])]):
                        return True
                failed.add((there, state, limit))
        return False

    onward(0, None, [])
    return best


def alone(route):
    """A route that does not lean on where the player looked before."""
    keys, yaw, pitch = re.match(r"([a-z]+)([^/,]*)(/[^,]*)?", route).groups()
    rest = route.partition(",")[1:]
    return keys + (yaw or "0") + (pitch or "/0") + "".join(rest)


def cut(section, folder):
    """The longest part that has a full route, starting on a full cube."""
    world, spots, best = section.world, section.spots, (0, None)
    begin = 0
    while len(spots) - begin > max(SHORTEST, best[0]):
        start = world.cube_on(section.path[begin])
        if start is None:
            begin += 1
            continue
        length, routes = relay(section, [start, *spots[begin + 1:]], folder)
        if length > best[0]:
            best = length, (start, spots[begin + length], ",".join(routes))
        begin += length + 1
    return best


def main(out, saves, kind=""):
    for save in saves:
        world, rng = Map(save), random.Random(1)
        # Not every chain survives, so try more than wanted.
        graph = world.jumps()
        sections = [Section(world, graph, path) for path in chains(world, graph, rng)[:3 * PER_MAP]]
        for section, answer in zip(sections, ask([list(s.raw()) for s in sections])):
            section.shapes, section.places = answer or ({}, {})
        with ThreadPoolExecutor(4) as pool, tempfile.TemporaryDirectory() as folder:
            folders = [Path(folder) / str(i) for i in range(len(sections))]
            for f in folders:
                f.mkdir()
            cuts = list(pool.map(cut, sections, folders))
        kept = [(length, section, *found) for section, (length, found) in zip(sections, cuts) if length >= SHORTEST]
        folder = out / re.sub(r"[^a-z0-9]+", "-", save.name.lower()).strip("-")
        number = 0
        for length, section, start, end, route in sorted(kept, key=lambda k: -k[0])[:PER_MAP]:
            y, z, x = world.cells[start]
            number += 1
            folder.mkdir(parents=True, exist_ok=True)
            course = folder / f"{number}.course"
            title = [f"# {save.name} {kind}chain {number}",
                     f'# {length} jumps in a real map. The start block is '
                     f'{x + world.west} {y} {z + world.north} in "{save.name}".']
            course.write_text(section.text(start, end, title))
            # It may touch the goal before the end.
            ticks = next(int(line.split()[0]) for line in run(course, None, "--replay", route).splitlines()
                         if line.split()[10] == "1")
            title.append(f"# best {ticks} " + ",".join(route.split(",")[:ticks]))
            course.write_text(section.text(start, end, title))
        print(f"{save.name}: {len(sections)} chains, {number} sections, {[k[0] for k in kept]} jumps", flush=True)


if __name__ == "__main__":
    arguments, kind = sys.argv[1:], ""
    if arguments[:1] == ["--long"]:
        arguments, kind = arguments[1:], "long "
        # A whole course has places to rest.
        GROUND, LONGEST, FORCED, SHORTEST, PATIENCE, PER_MAP = 500, 80, 0.5, 18, 400, 2
    if len(arguments) < 2:
        sys.exit(__doc__)
    main(Path(arguments[0]), [Path(s) for s in arguments[1:]], kind)
