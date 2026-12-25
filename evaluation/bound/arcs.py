"""Exact sets in the one-air-heading model of arrivals.py, evaluated in floats.

Every leg uses the same jump. A launch length may range from inner to
jump.launch. With inner equal to jump.launch this can take exponential
space. The arc count bounds in FINDINGS.md are for real arithmetic.
"""

from bisect import bisect_right
from cmath import phase, rect
from itertools import pairwise
from math import acos, pi, tau

from arrivals import Arrival

FULL = (0.0, tau)
TOL = 1e-12


def merge(arcs):
    """Closed intervals, cutting the circle at angle zero."""
    result = []
    for a, b in sorted(arcs):
        if result and a <= result[-1][1] + TOL:
            result[-1] = result[-1][0], max(b, result[-1][1])
        else:
            result.append((a, b))
    return result


def headings(w, q, inner, outer, domain=FULL):
    """Angles in domain with inner <= |w - q exp(i angle)| <= outer."""
    d = abs(w)
    if abs(d - q) > outer + TOL or d + q < inner - TOL:
        return
    if not d * q:
        yield domain
        return

    def angle(r):
        cosine = (d * d + q * q - r * r) / (2 * d * q)
        return acos(max(-1, min(1, cosine)))

    lo, hi = angle(inner), angle(outer)
    start, end = domain
    center = phase(w) % tau
    for c in (center - tau, center, center + tau):
        for left, right in ((c - hi, c - lo), (c + lo, c + hi)):
            a, b = max(start, left), min(end, right)
            if a <= b + TOL:
                yield min(a, end), max(b, start)


def project(bend, q, h, inner, outer, domain):
    """Project inner <= |bend - q e - h f| <= outer from one arc e onto f."""
    # At a boundary the length attains a threshold at an extremum over e.
    # This happens at an endpoint, or with e parallel to bend - h f.
    cuts = {0.0, tau}
    for r in {inner, outer}:
        for a in domain:
            for t, _ in headings(bend - rect(q, a), h, r, r):
                cuts.add(t)
        for radius in (abs(r - q), r + q):
            for t, _ in headings(bend, h, radius, radius):
                cuts.add(t)

    def fits(t):
        return any(headings(bend - rect(h, t), q, inner, outer, domain))

    # Test the cuts themselves too. A tangent can leave an isolated point.
    cuts = sorted(cuts)
    for a, b in pairwise(cuts):
        if fits((a + b) / 2):
            yield a, b
        elif fits(a):
            yield a, a
    if fits(tau):
        yield tau, tau


def disc(bend, q, h, r, arcs):
    """Use the two shared points in ARCS.md. Input arcs must be merged."""
    # Split both halves at transitions between empty, partial and full
    # coverage, and at stationary endpoints where bend - h f = (q ± r) e.
    cuts = {phase(bend) % tau, (phase(bend) + pi) % tau}
    for radius in (r - h, r + h):
        cuts.update(a for a, _ in headings(bend, q, radius, radius))
    for sign in (-1, 1):
        cuts.update(a for a, _ in headings(sign * bend, r + sign * q, h, h))

    # On each piece both endpoints are monotone. Its first and last
    # available headings therefore supply its full contribution.
    choices = {arcs[0][0], arcs[-1][1]}
    for t in cuts:
        i = bisect_right(arcs, (t, tau))
        if i:
            choices.add(min(t, arcs[i - 1][1]))
        if i < len(arcs):
            choices.add(arcs[i][0])
    for t in choices:
        yield from headings(bend - rect(q, t), h, 0, r)


def advance(jump, layer, targets, inner=0.0):
    """Map each directed edge to all its reachable air angles."""
    result = {}
    for (prev, point), arcs in layer.items():
        base = jump.drag * (point - prev) / jump.carry
        for target in targets:
            bend = (target - point) / jump.carry - base
            q, h, r = jump.exit, jump.air, jump.launch
            if not inner and r * r >= h * h + q * q:
                pieces = disc(bend, q, h, r, arcs)
            else:
                pieces = (arc for domain in arcs for arc in project(bend, q, h, inner, r, domain))
            for arc in pieces:
                result.setdefault((point, target), []).append(arc)
    return {edge: merge(arcs) for edge, arcs in result.items()}


def solve(jump, stages, inner=0.0):
    """From rest at zero. Retain layers for reconstruction."""
    if not 0 <= inner <= jump.launch:
        raise ValueError("empty or negative launch range")
    layers = []
    for points in stages:
        if layers:
            layer = advance(jump, layers[-1], points, inner)
        else:
            layer = {}
            for p in points:
                arcs = merge(headings(p / jump.carry, jump.air, inner, jump.launch))
                if arcs:
                    layer[0j, p] = arcs
        layers.append(layer)
        if not layer:
            break
    return layers


def trace(jump, layers, edge, angle, inner=0.0):
    """Recover a prefix lazily, even for an interior point of a merged arc."""
    if not any(a <= angle <= b for a, b in layers[-1][edge]):
        raise ValueError("angle outside the final set")
    path = []
    for i in reversed(range(len(layers))):
        start, end = edge
        air = rect(1, angle)
        d = (end - start) / jump.carry
        path.append((end, d, air))
        if i:
            need = d - jump.air * air
            for (p, s), arcs in layers[i - 1].items():
                if s != start:
                    continue
                w = need - jump.drag * (s - p) / jump.carry
                # Stay away from tangencies when there is room.
                choices = (
                    (a + b) / 2
                    for arc in arcs
                    for a, b in headings(w, jump.exit, inner, jump.launch, arc)
                )
                angle = next(choices, None)
                if angle is not None:
                    edge = p, s
                    break
            else:
                raise ArithmeticError("lost predecessor at a numerical boundary")
    parent = Arrival(0j, 0j)
    for end, d, air in reversed(path):
        launch = d - parent.speed - jump.air * air
        parent = Arrival(end, jump.drag * d + jump.exit * air, parent, launch, air)
    return parent
