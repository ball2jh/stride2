"""Exact reachability in a projection with alternating perpendicular walls.

Start at rest. Each leg has one infinite stop on its normal axis and a
required interval along the wall on the last tick. Early contact is fine.
A touch (including equality) zeros normal speed, with no other effect.
Normal and tangent swap at each leg. No other obstacles or memory.

A word lists rational (normal, tangent) fractions of the push radius at
each tick. Each normal component can independently take either sign.
The word list need not be convex. See FINDINGS.md for the reduction.
"""

from dataclasses import dataclass
from fractions import Fraction

from bends import Leg, dot


@dataclass(frozen=True)
class Wall:
    face: Fraction
    sign: int  # +1 caps position from above, -1 from below
    low: Fraction
    high: Fraction

    def __post_init__(self):
        if self.sign not in (-1, 1) or self.low > self.high:
            raise ValueError("invalid wall")


def flight(leg, word):
    """Normal reach, tangent displacement and tangent speed from rest."""
    if len(word) != len(leg.here) or any(n * n + t * t > 1 for n, t in word):
        raise ValueError("expected one push in the unit disc per tick")
    normal, tangent = zip(*word)
    h = dot(leg.here, tangent)
    return (
        leg.carry * dot(leg.here, normal),
        leg.carry * h,
        leg.drag * h + dot(leg.following, tangent),
    )


def path(start, stages):
    """Return (wall, word) choices, or None when no route fits.

    start is (first normal, first tangent). Each stage gives (ticks, walls,
    words), using separate.py units. The entire preceding window must be on
    the approach side of each next wall. Word normals point towards the wall.
    """
    stages = [(Leg.from_ticks(ticks), walls, words) for ticks, walls, words in stages]
    n, t = start
    origin = Wall(t, 1, n, n)
    best = {(origin, s): (s * n, None) for s in (-1, 1)}
    for i, (leg, walls, words) in enumerate(stages):
        look = stages[i + 1][0].carry if i + 1 < len(stages) else 0
        toward = ([(abs(n), t) for n, t in word] for word in words)
        moves = [(flight(leg, w), w) for w in toward]
        found = {}
        for wall in walls:
            for (prev, sign), (score, link) in best.items():
                if sign != wall.sign:
                    continue
                edge = prev.high if sign > 0 else prev.low
                if sign * (edge - wall.face) > 0:
                    raise ValueError("previous window crosses the next stop")
                need = sign * wall.face - score
                for (reach, along, speed), word in moves:
                    place = prev.face + along
                    if reach < need or not wall.low <= place <= wall.high:
                        continue
                    # Only the extrema for the next flight survive. Keep
                    # their actual histories, even when the middle is empty.
                    for side in (-1, 1):
                        key = wall, side
                        value = side * (place + look * speed)
                        if key not in found or value > found[key][0]:
                            found[key] = value, (wall, word, link)
        if not found:
            return None
        best = found
    _, link = next(iter(best.values()))
    result = []
    while link is not None:
        wall, word, link = link
        result.append((wall, word))
    return result[::-1]
