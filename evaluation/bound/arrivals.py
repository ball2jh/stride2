"""Compose jumps through finite sets of horizontal points at landing ticks.

This experiment fixes one full-strength air direction per leg. Launch is
a disc, or optionally just its rim. No collision, rounding, speed resets or
ground checks. Coordinates and velocities are complex numbers. See FINDINGS.md.
"""

from cmath import phase, rect
from dataclasses import dataclass
from math import acos, ceil, floor, pi, sqrt, tau

from bends import Leg


@dataclass(frozen=True)
class Jump:
    carry: float
    drag: float
    launch: float
    air: float
    exit: float

    @classmethod
    def from_ticks(cls, ticks):
        leg = Leg.from_ticks(ticks)
        air = sum(leg.here[1:])
        if not air:
            raise ValueError("a jump needs a launch and at least one effective air push")
        return cls(
            float(leg.carry),
            float(leg.drag),
            float(leg.here[0]),
            float(air),
            float(sum(leg.following)),
        )

    def sectors(self, radius, epsilon):
        """At most epsilon fractional extra push on the NEXT launch."""
        q = self.exit / radius
        return max(1, ceil(pi * sqrt(q * (1 + q) / (epsilon * (2 + epsilon)))))


@dataclass(eq=False)
class Arrival:
    point: complex
    speed: complex
    parent: "Arrival | None" = None
    launch: complex = 0j
    air: complex = 0j

    def path(self):
        result = []
        node = self
        while node is not None:
            result.append(node)
            node = node.parent
        return result[::-1]


def arc(want, air, radius, rim):
    """Directions f such that |want - air f| is at most radius (or equal)."""
    d = abs(want)
    if d > radius + air or air > d + radius or (rim and radius > d + air):
        return
    if d + air <= radius and (not rim or d == 0):
        yield -pi, pi
        return
    angle = phase(want)
    cosine = (d * d + air * air - radius * radius) / (2 * d * air)
    half = acos(max(-1, min(1, cosine)))
    if rim:
        yield angle - half, angle - half
        yield angle + half, angle + half
    else:
        yield angle - half, angle + half


def cross(jump, parents, target, sectors, rim=False):
    """All parents share a point. Keep both extremes of each occupied sector."""
    if sectors < 1:
        raise ValueError("need at least one sector")
    width = tau / sectors
    chord = (target - parents[0].point) / jump.carry
    ends = {}
    for parent in parents:
        for lo, hi in arc(chord - parent.speed, jump.air, jump.launch, rim):
            for i in range(floor(lo / width), floor(hi / width) + 1):
                # Compare angles relative to the sector across the wrap.
                left = max(0, lo - i * width)
                right = min(width, hi - i * width)
                key = i % sectors
                if key not in ends:
                    ends[key] = [(left, parent), (right, parent)]
                else:
                    pair = ends[key]
                    if left < pair[0][0]:
                        pair[0] = left, parent
                    if right > pair[1][0]:
                        pair[1] = right, parent
    for i, pair in ends.items():
        for offset, parent in dict.fromkeys(pair):
            f = rect(1, i * width + offset)
            push = chord - parent.speed - jump.air * f
            yield Arrival(target, jump.drag * chord + jump.exit * f, parent, push, f)


def compose(start, stages, sectors, rim=False):
    """Yield the reachable representatives by point after each stage.

    A stage pairs a Jump with a list of points. The disc guarantee compares
    against a smaller radius on each launch after the first. For rim-only
    jumps this is a heuristic. Every survivor has a concrete predecessor.
    """
    layer = {start.point: [start]}
    for jump, points in stages:
        following = {}
        for point in points:
            arrivals = [
                a for group in layer.values() for a in cross(jump, group, point, sectors, rim)
            ]
            if arrivals:
                following[point] = arrivals
        yield following
        if not following:
            return
        layer = following


def cover(centers, epsilon):
    """Cover a cluster of pairs of unit discs. Return indices of actual prefixes.

    Translate and scale (p + v, -k p) so both next push radii equal one
    and each set of centers lies within 1/4 of its own origin. Increasing
    both radii to 1 + epsilon then covers the original union of products.
    As with the circle sweep, this uses floats, not certified rounding.
    """
    if epsilon <= 0:
        raise ValueError("need a positive tolerance")
    n = ceil(2 * pi / sqrt(3 * epsilon))
    probes = [rect(0.5, tau * i / n) for i in range(n)]
    nearest = {}
    for i, (a, b) in enumerate(centers):
        if max(abs(a), abs(b)) > 0.25:
            raise ValueError("need a cluster of radius 1/4")
        distances = [abs(second - b) for second in probes]
        for j, first in enumerate(probes):
            band = floor(4 * abs(first - a) ** 2 / epsilon)
            for k, distance in enumerate(distances):
                key = j, band, k
                if key not in nearest or distance < nearest[key][0]:
                    nearest[key] = distance, i
    return {i for _, i in nearest.values()}
