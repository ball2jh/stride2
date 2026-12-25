"""An integer potential on ground contacts, conditional on the stone projection.

No route is read. Each block gets one label, shared by all visits at all
times and all speeds. A legal transition of n ticks may increase the label
by at most n. See engine/BOUNDS.md for the assumptions behind the graph.
"""

from bisect import bisect_left
from collections import defaultdict
from functools import cache
from heapq import heappop, heappush
from itertools import product
from pathlib import Path

START = (0, 0, 0)
UNIT = 10**6
PAD = 801000
# Drag and push in millionths.
AIR = 910001, 26110
RUN = 546001, 130110
JUMP = 546001, 327510
# A contact can be before the landing move, or partway through a step.
# .395 carried speed plus .1301 ground push (air push is smaller).
OFFSET = PAD + 526000


def read(path):
    blocks = set()
    start = goal = None
    for line in path.read_text().splitlines():
        words = line.partition("#")[0].split()
        if not words:
            continue
        kind = words[0]
        xyz = tuple(map(int, words[1:]))
        if kind == "fill" and len(xyz) == 6:
            blocks.update(
                product(
                    *(range(min(a, b), max(a, b) + 1) for a, b in zip(xyz[:3], xyz[3:]))
                )
            )
            continue
        if len(xyz) != 3:
            raise ValueError(line)
        if kind == "start" and start is None:
            start = xyz
        elif kind == "goal" and goal is None:
            goal = xyz
        elif kind != "stone":
            raise ValueError(line)
        blocks.add(xyz)
    if start != START or goal is None or any(not -64 <= y <= 319 for _, y, _ in blocks):
        raise ValueError("Expected a static stone course starting at the origin")
    return blocks, goal


@cache
def falls(jump, stop):
    """(Relative floor height, contact tick) for a vertical arc.

    Heights in ten-billionths. Round the velocity down at each tick.
    The projection assumes the same integer crossings as these arcs.
    """
    m = 10**10
    y = 0
    v = 42 * m // 100 if jump else -784 * m // 10000
    out = {}
    for t in range(1, 200):
        old = y
        if t == abs(stop):
            # Retry at launch height, or bump while standing or crouching.
            y = {-1: 0, 1: 2, 2: 5, 5: 12}[stop] * (m // 10)
            v = 0
        else:
            y += v
        if y < old:
            for h in range(old // m, y // m, -1):
                out[h] = t
            if y < -383 * m:
                return out
        v = (v - 8 * m // 100) * 98 // 100
    raise ArithmeticError("Incomplete fall")


def drag(u, ground):
    return (u * (RUN[0] if ground else AIR[0]) + UNIT - 1) // UNIT


@cache
def travel(v, jump, ticks):
    """Total travel, last move and exit speed, rounded up to millionths."""
    last = 0
    distance = 0
    for t in range(ticks):
        u = v + (AIR if t else JUMP if jump else RUN)[1]
        last = u + 1
        distance += last
        v = drag(u, t == 0)
    return distance, last, v


def reach(spawn, jump, ticks):
    return travel(0 if spawn else 395000, jump, ticks)[0]


@cache
def schedules(low, high, dy):
    arcs = [(False, 0), (True, 0)]
    if low:
        arcs.extend([(True, -1), (True, 1), (True, 2)])
    if high:
        arcs.append((True, 5))
    result = []
    for jump, stop in arcs:
        ticks = falls(jump, stop).get(dy)
        if ticks is not None:
            result.append((ticks, jump))
    return sorted(set(result))


@cache
def options(spawn, low, high, dy):
    result = []
    for ticks, jump in schedules(low, high, dy):
        # A one-tick ground step can meet a face during the move.
        n = ticks if ticks == 1 else ticks - 1
        result.append((ticks, reach(spawn, jump, n)))
    return sorted(result)


def distance(a, b, margin):
    """Squared distance between horizontal boxes with summed half-width margin."""
    return sum(max(abs(a[k] - b[k]) * UNIT - margin, 0) ** 2 for k in (0, 2))


def neighborhoods(blocks):
    """Index landing candidates by height, including returns to the source."""
    rows = defaultdict(list)
    for x, y, z in sorted(blocks):
        rows[y].append((x, y, z))

    def near(x, y, z, r):
        row = rows.get(y, ())
        for i in range(bisect_left(row, (x - r,)), bisect_left(row, (x + r + 1,))):
            if abs(row[i][2] - z) <= r:
                yield row[i]

    for node in [None, *blocks]:
        a = node or START
        x, y, z = a
        spawn = node is None
        margin = PAD if spawn else PAD + OFFSET
        # Contact with a low ceiling takes at most two moves, a high
        # one five. The guard uses the footprint before the hit.
        low = any(near(x, y + 3, z, 3))
        high = any(near(x, y + 4, z, 5))
        groups = []
        for level in rows:
            choices = options(spawn, low, high, level - y)
            if not choices:
                continue
            radius = (margin + max(r for _, r in choices)) // UNIT
            targets = list(near(x, level, z, radius))
            if targets:
                groups.append((level - y, targets))
        yield node, low, high, groups


def graph(blocks, goal):
    """None is the actual spawn. START is a later visit to its block."""
    edges = {}
    wins = set()
    for node, low, high, groups in neighborhoods(blocks):
        a = node or START
        spawn = node is None
        margin = PAD if spawn else PAD + OFFSET
        if a[1] == goal[1] and distance(a, goal, margin) == 0:
            wins.add(node)
        edges[node] = []
        for dy, targets in groups:
            choices = options(spawn, low, high, dy)
            for b in targets:
                if b == node:
                    continue
                d = distance(a, b, margin)
                for ticks, r in choices:
                    if d <= r * r:
                        edges[node].append((b, ticks))
                        break
    return edges, wins


def potential(edges, wins, cap):
    """Dijkstra proposes labels. Every unreached block can take the cap."""
    label = dict.fromkeys(edges, cap)
    label[None] = 0
    todo = [(0, None)]
    while todo:
        cost, a = heappop(todo)
        if cost != label[a]:
            continue
        if a in wins:
            break
        for b, t in edges[a]:
            if cost + t < label[b]:
                label[b] = cost + t
                heappush(todo, (cost + t, b))
    lower = min(label[b] for b in wins)
    return {b: min(lower, v) for b, v in label.items()}


def check(edges, wins, label):
    if label[None] != 0 or any(type(label[a]) is not int for a in edges):
        raise ValueError("Invalid potential")
    for a, ways in edges.items():
        for b, t in ways:
            if label[b] > label[a] + t:
                raise ValueError((a, b, t))
    return min(label[b] for b in wins)


if __name__ == "__main__":
    from sys import argv

    for file in argv[1:]:
        edges, wins = graph(*read(Path(file)))
        label = potential(edges, wins, 4096)
        print(
            file,
            "conditional lower",
            check(edges, wins, label),
            "labels",
            len(edges),
            "edges",
            sum(map(len, edges.values())),
        )
