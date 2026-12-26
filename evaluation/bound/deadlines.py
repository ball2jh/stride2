"""Optimize Row schedules with a deadline table and local corrections.

Use exact rationals throughout. gmpy2 is optional for longer courses.
See FINDINGS.md for why merging can be safe even with holes in the hull.
"""

from bisect import bisect_right
from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import product
from math import inf

from schedules import Leg, Row, grow, hull, pull, turn, window

try:
    from gmpy2 import mpq as Q
except ImportError:
    from fractions import Fraction as Q

START = [(Q(0), Q(0))]


def meet(p, q):
    """Closed convex polygons, including points and segments."""
    if not p or not q:
        return False
    # Clipping a line can repeat an endpoint. Count axes even if
    # the vertex list looks long enough for a full polygon.
    for a, b in zip(zip(*p), zip(*q)):
        if max(a) < min(b) or max(b) < min(a):
            return False
    for poly, other in ((p, q), (q, p)):
        a = poly[-1]
        for b in poly:
            if all(turn(a, b, x) < 0 for x in other):
                return False
            a = b
    return True


def outer(poly):
    """Enclose each vertex in a lattice cell. Already snapped axes stay put."""

    def ends(x):
        scale = 100000
        lo, rem = divmod(x * scale, 1)
        yield Q(lo, scale)
        if rem:
            yield Q(lo + 1, scale)

    return hull(c for x, v in poly for c in product(ends(x), ends(v)))


def outside(poly, a, b):
    """Clip to the closed right side of a directed edge."""
    kept = []
    x = poly[-1]
    d = turn(a, b, x)
    for y in poly:
        e = turn(a, b, y)
        if d < 0 < e or e < 0 < d:
            kept.append(tuple(r + (s - r) * d / (d - e) for r, s in zip(x, y)))
        if e <= 0:
            kept.append(y)
        x, d = y, e
    return hull(kept)


def compress(p, pieces):
    """One piece per face of a slightly enlarged rejected prefix."""
    # Keep tighter shapes while their total size is linear in p.
    limit = len(p) + 4
    if len(pieces) <= limit and sum(map(len, pieces)) <= 16 * limit:
        return pieces
    # All pieces are compact and disjoint from p, so a positive
    # separation exists. A square also handles point and line prefixes.
    delta = Q(1, 100000)
    while True:
        hole = hull(
            (x + i, v + j) for x, v in p for i, j in product((-delta, delta), repeat=2)
        )
        if all(not meet(hole, q) for q in pieces):
            break
        delta /= 2
    x, v = zip(*(point for q in pieces for point in q))
    envelope = hull(product((min(x), max(x)), (min(v), max(v))))
    return [
        q for a, b in zip(hole, hole[1:] + hole[:1]) if (q := outside(envelope, a, b))
    ]


@dataclass(frozen=True)
class Edge:
    target: int
    moves: tuple
    leg: Leg | None

    def arrive(self, p):
        for move in self.moves:
            p = grow(p, move)
            if not p:
                break
        return p

    def before(self, q, box):
        for move in reversed(self.moves):
            q = pull(q, move)
            if not q:
                return []
        x, y, speed = box
        return window(window(q, x, y), -speed, speed, 1)


def graph(row, stop=None):
    # Even nodes are just before landing, odd nodes just before a run.
    # Charge the last move before leaving to the flight. That move alone
    # can end past the edge. At spawn the change to running costs zero.
    def edge(v, moves, leg=None):
        return Edge(
            v,
            tuple(tuple(Q(x) if -inf < x < inf else x for x in m) for m in moves),
            leg,
        )

    if stop is None:
        stop = len(row.stones) - 1
    out = [[] for _ in range(2 * stop + 1)]
    for u, edges in enumerate(out[:-1]):
        i, running = divmod(u, 2)
        first = row.run if running else row.air if i else None
        for leg in row.departures(i):
            if leg.end > stop:
                break
            if not first and not leg.jump:
                continue
            setup = [(*first, *row.departure_gate(leg))] if first else []
            edges.append(edge(2 * leg.end, setup + row.flight(leg), leg))
        stay = [(*first, *row.over(i))] if first else []
        edges.append(edge(2 * i + 1, stay))
    return out


def price(u, edges, box, curves):
    """At each change of deadline, a cover of every arrival that can finish."""
    pending = {}
    queue = []

    def offer(e, t, p):
        q = e.before(p, box)
        if q:
            t += len(e.moves)
            if t not in pending:
                pending[t] = []
                heappush(queue, t)
            pending[t].extend(q)

    loop = None
    for e in edges:
        if e.target == u:
            loop = e
        else:
            for t, p in curves[e.target]:
                offer(e, t, p)

    last = []
    while queue:
        t = heappop(queue)
        p = outer(hull(last + pending.pop(t)))
        if p == last:
            continue
        curves[u].append((t, p))
        if loop:
            offer(loop, t, p)
        last = p


@dataclass
class Work:
    prices: int = 0
    widest: int = 0
    visits: int = 0
    repairs: int = 0
    pieces: int = 0


class Deadlines:
    def __init__(self, stones, *, entry=0, arrivals=START, stop=None):
        # An interior section starts and ends just before landing.
        # Retain the original stone indices and landing conventions.
        row = Row(stones, exact=True)
        stop = len(stones) - 1 if stop is None else stop
        if not 0 <= entry <= stop < len(stones):
            raise ValueError("invalid section")
        self.root = 2 * entry
        self.arrivals = arrivals
        self.edges = graph(row, stop)
        self.box = [
            (*map(Q, row.over(u // 2)), Q(row.speed)) for u in range(len(self.edges))
        ]
        self.curves = [[] for _ in self.edges]
        x, y, speed = self.box[-1]
        self.curves[-1] = [(0, hull(product((x, y), (-speed, speed))))]
        for u in reversed(range(self.root, len(self.edges) - 1)):
            price(u, self.edges[u], self.box[u], self.curves)
        self.work = Work(sum(map(len, self.curves)), max(map(len, self.curves)))
        self.repairs = {}

    def options(self, u, t, p):
        # The table orders alternatives. Only an enclosing set can rule
        # one out. The prefix itself is never rounded or interpolated.
        choices = []
        reasons = []
        for e in self.edges[u]:
            v = e.target
            left = t - len(e.moves)
            curve = self.curves[v]
            if not curve or curve[0][0] > left:
                continue
            q = e.arrive(p)
            k = bisect_right(curve, left, key=lambda item: item[0])
            bound = curve[k - 1][1]
            if not meet(q, bound):
                reasons.append((e, [bound]))
                continue
            first = next(d for d, region in curve if meet(q, region))
            choices.append((first + len(e.moves), -v, e, left, q, bound))
        for _, _, e, left, q, bound in sorted(choices, key=lambda x: x[:2]):
            key = e.target, left
            cover = self.repairs.get(key, [bound])
            if any(meet(q, region) for region in cover):
                yield e, left, q
                # Only a failed child resumes us. Another branch could
                # replace its cover later, so save the one we just used.
                cover = self.repairs[key]
            reasons.append((e, cover))
        self.repair(u, t, p, reasons)

    def repair(self, u, t, p, reasons):
        # Each outgoing edge has just failed from all of p. Pull its
        # current cover back, keeping that fact true across every merge.
        pieces = []
        for e, cover in reasons:
            for part in cover:
                q = e.before(part, self.box[u])
                if not q:
                    continue
                assert not meet(p, q)
                expanded = outer(q)
                if not meet(p, expanded):
                    q = expanded
                for i, other in enumerate(pieces):
                    joined = hull(q + other)
                    if not meet(p, joined):
                        pieces[i] = joined
                        break
                else:
                    pieces.append(q)
        pieces = compress(p, pieces)
        self.repairs[u, t] = pieces
        self.work.repairs += 1
        self.work.pieces = max(self.work.pieces, len(pieces))

    def try_time(self, ticks):
        """Return a schedule meeting a given deadline, or None if none can."""
        if ticks < 0:
            return None
        # An explicit stack allows a route longer than Python's call stack.
        path = []

        def visit(u, t, p, runs):
            self.work.visits += 1
            return u, t, runs, self.options(u, t, p)

        stack = [visit(self.root, ticks, self.arrivals, 0)]
        while stack:
            u, t, runs, choices = stack[-1]
            if u == len(self.edges) - 1:
                return ticks - t, tuple(e for e in path if e)
            for e, left, q in choices:
                if e.leg:
                    path.append(Leg(e.leg.start, e.leg.end, e.leg.jump, runs))
                else:
                    path.append(None)
                stack.append(visit(e.target, left, q, 0 if e.leg else runs + 1))
                break
            else:
                stack.pop()
                if path:
                    path.pop()
        return None

    def lower(self):
        return next(
            (t for t, p in self.curves[self.root] if meet(self.arrivals, p)), None
        )

    def solve(self):
        """Find a minimum schedule. All bounds apply only to Row."""
        first = self.lower()
        if first is None:
            return None
        # Sixteen supported runs and one last run suffice (test_schedules).
        # Every flight advances by at least one stone.
        for t in range(first, 31 * (len(self.edges) // 2) + 1):
            result = self.try_time(t)
            if result:
                return result
        return None
