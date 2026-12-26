"""Compile infinite families of Row problems to exact lookup tables.

Read gaps and heights backwards from the goal. A transition pays the
change of reference time and remembers how to realize each new label
in terms of old labels. The geometry is needed only during compilation.
"""

from dataclasses import dataclass
from functools import cache
from heapq import heappop, heappush
from itertools import product

from deadlines import START, Edge, Q, graph, meet
from schedules import Leg, Region, Row, hull


@dataclass(frozen=True)
class Site:
    x: int
    height: int
    goal: bool
    labels: tuple  # (relative time, polygon in local coordinates)


@dataclass(frozen=True, order=True)
class Link:
    skip: int
    jump: bool
    runs: int
    label: int  # index at destination


@cache
def local(points, spawn, final):
    # Give an interior stone a predecessor so its first move is a
    # landing. Mark a truncated right boundary by a distant sentinel.
    base = 0 if spawn else 10
    stones = [] if spawn else [(0, 0)]
    stones.extend((x + base, y) for x, y in points)
    if not final:
        stones.append((base + 20, 0))
    first = 0 if spawn else 2
    edges = graph(Row(stones, exact=True))
    return tuple(
        [
            (
                e.target - first,
                tuple((k, r, a - base, b - base) for k, r, a, b in e.moves),
                e.leg and e.leg.jump,
            )
            for e in edges[u]
        ]
        for u in (first, first + 1)
    )


def compiler(gaps, heights, limit):
    """Exhaust all reachable suffix tables or explicitly report nonclosure."""
    gaps = tuple(sorted(set(gaps)))
    heights = tuple(sorted(set(heights)))
    if not gaps or not all(type(d) is int and 2 <= d <= 6 for d in gaps):
        raise ValueError("use integer spacings between two and six")
    if not heights or not set(heights) <= {0, 1} or limit < len(heights):
        raise ValueError("need room for one goal state per allowed height")
    row = Row([(0, 0)], exact=True)
    box = (*map(Q, row.over(0)), Q(row.speed))
    goal = tuple(hull(product(box[:2], (-box[2], box[2]))))

    @cache
    def before(dx, moves, p):
        shifted = [(x + dx, v) for x, v in p]
        return tuple(hull(Edge(0, moves, None).before(shifted, box)))

    @cache
    def region(p):
        return Region(p)

    @cache
    def covers(a, b):
        return region(a).covers(region(b), 0)

    def extend(tail, dx, height, spawn):
        right = [s for s in tail if s.x + dx <= 6]
        points = ((0, height),) + tuple((s.x + dx, s.height) for s in right)
        landing, running = local(points, spawn, right[-1].goal)
        queue = []
        runners = []
        loop = None
        for u, edges in ((1, running), (0, landing)):
            for target, moves, jump in edges:
                if target == 1:
                    if u:
                        loop = moves
                    else:
                        for t, p, link in runners:
                            if q := before(0, moves, p):
                                heappush(queue, (t + len(moves), q, link))
                    continue
                skip = target // 2
                site = right[skip - 1]
                for j, (t, p) in enumerate(site.labels):
                    if q := before(site.x + dx, moves, p):
                        link = Link(skip, jump, u, j)
                        heappush(queue, (t + len(moves), q, link))
            kept = []
            while queue:
                t, p, link = heappop(queue)
                if spawn and not u:
                    if meet(START, p):
                        return t, link
                    continue
                if any(covers(q, p) for _, q, _ in kept):
                    continue
                kept.append((t, p, link))
                # After sixteen supported runs the relation is a product.
                # One more run before those cannot add a predecessor.
                if u and (q := before(0, loop, p)):
                    nxt = Link(link.skip, link.jump, link.runs + 1, link.label)
                    heappush(queue, (t + 1, q, nxt))
            runners = kept
        if spawn:
            return None
        # Hold onto all possible destinations of the next prepend.
        # Their costs must shift by exactly the same amount.
        price = kept[0][0] if kept else 0
        labels = tuple((t - price, p) for t, p, _ in kept)
        state = [Site(0, height, False, labels)]
        for s in right:
            if s.x + dx + min(gaps) <= 6:
                labels = tuple((t - price, p) for t, p in s.labels)
                state.append(Site(s.x + dx, s.height, s.goal, labels))
        return price, tuple(state), tuple(link for _, _, link in kept)

    states = [(Site(0, h, True, ((0, goal),)),) for h in heights]
    ids = {s: i for i, s in enumerate(states)}
    initial = {h: i for i, h in enumerate(heights)}
    table = []
    start = []
    for state in states:
        start.append({d: extend(state, d, 0, True) for d in gaps})
        transitions = {}
        for d, h in product(gaps, heights):
            t, q, links = extend(state, d, h, False)
            if q not in ids:
                if len(states) >= limit:
                    raise ArithmeticError("suffix table limit reached")
                ids[q] = len(states)
                states.append(q)
            transitions[d, h] = (t, ids[q], links)
        table.append(transitions)
    return Machine(initial, table, start)


@dataclass
class Machine:
    initial: dict
    table: list
    start: list

    def solve(self, stones):
        Row(stones)
        n = len(stones) - 1
        if not n:
            return 0, ()
        state = self.initial[stones[n][1]]
        steps = [None] * n
        ticks = 0
        for i in range(n - 1, 0, -1):
            x, h = stones[i]
            d, state, links = self.table[state][stones[i + 1][0] - x, h]
            ticks += d
            steps[i] = links
        first = self.start[state][stones[1][0]]
        if not first:
            return None
        d, link = first
        ticks += d
        path = []
        i = 0
        while i < n:
            path.append(Leg(i, i + link.skip, link.jump, link.runs))
            i += link.skip
            if i < n:
                link = steps[i][link.label]
        return ticks, tuple(path)

    def prices(self):
        """Merge states with identical times for every prefix up to a constant."""
        if any(None in options.values() for options in self.start):
            raise ValueError("need a feasible start for every final gap and state")
        # Normalize with the time of one particular opening gap. Move
        # its effect onto the incoming edges, including the initial one.
        potential = [next(iter(starts.values()))[0] for starts in self.start]
        group = [0] * len(self.table)
        while True:
            ids = {}
            new = []
            for i, edges in enumerate(self.table):
                ends = tuple(t - potential[i] for t, _ in self.start[i].values())
                moves = tuple(
                    (dt + potential[j] - potential[i], group[j])
                    for dt, j, _ in edges.values()
                )
                new.append(ids.setdefault((ends, moves), len(ids)))
            if group == new:
                break
            group = new
        start = []
        table = []
        for ends, moves in ids:
            start.append(dict(zip(self.start[0], ends, strict=True)))
            table.append(dict(zip(self.table[0], moves, strict=True)))
        initial = {h: (potential[i], group[i]) for h, i in self.initial.items()}
        return Prices(initial, table, start)


@dataclass
class Prices:
    initial: dict
    table: list
    start: list

    def time(self, stones):
        Row(stones)
        if len(stones) == 1:
            return 0
        ticks, state = self.initial[stones[-1][1]]
        for i in range(len(stones) - 2, 0, -1):
            x, h = stones[i]
            cost, state = self.table[state][stones[i + 1][0] - x, h]
            ticks += cost
        return ticks + self.start[state][stones[1][0]]
