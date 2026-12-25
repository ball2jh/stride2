"""Project a winding low-roof course onto one progress coordinate.

A contact may use a different axis on every stone. See engine/BOUNDS.md
for the conditions on the offsets, speed and contact timings.
"""

from bisect import bisect_right
from functools import cache
from itertools import product

from contacts import AIR, UNIT, drag, travel
from rhythm import RIM, frontier

DURATIONS = (1, 3, 6)
CAP = 353131
AXES = ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1))


@cache
def advance(v, ticks):
    if ticks != 6:
        return travel(v, ticks == 3, ticks)
    # Sprint kick plus two crouched keys, then four slow air pushes.
    distance = 0
    for i, push in enumerate((241400, 10900, 10900, 10900, 10900, AIR[1])):
        last = v + push + 1
        distance += last
        v = drag(v + push, i == 0)
    return distance, last, v


def reach():
    """Maximum distance between required footprints, across a tick boundary."""
    tail = head = 0
    for n in DURATIONS:
        total, last, speed = advance(CAP, n)
        if speed > CAP:
            raise ArithmeticError("Carried speed is not invariant")
        tail = max(tail, last)
        head = max(head, total if n == 1 else total - last)
    return head + tail


DIRECTIONS = tuple((10 * x, 10 * y) for x, y in AXES) + tuple(
    product((-7, 7), repeat=2)
)


def separation(a, b, u, v):
    """Maximum certified increase of the offset from a to b."""
    return (
        max(
            sum(
                h * (y - x) * UNIT - RIM * (abs(h - 10 * s) + abs(h - 10 * t))
                for x, y, h, s, t in zip(a, b, direction, u, v)
            )
            for direction in DIRECTIONS
        )
        // 10
    )


def project(points, axes):
    """Return all progress intervals and the goal's lower edge.

    The first stone is spawn, the last one the goal. Include every
    possible support. Order has no effect on any other stone.
    """
    if len(axes) != len(points) or not points or any(u not in AXES for u in axes):
        raise ValueError("Need one signed axis or zero per stone")
    if any(len(p) != 2 or any(type(x) is not int for x in p) for p in points):
        raise ValueError("Expected horizontal block coordinates")
    radius = reach()
    edges = []
    for i, j in product(range(len(points)), repeat=2):
        a, b = points[i], points[j]
        if (
            i == j
            or sum(max(0, abs(x - y) * UNIT - 2 * RIM) ** 2 for x, y in zip(a, b))
            > radius**2
        ):
            continue
        edges.append((i, j, separation(a, b, axes[i], axes[j])))

    # Difference constraints. A reverse edge may have a negative cost.
    offsets = [0] + [None] * (len(points) - 1)
    for _ in points:
        changed = False
        for i, j, cost in edges:
            if offsets[i] is None:
                continue
            value = offsets[i] + cost
            if offsets[j] is None or value < offsets[j]:
                offsets[j] = value
                changed = True
        if not changed:
            break
    else:
        raise ValueError("Incompatible progress axes")
    if None in offsets:
        raise ValueError("Disconnected supports")
    spans = []
    for offset, axis in zip(offsets, axes):
        r = 0 if axis == (0, 0) else RIM
        spans.append((offset - r, offset + r))
    return spans, spans[-1][0]


def transitions(spans):
    starts, ends = [], []
    for a, b in sorted(spans):
        starts.append(a)
        ends.append(max(ends[-1], b) if ends else b)

    def cap(x):
        return min(x, ends[bisect_right(starts, x) - 1])

    def moves(x, v, first):
        for n in DURATIONS:
            if first and n == 6:
                continue
            distance, last, speed = advance(v, n)
            if n == 1:
                end = max(cap(x) + distance, cap(x + distance))
            else:
                end = cap(x + distance - last) + last
            yield n, end, speed

    return moves


def earliest(points, axes, horizon):
    """A lower bound under the projection, truncated at horizon."""
    spans, goal = project(points, axes)
    return frontier(goal, transitions(spans), horizon)
