"""Free horizontal flight through points at prescribed ticks. See FINDINGS.md.

Use separate.py's (drag, radius) units, fixing the drag of each tick in
advance. Controls are fractions of the tick's radius. All calculations
are rational. Apply the same linear maps on both axes.
"""

from dataclasses import dataclass
from fractions import Fraction

from separate import UNIT


def dot(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


@dataclass(frozen=True)
class Leg:
    carry: Fraction
    drag: Fraction
    here: tuple
    following: tuple

    @classmethod
    def from_ticks(cls, ticks):
        """Split each push between the bends here and at the next point."""
        if not ticks:
            raise ValueError("a leg needs at least one tick")
        carry, drag = 0, 1
        terms = []
        for k, radius in reversed(ticks):
            if k < 0 or radius <= 0:
                raise ValueError("need nonnegative drag and positive radius")
            k, r = Fraction(k, 1000), Fraction(radius, UNIT)
            carry, drag = 1 + k * carry, k * drag
            terms.append((carry * r, drag * r))
        terms.reverse()
        here = tuple(a / carry for a, b in terms)
        following = tuple(b - drag * a / carry for a, b in terms)
        return cls(carry, drag, here, following)

    def isolate(self):
        """Produce one unit here, with no contribution to the following bend."""
        signs = [1] * len(self.here)
        excess = sum(self.following)
        for j in reversed(range(len(signs))):
            if not excess:
                break
            weight = self.following[j]
            if weight:
                change = min(2, excess / weight)
                signs[j] -= change
                excess -= change * weight
        gain = dot(signs, self.here)
        return tuple(s / gain for s in signs)

    def adjust(self, incoming, outgoing):
        """Change the normalized residual speeds, keeping both places fixed.

        incoming is the actual change in speed at entry. outgoing is the
        desired change at exit divided by sum(following), or zero if that
        sum vanishes. Return deltas to the controls, on one axis.
        """
        correction = incoming + sum(self.here) * outgoing
        return tuple(outgoing - s * correction for s in self.isolate())


def bends(legs, positions, speed=0):
    """One axis. Include the start in positions."""
    result = []
    for leg, start, end in zip(legs, positions[:-1], positions[1:], strict=True):
        chord = (end - start) / leg.carry
        result.append(chord - speed)
        speed = leg.drag * chord
    return result


def radii(legs):
    previous = 0
    for leg in legs:
        yield previous + sum(leg.here)
        previous = sum(leg.following)


def choose(legs, start, speed, choices):
    """Minimize peak single-bend demand over finite 2D point sets.

    Return squared lower bound on required strength and a path attaining
    that bound on individual bends. Keep one predecessor per pair.
    """
    costs = {(None, start): 0}
    parents = []
    for i, (leg, radius, points) in enumerate(zip(legs, radii(legs), choices, strict=True)):
        best = {}
        parent = {}
        for (a, b), cost in costs.items():
            v = (
                speed
                if i == 0
                else tuple(
                    (y - x) * legs[i - 1].drag / legs[i - 1].carry
                    for x, y in zip(a, b, strict=True)
                )
            )
            for c in points:
                z = [(y - x) / leg.carry - u for x, y, u in zip(b, c, v, strict=True)]
                score = max(cost, dot(z, z) / radius**2)
                if (b, c) not in best or score < best[b, c]:
                    best[b, c] = score
                    parent[b, c] = a
        parents.append(parent)
        costs = best
    key = min(costs, key=costs.get)
    score = costs[key]
    path = [key[1]]
    for parent in reversed(parents):
        path.append(key[0])
        key = parent[key], key[0]
    return score, path[::-1]


def stitch(legs, targets, width, solve):
    """Join local solutions on one axis. solve(lo, hi) meets bends [lo, hi)
    and returns controls indexed by leg, including lo-1 when lo > 0.
    Use the same windows and joint disc solutions for the other axis.
    """
    if width < 1 or len(legs) != len(targets):
        raise ValueError("need positive width and one target per leg")
    totals = [[0] * len(leg.here) for leg in legs]
    for start in range(1 - width, len(legs)):
        stop = start + width
        window = solve(max(start, 0), min(stop, len(legs)))
        # Retain a leg only when BOTH bends are in the untrimmed window.
        for i in range(max(start, 0), min(stop - 1, len(legs))):
            totals[i] = [x + y for x, y in zip(totals[i], window[i], strict=True)]
    result = []
    previous = 0
    for leg, target, total in zip(legs, targets, totals, strict=True):
        missing = width * target - previous - dot(leg.here, total)
        previous = dot(leg.following, total)
        result.append(
            tuple((x + missing * s) / width for x, s in zip(total, leg.isolate(), strict=True))
        )
    return result
