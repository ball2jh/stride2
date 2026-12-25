"""Carry momentum across ground contacts under contacts.py's stone projection.

A label bounds the last move in millionths. That same move determines
both overhang and speed. Keep ground and air drag separate. A missing
label excludes that arrival at every time. See engine/BOUNDS.md.
"""

from bisect import bisect_right
from functools import cache
from heapq import heappop, heappush
from pathlib import Path

from contacts import (
    AIR,
    JUMP,
    PAD,
    RUN,
    START,
    UNIT,
    distance,
    drag,
    neighborhoods,
    read,
    schedules,
    travel,
)

SPAWN = None, False


def gaps(blocks):
    """Squared gaps between contact boxes, grouped by flight schedule."""
    edges = {}
    for node, low, high, groups in neighborhoods(blocks):
        margin = PAD if node is None else 2 * PAD
        edges[node] = []
        for dy, targets in groups:
            gaps = sorted((distance(node or START, b, margin), b) for b in targets)
            for ticks, jump in schedules(low, high, dy):
                edges[node].append((ticks, jump, gaps))
    return edges


@cache
def flight(last, step, ticks, jump):
    speed = drag(last - 1, step) if last else 0
    total, move, _ = travel(speed, jump, ticks)
    # Air contacts precede the last move. A ground step may need it.
    return last + total - (move if ticks > 1 else 0), move


def transitions(edges, key, last):
    node, step = key
    for ticks, jump, targets in edges[node]:
        radius, move = flight(last, step, ticks, jump)
        square = radius * radius
        for gap, b in targets:
            if gap > square:
                break
            yield (b, ticks == 1), ticks, move, jump, gap


def solve(edges):
    """At each support keep only improvements to the largest move seen so far."""
    labels = {}
    queue = [0]
    pending = {0: {SPAWN: 0}}
    while queue:
        t = heappop(queue)
        for key, last in pending.pop(t).items():
            if key in labels and last <= labels[key][-1][1]:
                continue
            labels.setdefault(key, []).append((t, last))
            for dest, ticks, move, _, _ in transitions(edges, key, last):
                if dest in labels and move <= labels[dest][-1][1]:
                    continue
                when = t + ticks
                if when not in pending:
                    pending[when] = {}
                    heappush(queue, when)
                batch = pending[when]
                # Round the proposed caps up to thousandths to converge sooner.
                if move > batch.get(dest, -1):
                    batch[dest] = (move + 999) // 1000 * 1000
    return labels


def can_win(key, goal, last):
    a = key[0] or START
    margin = PAD if key == SPAWN else 2 * PAD
    return a[1] == goal[1] and distance(a, goal, margin) <= last**2


def at(curve, t):
    i = bisect_right(curve, (t, 526000))
    return curve[i - 1][1] if i else -1


def prepend(arc, price):
    """If a suffix covers at most A*v + B, price the preceding arc too."""
    a, b = price
    for k, r in reversed(arc):
        b += 1 + (a + UNIT - 1) // UNIT
        a = UNIT + (a * k + UNIT - 1) // UNIT
        b += (a * r + UNIT - 1) // UNIT
    return a, b


def refine(edges, goal, labels, lower, budget=10000):
    """Price complete schedules in order. Stop at the first inconclusive time."""
    from chords import Budget, Exhausted, separate
    from chords import check as score

    cuts = {}
    prices = Budget(250000)

    incoming = {}
    for key, curve in labels.items():
        for dest, ticks, _, jump, gap in transitions(edges, key, curve[-1][1]):
            incoming.setdefault(dest, []).append((key, ticks, jump, gap))

    # Identical remaining ticks and boxes need just one test, regardless
    # of the supports touched during the intervening ground steps.
    while budget > 0:
        todo = {}
        for key, curve in labels.items():
            last = at(curve, lower)
            if last >= 0 and can_win(key, goal, last):
                todo[key, lower, (), ((lower, goal[0], goal[2]),)] = (0, 0)
        seen = set()
        while todo:
            state, price = todo.popitem()
            seen.add(state)
            budget -= 1
            if budget < 0:
                return lower
            key, t, steps, boxes = state
            last = at(labels[key], t)
            speed = drag(last - 1, key[1]) if last else 0
            a, b = price
            reach = last + b + (a * speed + UNIT - 1) // UNIT
            margin = PAD if key == SPAWN else 2 * PAD
            if distance(key[0] or START, goal, margin) > reach**2:
                continue
            if key == SPAWN:
                # Nearby histories often differ by just one running tick.
                # Reprice the last successful directions on this schedule.
                try:
                    weights = cuts.get(len(boxes))
                    if weights is not None:
                        need, cap = score(steps, boxes, weights, prices)
                        if need > cap:
                            continue
                    weights = separate(steps, boxes, prices)
                except Exhausted:
                    return lower
                if weights is None:
                    return lower
                cuts[len(boxes)] = weights
                continue
            x, _, z = key[0]
            for source, ticks, jump, gap in incoming.get(key, ()):
                last = at(labels[source], t - ticks)
                if last < 0 or (source == SPAWN and t != ticks):
                    continue
                radius, _ = flight(last, source[1], ticks, jump)
                if gap > radius**2:
                    continue
                # A ground step can touch its support partway through the move.
                # Omit that checkpoint but still charge the move and its drag.
                before = ((t - 1, x, z),) + boxes if ticks > 1 else boxes
                arc = (JUMP if jump else RUN,) + (AIR,) * (ticks - 1)
                prev = source, t - ticks, arc + steps, before
                if prev not in seen and prev not in todo:
                    if len(todo) >= budget:
                        return lower
                    todo[prev] = prepend(arc, price)
        lower += 1
    return lower


def check(edges, goal, labels):
    """Check induction at every breakpoint, without a horizon or a replay."""
    if labels.get(SPAWN) != [(0, 0)]:
        raise ValueError("missing spawn")
    for (node, step), curve in labels.items():
        t0 = m0 = -1
        for t, m in curve:
            if (
                type(t) is not int
                or type(m) is not int
                or t <= t0
                or m <= m0
                or m > 526000
                or (m and drag(m - 1, step) > 395000)
            ):
                raise ValueError("invalid contact curve")
            t0, m0 = t, m

    lower = None
    for key, curve in labels.items():
        for t, last in curve:
            if can_win(key, goal, last):
                lower = t if lower is None else min(lower, t)
            for dest, ticks, move, _, _ in transitions(edges, key, last):
                if at(labels.get(dest, ()), t + ticks) < move:
                    raise ValueError((key, dest, t, ticks, move))
    return lower


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--turns", action="store_true", help="try pricing earliest histories with SciPy"
    )
    parser.add_argument("courses", nargs="+", type=Path)
    args = parser.parse_args()
    for file in args.courses:
        blocks, goal = read(file)
        edges = gaps(blocks)
        labels = solve(edges)
        lower = check(edges, goal, labels)
        if args.turns and lower:
            lower = refine(edges, goal, labels, lower)
        result = "unreachable" if lower is None else f"lower {lower}"
        print(file, "conditional", result, "labels", sum(map(len, labels.values())))
