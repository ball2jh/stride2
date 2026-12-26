"""Exact, independent Row problems on either side of three compulsory jumps.

Positions are at the pre-landing tick. See FINDINGS.md for the product
argument and test_seams.py for the rational certificate.
"""

from functools import cache, lru_cache
from itertools import chain, product
from math import inf

from deadlines import START, Deadlines, Edge, Q
from schedules import Leg, Row, hull

RIM = Q(76, 100)
SPEED = Q(33, 100)
BOX = hull(product((-RIM, RIM), (-SPEED, SPEED)))


def shift(p, dx):
    return [(x + dx, v) for x, v in p]


def flight(heights, jump, runs=None):
    """From launch (runs=None) or before landing, to just before landing."""
    row = Row([(0, 0)] + [(x + 10, h) for x, h in heights] + [(30, 0)], exact=True)
    leg = Leg(1, len(heights), jump, runs or 0)
    moves = row.flight(leg) if runs is None else row.moves(leg)
    return Edge(
        0,
        tuple(
            (
                Q(k),
                Q(r),
                Q(a) - 10 if a != -inf else -inf,
                Q(b) - 10 if b != inf else inf,
            )
            for k, r, a, b in moves
        ),
        leg,
    )


def exits():
    # The only possible skip is a six-block drop. A low middle stone
    # gives the same gates as an empty gap. A high one adds a gate.
    for a, b in product((0, 1), repeat=2):
        for d in range(3, 6):
            yield ((0, a), (d, b)), True
        if a > b:
            yield ((0, a), (3, b)), False
            for y in (0, 1):
                yield ((0, a), (3, y), (6, b)), True


@cache
def envelope():
    """Outer set for the end of the three jumps, allowing any run-ups."""
    edges = [flight(((0, 0), (3, 0)), True, r) for r in range(18)]
    p = BOX
    for _ in range(3):
        p = hull((x - 3, v) for e in edges for x, v in e.arrive(p))
    return p


def seams(stones):
    """Indices of the first stone of each disjoint group of four."""
    free = 1
    for i in range(1, len(stones) - 4):
        if i < free:
            continue
        x, y = stones[i]
        if any(stones[i + j] != (x + 3 * j, y) for j in (1, 2, 3)):
            continue
        # The two nearest gaps on each side bound incoming and outgoing
        # flights. A 3 + 3 drop could skip a boundary of the group.
        if any(
            stones[j + 1][0] - stones[j][0] < 3
            for j in (i - 2, i - 1, i + 3, i + 4)
            if 0 <= j < len(stones) - 1
        ):
            continue
        a, b = stones[i - 1]
        c, d = stones[i + 4]
        if (x - a == 3 and b > y) or (c - x == 12 and y > d):
            continue
        yield i
        free = i + 4


@lru_cache(maxsize=4096)
def section(points, spawn, goal):
    """Normalize by translation. A sentinel defers the last touchdown."""
    lead = 0 if spawn else 1
    x = 10 * lead
    stones = [(0, 0)] if lead else []
    stones.extend((x + d, h) for d, h in points)
    end = len(stones) - 1
    if not goal:
        stones.append((stones[-1][0] + 10, 0))
    start = START if spawn else shift(envelope(), x)
    result = Deadlines(stones, entry=lead, arrivals=start, stop=end).solve()
    if result is None:
        return None
    ticks, path = result
    return ticks, tuple(Leg(e.start - lead, e.end - lead, e.jump, e.runs) for e in path)


def solve(stones, *, trace=True):
    """Return (ticks, schedule), just ticks without trace, or None.

    With bounded sections the time-only scan uses bounded working space
    beyond the input and counters. Unsplit sections can be expensive.
    """
    Row(stones)
    start = ticks = 0
    path = []
    for end in chain(seams(stones), [len(stones) - 1]):
        goal = end == len(stones) - 1
        points = tuple((x - stones[start][0], h) for x, h in stones[start : end + 1])
        result = section(points, start == 0, goal)
        if result is None:
            return None
        cost, legs = result
        ticks += cost
        if trace:
            path.extend(
                Leg(start + e.start, start + e.end, e.jump, e.runs) for e in legs
            )
        if not goal:
            if trace:
                path.extend(Leg(j, j + 1, True) for j in range(end, end + 3))
            ticks += 36
            start = end + 3
    return (ticks, tuple(path)) if trace else ticks
