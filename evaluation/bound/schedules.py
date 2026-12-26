"""Choose contacts and run-ups together in a one-axis model. See FINDINGS.md.

Each label is one actual suffix and the polygon of states that can use
it. Work backwards. A cheaper suffix covering this polygon can replace
it for every possible approach. No interpolation between schedules.
"""

from dataclasses import dataclass
from fractions import Fraction
from heapq import heappop, heappush
from itertools import count, pairwise
from math import inf

from contacts import falls


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def hull(points):
    """Counterclockwise, including the point and segment cases."""

    def chain(points):
        out = []
        for p in points:
            while len(out) >= 2 and turn(out[-2], out[-1], p) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]

    pts = sorted(set(points))
    return pts if len(pts) < 3 else chain(pts) + chain(reversed(pts))


def clip(poly, axis, limit, sign):
    out = []
    a = poly[-1]
    d = sign * (a[axis] - limit)
    for b in poly:
        e = sign * (b[axis] - limit)
        if d < 0 < e or e < 0 < d:
            j = 1 - axis
            p = a[j] + (b[j] - a[j]) * d / (d - e)
            out.append((p, limit) if axis else (limit, p))
        if e >= 0:
            out.append(b)
        a, d = b, e
    return out


def window(poly, lo, hi, axis=0):
    if poly and lo != -inf:
        poly = clip(poly, axis, lo, 1)
    if poly and hi != inf:
        poly = clip(poly, axis, hi, -1)
    return poly


def grow(poly, move):
    k, r, lo, hi = move
    return window(hull((x + u, k * u) for x, v in poly for u in (v - r, v + r)), lo, hi)


def pull(poly, move):
    k, r, lo, hi = move
    # The gate concerns the END of the tick. The outgoing speed pins
    # the displacement, leaving just an interval of incoming speeds.
    return hull(
        (x - u, w)
        for x, v in window(poly, lo, hi)
        for u in (v / k,)
        for w in (u - r, u + r)
    )


class Region:
    def __init__(self, poly):
        self.poly = poly
        x, v = zip(*poly)
        self.bounds = (max(x), -min(x), max(v), -min(v))

    def covers(self, other, eps):
        if any(a + eps < b for a, b in zip(self.bounds, other.bounds)):
            return False
        if len(self.poly) == 1:
            return True
        a = self.poly[-1]
        for b in self.poly:
            if any(turn(a, b, q) < -eps for q in other.poly):
                return False
            a = b
        return True


@dataclass(frozen=True)
class Leg:
    start: int
    end: int
    jump: bool
    runs: int = 0


class Row:
    """An open row of stone centers (distance, height), heights 0 or 1."""

    def __init__(self, stones, exact=False):
        if (
            not stones
            or stones[0] != (0, 0)
            or any(type(x) is not int or y not in (0, 1) for x, y in stones)
        ):
            raise ValueError("use integer centers starting at (0,0) and heights 0 or 1")
        if any(b - a < 2 for (a, _), (b, _) in pairwise(stones)):
            raise ValueError("leave at least one empty column between stones")
        self.stones = stones
        num = Fraction if exact else float
        self.eps = 0 if exact else 1e-12
        self.rim = num(".76")
        self.clear = num(".84")
        self.speed = num(".33")
        self.air = (num(".91"), num(".026"))
        self.run = (num(".546"), num(".13"))
        self.jump = (num(".546"), num(".3274"))

    def over(self, i):
        x = self.stones[i][0]
        return (x - self.rim, x + self.rim)

    def departures(self, i):
        x, y = self.stones[i]
        for j in range(i + 1, len(self.stones)):
            b, h = self.stones[j]
            if b - x > 6:
                break
            yield Leg(i, j, True)
            if h < y and j == i + 1:
                yield Leg(i, j, False)

    def flight(self, leg):
        i, j = leg.start, leg.end
        _, y = self.stones[i]
        _, h = self.stones[j]
        times = falls(leg.jump, 0)
        n = times[h - y]
        gates = [(-inf, inf)] * n
        # The launch must have cleared the next higher face vertically
        # before crossing its near edge. On descent miss any higher stone.
        for a, z in self.stones[i + 1 : j + 1]:
            if z > y:
                gates[1] = (-inf, a - self.clear)
                break
        for a, z in self.stones[i + 1 : j]:
            if z > h:
                gates[times[z - y] - 2] = (a + self.clear, inf)
        gates[-2] = gates[-1] = self.over(j)
        if j + 1 < len(self.stones):
            gates.pop()  # Charge the landing move to the next departure.
        first = self.jump if leg.jump else self.run
        return [(*(self.air if k else first), *gate) for k, gate in enumerate(gates)]

    def departure_gate(self, leg):
        x, _ = self.stones[leg.start]
        return (-inf, inf) if leg.jump else (x + self.clear, inf)

    def moves(self, leg):
        setup = [self.air] * bool(leg.start) + [self.run] * leg.runs
        for k, move in enumerate(setup):
            gate = (
                self.over(leg.start) if k + 1 < len(setup) else self.departure_gate(leg)
            )
            yield (*move, *gate)
        yield from self.flight(leg)

    def solve(self, max_runs=None):
        """Return a fastest schedule and counts of surviving suffixes per stone.

        The optional smaller cap is for comparisons. With it, a runner
        already committed to more steps cannot replace one needing fewer.
        """
        n = len(self.stones)
        labels = [[] for _ in self.stones]
        end = [(x, v) for x in self.over(n - 1) for v in (-self.speed, self.speed)]
        labels[-1] = [(0, Region(hull(end)), ())]
        for i in reversed(range(n - 1)):
            labels[i] = self.suffixes(i, labels, max_runs)
        best = None
        if labels[0]:
            ticks, _, path = labels[0][0]
            best = ticks, path
        return best, list(map(len, labels))

    def suffixes(self, i, labels, max_runs):
        serial = count()
        queue = []
        kept = []
        # Sixteen supported steps can reproduce every longer run.
        # Keep one more for the final move off the edge.
        limit = 17 if max_runs is None else max_runs

        def offer(t, running, p, leg, tail):
            if not p:
                return
            if not i and not running:
                if not Region(p).covers(Region([(0, 0)]), self.eps):
                    return
            elif not running or leg.runs:
                p = window(window(p, *self.over(i)), -self.speed, self.speed, 1)
            if p:
                heappush(queue, (t, next(serial), running, Region(p), leg, tail))

        for leg in self.departures(i):
            flight = self.flight(leg)
            for t, region, tail in labels[leg.end]:
                p = region.poly
                for move in reversed(flight):
                    p = pull(p, move)
                    if not p:
                        break
                if p:
                    offer(t + len(flight), True, p, leg, tail)

        runners = []
        while queue:
            t, _, running, region, leg, tail = heappop(queue)
            if not running:
                if not any(q.covers(region, self.eps) for _, q, _ in kept):
                    kept.append((t, region, (leg,) + tail))
                    if not i:
                        break
                continue

            # Before the first run backwards the player can be past
            # the edge. All subsequent runs start over the stone.
            if leg.runs:
                if any(
                    (max_runs is None or d <= leg.runs) and q.covers(region, self.eps)
                    for d, q in runners
                ):
                    continue
                runners.append((leg.runs, region))
            gate = self.over(i) if leg.runs else self.departure_gate(leg)
            if i:
                offer(t + 1, False, pull(region.poly, (*self.air, *gate)), leg, tail)
            elif leg.runs or leg.jump:
                offer(t, False, region.poly, leg, tail)
            if leg.runs < limit:
                prior = Leg(i, leg.end, leg.jump, leg.runs + 1)
                offer(t + 1, True, pull(region.poly, (*self.run, *gate)), prior, tail)
        return kept
