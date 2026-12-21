#!/usr/bin/env python3
"""Cut jump sequences out of Minecraft saves, and count the blocks we lack.

usage: maps.py OUT SAVE...

Needs numpy and scipy. Reads each save's overworld without changing it. A
section is kept if everything near its platforms is a full cube or has no
collision, so the course matches the map. For the rest, report which block
types stand in the way. As the engine learns a shape, move its name out of
SHAPES. Solve new sections with `./stride challenge OUT --save`.
"""
import collections
import gzip
import math
import random
import re
import struct
import sys
import zlib
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

from routes import boxes

AIR, CUBE = 0, 1
# Numeric ids before Minecraft 1.13.
OLD_CUBES = "1-5 7 14-17 19-25 35 41-43 45-49 52 56-58 61 62 73 74 80 82 84 86 87 89 91 95 97-100 103 110 112 " \
    "121 123-125 129 133 137 152 153 155 158 159 161 162 166 168-170 172 173 179 181 18"
OLD_OPEN = "0 6 27 28 31 32 37-40 50 55 59 63 66 68-70 72 75-77 83 104 105 115 131 132 141-143 147 148 157 175-177"
OLD_SHAPES = {
    "water": "8 9", "lava": "10 11", "slab": "44 126 182", "ladder": "65", "vine": "106", "glass pane": "101 102 160",
    "fence": "85 107 113 183-192", "wall": "139", "carpet": "171", "snow layer": "78", "ice": "79 174", "slime": "165",
    "soul sand": "88", "cobweb": "30", "trapdoor": "96 167", "head": "144", "chest": "54 130 146", "anvil": "145",
    "door": "64 71 193-197", "stairs": "53 67 108 109 114 128 134-136 156 163 164 180", "farmland": "60",
}
# Later versions name blocks. The first match wins.
SHAPES = [
    ("slab", "slab"), ("stairs", "stairs"), ("fence", "fence"), ("glass_pane", "glass pane"), ("iron_bars", "glass pane"),
    ("ladder", "ladder"), ("vine", "vine"), ("trapdoor", "trapdoor"), ("_door", "door"), ("carpet", "carpet"),
    ("water", "water"), ("lava", "lava"), ("slime", "slime"), ("soul_sand", "soul sand"), ("cobweb", "cobweb"),
    ("chest", "chest"), ("anvil", "anvil"), ("_head", "head"), ("skull", "head"), ("farmland", "farmland"),
]
OPEN = re.compile(r"air$|sign$|torch$|button$|pressure_plate$|rail$|sapling|flower$|tulip|short_grass|tall_grass|fern|"
                  r"wire$|banner|lever|dandelion|poppy|orchid|allium|bluet|daisy|bush$|_mushroom$|wheat|carrots|potatoes|"
                  r"roots$|sprouts$|fungus$|lichen|petals|litter|wildflowers")
SOLID = re.compile(r"stone|planks|log$|wood$|dirt|sand$|gravel|ore$|leaves$|wool$|concrete|terracotta|glass$|block$|bricks$|"
                   r"andesite|diorite|granite|deepslate|tuff|clay|podzol|obsidian|netherrack|basalt|quartz|prismarine|"
                   r"pumpkin|melon|bookshelf|barrier|bedrock|calcite|mycelium|hyphae|stem$|sea_lantern|glowstone|"
                   r"redstone_lamp|furnace|tnt|sponge|crafting_table|jukebox|spawner")
NAMES = ["", "", "other"]


def kind(name):
    if name not in NAMES:
        NAMES.append(name)
    return NAMES.index(name)


def ids(text):
    for part in text.split():
        low, _, high = part.partition("-")
        yield from range(int(low), int(high or low) + 1)


def modern(name):
    name = name.removeprefix("minecraft:")
    if name.endswith("ice"):
        return kind("ice")
    if name == "snow":
        return kind("snow layer")
    if name.endswith("_wall"):
        return kind("wall")
    for part, shape in SHAPES:
        if part in name:
            return kind(shape)
    if OPEN.search(name):
        return AIR
    return CUBE if SOLID.search(name) else kind("other")


OLD = np.full(4096, 2, np.uint8)
for shape, text in OLD_SHAPES.items():
    OLD[list(ids(text))] = kind(shape)
OLD[list(ids(OLD_CUBES))] = CUBE
OLD[list(ids(OLD_OPEN))] = AIR


class Tag:
    """Read one named binary tag. Saves are untrusted input."""

    SCALARS = {1: "b", 2: "h", 3: "i", 4: "q", 5: "f", 6: "d"}

    def __init__(self, data):
        self.data, self.at = data, 0

    def take(self, form):
        value = struct.unpack_from(">" + form, self.data, self.at)
        self.at += struct.calcsize(">" + form)
        return value

    def text(self):
        size, = self.take("H")
        self.at += size
        return self.data[self.at - size:self.at].decode("utf8", "replace")

    def value(self, tag, depth=0):
        if depth > 64:
            raise ValueError("nested too deeply")
        if tag in self.SCALARS:
            return self.take(self.SCALARS[tag])[0]
        if tag == 8:
            return self.text()
        if tag == 9:
            inner, size = self.take("bi")
            return [self.value(inner, depth + 1) for _ in range(size)]
        if tag == 10:
            found = {}
            while (inner := self.take("b")[0]) != 0:
                name = self.text()
                found[name] = self.value(inner, depth + 1)
            return found
        size, = self.take("i")
        if tag == 7:
            self.at += size
            return self.data[self.at - size:self.at]
        return self.take(f"{size}{'i' if tag == 11 else 'Q'}")

    def root(self):
        tag, = self.take("b")
        self.text()
        return self.value(tag)


def chunks(save):
    folder = next((save / f for f in ("region", "dimensions/minecraft/overworld/region") if (save / f).is_dir()), save)
    for path in sorted(folder.glob("r.*.mca")):
        data = path.read_bytes()
        for i in range(min(1024, len(data) // 4)):
            start = int.from_bytes(data[4 * i:4 * i + 3], "big") * 4096
            if not start or start + 5 > len(data):
                continue
            size, packing = int.from_bytes(data[start:start + 4], "big"), data[start + 4]
            body = data[start + 5:start + 4 + size]
            try:
                yield Tag(zlib.decompress(body) if packing == 2 else gzip.decompress(body)).root()
            except (zlib.error, OSError, struct.error, ValueError):
                continue


def section(part):
    """Block kinds of one 16 cube, indexed y, z, x. None if empty."""
    if "Blocks" in part:
        blocks = np.frombuffer(part["Blocks"], np.uint8).astype(int)
        if "Add" in part:
            more = np.frombuffer(part["Add"], np.uint8)
            blocks = blocks + (np.stack([more & 15, more >> 4], 1).ravel().astype(int) << 8)
        return OLD[blocks].reshape(16, 16, 16)
    states = part.get("block_states")
    if not states:
        return None
    palette = np.array([modern(p["Name"]) for p in states["palette"]], np.uint8)
    if "data" not in states:
        return np.full((16, 16, 16), palette[0], np.uint8)
    bits = max(4, (len(palette) - 1).bit_length())
    words, mask = np.array(states["data"], np.uint64), np.uint64((1 << bits) - 1)
    index = np.stack([(words >> np.uint64(bits * i)) & mask for i in range(64 // bits)], 1).ravel()[:4096]
    return palette[np.minimum(index.astype(int), len(palette) - 1)].reshape(16, 16, 16)


def world(save):
    found = {}
    for chunk in chunks(save):
        level = chunk.get("Level", chunk)
        if "xPos" not in level:
            continue
        column = np.zeros((256, 16, 16), np.uint8)
        for part in level.get("Sections") or level.get("sections") or []:
            if 0 <= part.get("Y", -1) < 16 and (cube := section(part)) is not None:
                column[16 * part["Y"]:16 * part["Y"] + 16] = cube
        if column.any():
            found[level["xPos"], level["zPos"]] = column
    # Large maps keep only the middle, where the course usually is.
    middle = np.median(np.array(list(found)), 0)
    found = {k: v for k, v in found.items() if np.abs(np.array(k) - middle).max() < 25}
    corner = np.array(list(found)).min(0)
    width, depth = (np.array(list(found)).max(0) - corner + 1) * 16
    grid = np.zeros((256, depth, width), np.uint8)
    for (x, z), column in found.items():
        i, j = 16 * (x - corner[0]), 16 * (z - corner[1])
        grid[:, j:j + 16, i:i + 16] = column
    return grid, 16 * corner


def hops(grid):
    """Possible jumps between small separate platforms."""
    standing = np.zeros(grid.shape, bool)
    standing[:-2] = (grid[:-2] == CUBE) & (grid[1:-1] == AIR) & (grid[2:] == AIR)
    level = np.zeros((3, 3, 3), int)
    level[1] = 1
    labels, _ = ndimage.label(standing, level)
    small = np.bincount(labels.ravel()) <= 12
    small[0] = False
    cells = np.argwhere(small[labels])
    owner = labels[tuple(cells.T)]
    links = collections.defaultdict(dict)
    pairs = cKDTree(cells).query_pairs(6.3, output_type="ndarray") if len(cells) else np.empty((0, 2), int)
    for i, j in np.concatenate([pairs, pairs[:, ::-1]]):
        rise, dz, dx = cells[j] - cells[i]
        gap = math.hypot(max(abs(dx) - 1, 0), max(abs(dz) - 1, 0))
        limit = 3.4 if rise > 0 else 4.25 - 0.3 * rise
        if owner[i] == owner[j] or not -5 <= rise <= 1 or not 0.9 <= gap <= limit:
            continue
        if owner[j] in links[owner[i]] and links[owner[i]][owner[j]][0] <= gap:
            continue
        head = max(cells[i][0], cells[j][0]) + 1
        between = [np.rint(cells[i] + t * (cells[j] - cells[i])).astype(int) for t in (0.25, 0.5, 0.75)]
        if not any(grid[head:head + 2, z, x].any() for _, z, x in between):
            links[owner[i]][owner[j]] = (gap, i, j)
    return cells, links


def sections(grid, rng):
    """Yield (start, goal, low, high, hardest gap) for chains of 4 to 8 jumps."""
    cells, links = hops(grid)
    starts, used = list(links), []
    rng.shuffle(starts)
    for first in starts[:900]:
        came, depth, queue = {first: None}, {first: 0}, collections.deque([first])
        while queue:
            here = queue.popleft()
            for there, link in links.get(here, {}).items() if depth[here] < 8 else ():
                if there not in depth:
                    depth[there], came[there] = depth[here] + 1, (here, link)
                    queue.append(there)
        far = [p for p in depth if depth[p] >= 4]
        if not far:
            continue
        spot, path = max(far, key=lambda p: (depth[p], rng.random())), []
        while came[spot]:
            spot, link = came[spot]
            path.append(link)
        points = np.array([cells[i] for _, i, _ in reversed(path)] + [cells[path[0][2]]])
        low = np.maximum(points.min(0) - [1, 3, 3], 0)
        high = np.minimum(points.max(0) + [5, 3, 3], np.array(grid.shape) - 1)
        middle = (low + high) / 2
        if np.hypot(*(points[0] - points[-1])[1:]) < 6 or np.prod(high - low + 1) > 64000:
            continue
        if any(np.abs(middle - other).max() < 9 for other in used):
            continue
        used.append(middle)
        yield points[0], points[-1], low, high, max(gap for gap, _, _ in path)


def write(folder, save, grid, corner, chain, number):
    start, goal, low, high, _ = chain
    solid = np.pad(grid[tuple(slice(a, b + 1) for a, b in zip(low, high))] == CUBE, 1)
    buried = solid.copy()
    for axis in range(3):
        buried &= np.roll(solid, 1, axis) & np.roll(solid, -1, axis)
    place = lambda p: (int(p[2] - start[2]), int(p[0] - start[0]), int(p[1] - start[1]))
    blocks = {place(p + low - 1) for p in np.argwhere(solid & ~buried)} | {place(goal)}
    x, y, z = start[2] + corner[0], start[0], start[1] + corner[1]
    lines = [f"# {save.name} {number}", f'# Real map section. The start block is {x} {y} {z} in "{save.name}".',
             "# Cut automatically, so it may not follow the intended path.", "# best unknown", "start 0 0 0",
             "goal %d %d %d" % place(goal), *boxes(blocks - {(0, 0, 0), place(goal)})]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{number}.course").write_text("\n".join(lines) + "\n")


def main(out, saves):
    missing, total, pure = collections.Counter(), 0, 0
    for save in saves:
        grid, corner = world(save)
        folder, whole = out / re.sub(r"[^a-z0-9]+", "-", save.name.lower()).strip("-"), []
        for chain in sections(grid, random.Random(1)):
            total += 1
            box = grid[tuple(slice(a, b + 1) for a, b in zip(chain[2], chain[3]))]
            lacking = frozenset(NAMES[k] for k in np.unique(box) if k > CUBE)
            if lacking:
                missing[lacking] += 1
            else:
                whole.append(chain)
        pure += len(whole)
        whole.sort(key=lambda c: -c[4])
        for number, chain in enumerate(whole[:3], 1):
            write(folder, save, grid, corner, chain, number)
        print(f"{save.name}: {len(whole)} sections of full cubes")
    print(f"{pure} of {total} sections use only full cubes. Adding, in the most useful order:")
    have = set()
    for _ in range(8):
        left = set().union(*missing) - have - {"other"}
        if not left:
            break
        reach = lambda n: sum(v for k, v in missing.items() if k <= have | {n})
        have.add(max(left, key=lambda n: (reach(n), sum(v for k, v in missing.items() if n in k))))
        print(f"  {', '.join(sorted(have))}: {pure + sum(v for k, v in missing.items() if k <= have)}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), [Path(s) for s in sys.argv[2:]])
