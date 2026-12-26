"""Commit exact Row controls while the terrain ahead is still unknown.

A schedule shared by all surviving prefixes can be fixed. Its controls
usually cannot. Work back from the vertices of its final polygon to
find the latest tick whose exact state can also be fixed. See FINDINGS.md.
"""

from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush
from itertools import count
from math import inf

from deadlines import START, Q, outside
from schedules import Leg, Region, Row, grow, hull, pull, window
from transducer import local


def advance(poly, move):
    """Forward hull in boundary order. See 'How much speed can a landing preserve?'"""
    if len(poly) < 3:
        return grow(poly, move)
    k, r, lo, hi = move
    out = []
    for i, (x, v) in enumerate(poly):
        a = poly[i - 1][0]
        b = poly[(i + 1) % len(poly)][0]
        if a == x == b:
            return grow(poly, move)
        # Outward pushes on the two monotone chains. The old vertical
        # edges become parallel to the push segment.
        if a > x < b:
            out.append((x + v + r, k * (v + r)))
        if a < x or x < b:
            out.append((x + v - r, k * (v - r)))
        if b < x or a > x == b:
            out.append((x + v + r, k * (v + r)))
    return window(out, lo, hi)


def trace(p, moves):
    for m in moves:
        p = advance(p, m)
        if not p:
            return []
    return hull(p)


def intersect(p, q):
    """Closed intersection, also for a point or a segment."""
    if not p or not q:
        return []
    if len(q) < 3:
        for i, axis in enumerate(zip(*q)):
            p = window(p, min(axis), max(axis), i)
    for a, b in zip(q, q[1:] + q[:1]):
        if not p:
            break
        p = outside(p, b, a)
    return p


def latest(poses, moves):
    """Find the last pose that can reproduce the entire final polygon."""
    ends = [[point] for point in hull(poses[-1])]
    for i in reversed(range(len(poses))):
        common = poses[i]
        for region in ends:
            common = intersect(common, region)
            if not common:
                break
        if common:
            return i, common[0]
        if i:
            ends = [pull(region, moves[i - 1]) for region in ends]
    raise AssertionError("the original state must work")


def recover(poses, moves, point):
    """Realize an exact endpoint. Final speed determines the last displacement."""
    pushes = []
    x, v = point
    for p, (k, r, _, _) in zip(reversed(poses), reversed(moves), strict=True):
        u = v / k
        x -= u
        q = window(window(p, x, x), u - r, u + r, 1)
        v = q[0][1]
        pushes.append(u - v)
    return pushes[::-1]


class Pilot:
    """A fixed start with a tail whose signed pushes may still need to change."""

    def __init__(self):
        self.state = START[0]
        self.pending = []

    def fix(self, moves, final=False):
        self.pending.extend(moves)
        p = [[self.state]]
        for move in self.pending:
            p.append(advance(p[-1], move))
            if not p[-1]:
                raise ValueError("infeasible schedule")
        n, end = (len(self.pending), p[-1][0]) if final else latest(p, self.pending)
        ready = self.pending[:n]
        result = recover(p[:n], ready, end)
        self.pending = self.pending[n:]
        self.state = end
        return result


@dataclass
class Arrival:
    time: int
    region: Region
    # A running label refers to the arrival before that run-up.
    path: tuple[Leg, ...] | Arrival


def prune(offers, loop=()):
    """Keep real histories. Every discarded one can be replaced point for point."""
    order = count()
    queue = []

    def add(t, p, h):
        if p:
            heappush(queue, (t, next(order), Region(p), h))

    for item in offers:
        add(*item)
    kept = []
    while queue:
        t, _, region, h = heappop(queue)
        if any(prev.region.covers(region, 0) for prev in kept):
            continue
        kept.append(Arrival(t, region, h))
        # Sixteen supported runs can reproduce every longer run from
        # the same arrival. Containment therefore stops the loop.
        if loop:
            add(t + 1, trace(region.poly, loop), h)
    return kept


class Horizon:
    """Read (x, height) after spawn one stone at a time, with no goal in view."""

    def __init__(self):
        self.stones = [(0, 0)]
        self.live = {0: [Arrival(0, Region(START), ())]}
        self.runs = {}

    def extend(self, stone, *, goal=False):
        """Return the new shared legs. With goal=True, finish optimally instead."""
        x, y = stone
        if type(x) is not int or x - self.stones[-1][0] < 2 or y not in (0, 1):
            raise ValueError("expected another Row stone")
        j = len(self.stones)
        self.stones.append(stone)
        offers = []
        for i, batch in self.live.items():
            base = self.stones[i][0]
            if x - base > 6:
                continue
            points = tuple((a - base, b) for a, b in self.stones[i:])
            landing, running = local(points, not i, goal)
            if i not in self.runs:
                first = landing[-1][1]
                self.runs[i] = prune(
                    (
                        (p.time + len(first), trace(p.region.poly, first), p)
                        for p in batch
                    ),
                    running[-1][1],
                )
            for run, edges, labels in (
                (False, landing, batch),
                (True, running, self.runs[i]),
            ):
                for dest, moves, jump in edges:
                    if dest != 2 * (j - i):
                        continue
                    for item in labels:
                        poly = trace(item.region.poly, moves)
                        if not poly:
                            continue
                        prior = item.path if run else item
                        # The last step off the edge belongs to moves.
                        # At spawn the first step into running is free.
                        runs = item.time - prior.time + int(run and not i)
                        leg = Leg(i, j, jump, runs)
                        offers.append(
                            (
                                item.time + len(moves),
                                [(a + base - x, v) for a, v in poly],
                                prior.path + (leg,),
                            )
                        )
        if goal:
            return min(offers, key=lambda z: z[0])[2] if offers else None
        self.live[j] = prune(offers)
        # The next as yet unseen stone is at least two blocks farther.
        for i in list(self.live):
            if x - self.stones[i][0] > 4:
                del self.live[i]
                self.runs.pop(i, None)
        candidates = [a for batch in self.live.values() for a in batch]
        if not candidates:
            return None
        shared = candidates[0].path
        for candidate in candidates[1:]:
            for k, (a, b) in enumerate(zip(shared, candidate.path)):
                if a != b:
                    shared = shared[:k]
                    break
            else:
                shared = shared[: len(candidate.path)]
            if not shared:
                return ()
        for a in candidates:
            a.path = a.path[len(shared) :]
        return shared


def motion(stones, legs, final):
    """Convert a committed schedule to absolute moves including the right gates."""
    row = Row(stones if final else stones + [(stones[-1][0] + 10, 0)], exact=True)
    for leg in legs:
        for m in row.moves(leg):
            yield tuple(Q(a) if -inf < a < inf else a for a in m)
