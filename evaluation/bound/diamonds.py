"""A periodic certificate for arbitrary branching stone paths. See DIAMONDS.md."""

from collections import deque
from heapq import heappop, heappush
from itertools import product

from contacts import PAD, START, distance, drag, travel
from windows import arcs

# Pairs of last-move caps at each column, in thousandths. Air, then run.
CAPS = {
    0: (336, 436),
    3: (336, 436),
    6: (408, 502),
    8: (408, 502),
    10: (351, 450),
    13: (325, 426),
    17: (322, 424),
}
PRICE = {0: 0, 3: 12, 6: 24, 8: 33, 10: 42, 13: 54, 17: 69}
DURATIONS = (12, 12, 9, 9, 12, 15, 12)


def branch(sign, first):
    """One path from (0,0,0) to (20,0,±10)."""
    assert sign in (-1, 1) and first in (1, 2)
    return [
        (x, y, sign * z)
        for x, y, z in (
            (0, 0, 0),
            (3, 0, first),
            (6, 0, 3),
            (8, 1, 5),
            (10, 2, 7),
            (13, 2, 9),
            (17, 0, 10),
            (20, 0, 10),
        )
    ]


def tile():
    return {p for s, f in product((-1, 1), (1, 2)) for p in branch(s, f)[:-1]}


def price(p):
    i, x = divmod(p[0], 20)
    return 81 * i + PRICE[x]


def contacts(anchors, world):
    """Only a complete neighborhood within eight blocks can matter."""
    result = {}
    for x, y, z in anchors:
        p = (x, y, z)
        gaps = []
        for i in range(x - 7, x + 8):
            for j in range(z - 7, z + 8):
                for h in range(3):
                    b = (i, h, j)
                    if b not in world:
                        continue
                    d = distance(p, b, 2 * PAD)
                    if (
                        abs(y - h) == 2
                        and d <= (526000 + travel(395000, True, 1)[0]) ** 2
                    ):
                        raise ValueError("need clearance between bottom and top layers")
                    gaps.append((b, d))
        result[p] = gaps
    return result


def edges(p, gaps, step, tail):
    """Overhang and speed are both determined by the last attempted move."""
    v = drag(tail - 1, step)
    assert v <= 395000 and tail <= 526000
    y = p[1]
    abort = any(
        b[1] == y + 1 and d <= (tail + travel(v, True, 1)[0]) ** 2 for b, d in gaps
    )
    for (jump, gate), levels in arcs(y).items():
        if gate and not (gate == (0, None) and abort):
            continue
        for h in range(3):
            if h not in levels:
                continue
            n = levels[h]
            total, last, _ = travel(v, jump, n)
            reach = tail + total - (last if n > 1 else 0)
            assert reach + 2 * PAD < 8_000_000
            for b, d in gaps:
                if b[1] == h and d <= reach**2:
                    yield b, n, last


def infer(neighbors, key):
    """Find an inductive cap per (group of stones, arrival kind)."""
    incoming = {}
    queue = deque()
    caps = {}
    for p in neighbors:
        for step in (False, True):
            k = key(p), step
            incoming.setdefault(k, []).append(p)
            if k not in caps:
                queue.append(k)
                caps[k] = 1
    while queue:
        k = queue.popleft()
        for p in incoming[k]:
            for b, t, m in edges(p, neighbors[p], k[1], 1000 * caps[k]):
                child = key(b), t == 1
                if m > 1000 * caps[child]:
                    caps[child] = (m + 999) // 1000
                    queue.append(child)
    return caps


def lower(stones, goal):
    """A conditional bound for arbitrary three-layer worlds. No prescribed route."""
    world = set(stones)
    if (
        START not in world
        or goal not in world
        or any(
            y not in (0, 1, 2) or any(type(u) is not int for u in (x, y, z))
            for x, y, z in world
        )
    ):
        raise ValueError("expected integer blocks on layers 0..2")
    nb = contacts(world, world)
    caps = infer(nb, lambda p: p)
    best = {START: 0}
    todo = [(0, START)]
    while todo:
        ticks, p = heappop(todo)
        if ticks != best[p]:
            continue
        if ticks >= 8100000:
            break
        for step in (False, True):
            tail = caps[p, step] * 1000
            if p[1] == goal[1] and distance(p, goal, 2 * PAD) <= tail**2:
                return ticks
            for b, n, last in edges(p, nb[p], step, tail):
                if ticks + n < best.get(b, 8100000):
                    best[b] = ticks + n
                    heappush(todo, (ticks + n, b))
    return 8100000


def check():
    """Check the arrival and tick invariants in a complete neighborhood."""
    tiles = tile()
    world = {
        (x + 20 * i, y, z + 10 * j)
        for i in (-1, 0, 1)
        for j in range(-3, 4)
        if (i + j) % 2 == 0
        for x, y, z in tiles
    }
    assert max(abs(z) for _, _, z in tiles) == 10
    assert max(x for x, _, _ in tiles) == 17
    nb = contacts(tiles, world)
    caps = infer(nb, lambda p: p[0] % 20)
    for p in tiles:
        x, y, _ = p
        for step in (False, True):
            assert caps[x, step] <= CAPS[x][step]
            tail = 1000 * CAPS[x][step]
            if y == 0 and x:
                assert min(x, 20 - x) * 10**6 > 2 * PAD + tail
            for b, n, last in edges(p, nb[p], step, tail):
                assert last <= 1000 * CAPS[b[0] % 20][n == 1], (p, b, n, last)
                assert price(b) - price(p) <= n, (p, b, n)
    return sum(DURATIONS)


def diamond(i):
    """The two ways round one diamond, both first landings available."""
    for s, f in product((-1, 1), (1, 2)):
        for x, y, z in branch(s, f):
            yield 40 * i + x, y, z
        for x, y, z in branch(-s, f):
            yield 40 * i + 20 + x, y, z + 10 * s
