#!/usr/bin/env python3
"""Take whole maps out of Minecraft saves, with the checkpoints their makers numbered.

usage: whole.py OUT SAVE...

LinkCraft's bonus maps have signs that say which checkpoint comes next, up to
the finish. So the way through is the maker's own. The course runs from the
first checkpoint to the finish, and lists all of them:

    # checkpoint NAME X Y Z

X Y Z is the block under the sign. `./stride legs` plans from each one to the
next. Doors and gates stand open, since plates and buttons would open them.
Pistons and other things that move stay as they were saved. Needs the same
packages as chains.py.
"""
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

import maps
from chains import Map, ask
from routes import boxes

SIDE, BELOW, ABOVE = 16, 14, 14  # Blocks to keep around the checkpoints.
APART = 95  # Signs further than this from all others belong to the next map.


def words(value):
    """The text of a sign in any version's format."""
    if isinstance(value, dict):
        return str(value.get("text", value.get("", ""))) + "".join(map(words, value.get("extra", [])))
    if isinstance(value, list):
        return "".join(map(words, value))
    value = str(value)
    if value[:1] in tuple('{["'):
        try:
            return words(json.loads(value))
        except ValueError:
            pass
    return value


def signs(save):
    for chunk in maps.chunks(save):
        level = chunk.get("Level", chunk)
        for entity in level.get("TileEntities") or level.get("block_entities") or []:
            if "sign" in str(entity.get("id", "")).lower():
                lines = [entity.get(f"Text{i}", "") for i in range(1, 5)]
                for side in ("front_text", "back_text"):
                    lines += (entity.get(side) or {}).get("messages", [])
                yield (entity["x"], entity["y"], entity["z"]), re.sub("§.", "", " ".join(map(words, lines)))


def checkpoints(save):
    """Numbers, names and places of the signs, in order."""
    found = []
    for place, text in signs(save):
        if match := re.search(r"\[CP#([\d#]+)\]", text):
            number = [int(n) for n in match[1].split("#")]
            found.append((number, ".".join(map(str, number)), place))
        elif re.search("finish", text, re.I):
            found.append(([10000], "finish", place))
    found.sort()
    if not found or found[0][0][0] != 0:
        return []
    ours = found[:1]
    while more := [f for f in found if f not in ours and min(math.dist(f[2], o[2]) for o in ours) < APART]:
        ours += more
    return sorted(ours)


def ajar(block):
    return block.replace("open=false", "open=true") if re.match(r"\w+_(door|fence_gate)\[", block) else block


def under(world, place):
    """The block that holds a player who stands at this sign."""
    x, y, z = place
    away = np.abs(world.cells - [y - 1, z - world.north, x - world.west])
    near = np.nonzero((away <= 2).all(1) & ~world.climbs)[0]
    return min(near, key=lambda i: 2 * away[i].sum() + 3 * (not world.cube[i]), default=None)


def course(save):
    marks = checkpoints(save)
    if len(marks) < 3:
        return None
    world = Map(save, np.median([[m[2][0], m[2][2]] for m in marks], 0))
    places = {}
    for _, name, place in marks:
        spot = under(world, place)
        if spot is None:
            print(f"{save.name}: nowhere to stand at checkpoint {name}")
        elif name not in places:
            places[name] = world.cells[spot]
    cells = np.array(list(places.values()))
    low = np.maximum(cells.min(0) - [BELOW, SIDE, SIDE], 0)
    high = np.minimum(cells.max(0) + [ABOVE, SIDE, SIDE], np.array(world.blocks.shape) - 1)
    box = world.blocks[tuple(slice(a, b + 1) for a, b in zip(low, high))]
    origin = cells[0]
    here = lambda cell: tuple(int(v) for v in (cell - origin)[[2, 0, 1]])
    raw = [(*here(cell + low), ajar(world.word(box[tuple(cell)]))) for cell in np.argwhere(box)]
    # Leave out the few that have no fixed shape, like bamboo.
    names = sorted({r[3] for r in raw})
    odd = {n for n, answer in zip(names, ask([[(0, 0, 0, n)] for n in names])) if answer is None}
    shapes, found = next(iter(ask([[r for r in raw if r[3] not in odd]])))
    kinds = {}
    for place, name in found.items():
        kinds.setdefault(name, set()).add(place)
    solid = kinds.pop("stone")
    near = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
    shell = {p for p in solid if not all((p[0] + a, p[1] + b, p[2] + c) in solid for a, b, c in near)}
    goal = here(cells[-1])
    assert (0, 0, 0) in solid, "The first checkpoint is not on a full cube"
    kind = next((name for name, places in kinds.items() if goal in places), None)
    x, y, z = origin[2] + world.west, origin[0], origin[1] + world.north
    lines = [f"# {save.name}, the whole map", f'# The start block is {x} {y} {z} in "{save.name}".', "# best unknown",
             *(f"# checkpoint {name} %d %d %d" % here(cell) for name, cell in places.items()),
             *shapes.values(), "start 0 0 0",
             "goal " + (f"{kind} " if kind else "") + "%d %d %d" % goal, *boxes(shell - {(0, 0, 0), goal})]
    for name, places_ in kinds.items():
        if places_ - {goal}:
            lines += [re.sub("^(stone|fill)", lambda _: name, b) for b in boxes(places_ - {goal})]
    print(f"{save.name}: {len(places)} checkpoints, {len(shell) + sum(map(len, kinds.values()))} blocks"
          + (f", left out {sorted(odd)}" if odd else ""), flush=True)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    for save in map(Path, sys.argv[2:]):
        if text := course(save):
            name = re.sub(r"[^a-z0-9]+", "-", save.name.lower()).strip("-")
            Path(sys.argv[1]).mkdir(parents=True, exist_ok=True)
            (Path(sys.argv[1]) / f"{name}.course").write_text(text)
