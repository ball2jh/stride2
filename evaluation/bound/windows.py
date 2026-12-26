"""Lower bounds from the places reachable at each speed on full stone.

No route, support order or steering directions are inputs. See engine/BOUNDS.md
for how the contact rules follow from the tick and where rounding matters.
"""

from bisect import bisect_left
from collections import defaultdict
from functools import cache, lru_cache
from math import ceil, floor
from pathlib import Path

from contacts import PAD, START, UNIT, read, travel

# Support numbers along X, Z, -X, -Z, X+Z, Z-X, -X-Z and X-Z.
POINT = (0,) * 8


def footprint(block):
    x, _, z = block
    a, b = x * UNIT + PAD, z * UNIT + PAD
    c, d = 2 * PAD - a, 2 * PAD - b
    return a, b, c, d, a + b, c + b, c + d, a + d


def expand(p, distance):
    a, b, c, d, e, f, g, h = p
    r = distance
    s = (r * 1414214 + UNIT - 1) // UNIT
    return a + r, b + r, c + r, d + r, e + s, f + s, g + s, h + s


def intersect(p, q):
    # Tighten axes with diagonals, then diagonals with axes. An empty
    # interval excludes. Missing a contradiction only enlarges the set.
    a, b, c, d, e, f, g, h = map(min, p, q)
    a, b = min(a, e + d, h + b), min(b, e + c, f + a)
    c, d = min(c, f + d, g + b), min(d, g + a, h + c)
    if a + c < 0 or b + d < 0 or e + g < 0 or f + h < 0:
        return None
    return a, b, c, d, min(e, a + b), min(f, c + b), min(g, c + d), min(h, a + d)


def contains(p, q):
    return all(map(int.__ge__, p, q))


# Vertical paths start at a contact, with base one below the feet. The
# optional gate gives the tick just before hitting a ceiling and its base.
# (0, None) permits a zero-height step retry on the launch move.
GRAVITY = -0.0784000015258789
POSES = (0.6000000238418579, 1.5, 1.7999999523162842)


@cache
def arcs(base):
    out = defaultdict(dict)
    start = float(base + 1)
    paths = [
        (False, 0, start, GRAVITY, None),
        (True, 0, start, 0.41999998688697815, None),
        (True, 1, start, GRAVITY, (0, None)),
    ]
    while paths:
        jump, t, y, v, gate = paths.pop()
        while y >= -63:
            if abs(v) < 0.003:
                raise ArithmeticError("vertical reset")
            if v > 0:
                for height in POSES:
                    top = y + height
                    face = ceil(top - 1e-7)
                    gap = face - top
                    if -1e-7 <= gap < v:
                        if gap < 0.000317:
                            raise ArithmeticError("tiny ceiling clip")
                        paths.append((True, t + 1, y + gap, GRAVITY, (t, face)))
            else:
                # All crossed tops are possible. Check that even a retry
                # after a landing puts the feet at the same integer.
                for top in range(floor(y) + 1, floor(y + v) - 2, -1):
                    gap = top - y
                    if v < gap <= 1e-7:
                        if (gap and gap > -0.000317) or y + gap != top:
                            raise ArithmeticError("uncertain floor clip")
                        times = out[jump, gate]
                        if times.setdefault(top - 1, t + 1) != t + 1:
                            raise ArithmeticError("ambiguous crossing")
            y += v
            v = (v - 0.08) * 0.9800000190734863
            t += 1
        if y + 1e-7 >= -63:
            raise ArithmeticError("tiny miss below world")
    return out


@lru_cache(maxsize=16384)
def flight(v, jump, ticks):
    return travel(v, jump, ticks)


def radius(jump, ticks):
    # Two footprints, one previous last move and the new travel.
    reach = flight(395000, jump, ticks)[0]
    return (2 * PAD + 526000 + reach) // UNIT


def graph(blocks):
    rows = defaultdict(list)
    for b in sorted(blocks):
        rows[b[1]].append(b)

    def near(level, r):
        row = rows.get(level, ())
        lo = bisect_left(row, (x - r,))
        hi = bisect_left(row, (x + r + 1,))
        return [b for b in row[lo:hi] if abs(b[2] - z) <= r]

    # A step retry can use a cube's bottom grid line. Represent that
    # witness like a floor, but never accept it for an airborne landing.
    sites = blocks | {(x, y - 1, z) for x, y, z in blocks if y - 1 in rows}
    edges = {}
    step_radius = radius(False, 1)
    for site in sites:
        x, y, z = site
        steps = near(y, step_radius) + [
            (a, y, c) for a, _, c in near(y + 1, step_radius)
        ]
        ways = []
        for (jump, gate), times in arcs(y).items():
            guards = []
            if gate:
                before, face = gate
                if face is None:
                    r = radius(True, 1)
                    guards = [b for h in range(y + 1, y + 4) for b in near(h, r)]
                else:
                    guards = near(face, radius(True, before))
                if not guards:
                    continue
            targets = []
            for level in rows:
                n = times.get(level)
                if not n or n == 1:
                    continue
                choices = near(level, radius(jump, n - 1))
                if choices:
                    targets.append((n, choices))
            if targets:
                ways.append((jump, gate, guards, targets))
        edges[site] = steps, ways
    return edges, {b: footprint(b) for b in sites}


def successors(edges, boxes, site, p, v):
    steps, ways = edges[site]
    d, _, w = flight(v, False, 1)
    end = expand(p, d)
    for b in steps:
        # A retry needs a block within the requested component sweep,
        # even if neither endpoint overlaps it.
        if intersect(end, boxes[b]):
            q = intersect(end, expand(boxes[b], d))
            if q:
                yield 1, b, q, w

    for jump, gate, guards, targets in ways:
        prefix = 0
        start = p
        if gate:
            before, face = gate
            prefix = flight(v, True, before)[0]
            reach = expand(p, prefix)
            start = None
            for block in guards:
                window = boxes[block]
                if face is None:
                    window = expand(window, flight(v, True, 1)[0])
                part = intersect(reach, window)
                if part:
                    start = tuple(map(max, start, part)) if start else part
            if not start:
                continue
        for n, choices in targets:
            total, last, w = flight(v, jump, n)
            head = expand(start, total - last - prefix)
            for b in choices:
                contact = intersect(head, boxes[b])
                if contact:
                    yield n, b, expand(contact, last), w


def lower(blocks, goal, horizon=4096):
    """Cover every finish strictly before horizon. A cap is not exclusion."""
    if not 0 <= horizon <= 4096 or START not in blocks or goal not in blocks:
        raise ValueError("expected a stone course and horizon in 0..4096")
    if any(not -64 <= y <= 319 for _, y, _ in blocks):
        raise ValueError("stone outside world")
    edges, boxes = graph(blocks)
    pending = {0: {START: {0: POINT}}}
    past = defaultdict(list)
    while pending:
        t = min(pending)
        if t >= horizon:
            break
        for site, batch in pending.pop(t).items():
            prev = past[site]
            for v in sorted(batch, reverse=True):
                p = batch[v]
                if any(w >= v and contains(q, p) for w, q in prev):
                    continue
                prev[:] = [(w, q) for w, q in prev if w > v or not contains(p, q)]
                prev.append((v, p))
                if site[1] == goal[1] and intersect(p, boxes[goal]):
                    return t
                for n, b, q, w in successors(edges, boxes, site, p, v):
                    if t + n >= horizon:
                        continue
                    w = (w + 999) // 1000 * 1000
                    dest = pending.setdefault(t + n, {}).setdefault(b, {})
                    dest[w] = tuple(map(max, dest[w], q)) if w in dest else q
    return horizon


if __name__ == "__main__":
    from sys import argv

    for file in map(Path, argv[1:]):
        print(file, "conditional lower", lower(*read(file)))
