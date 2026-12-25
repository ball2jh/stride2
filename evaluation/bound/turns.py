"""Learn reusable exclusions for three consecutive landings on a staircase.

Use the horizontal model of separate.py, jumping every nine ticks from
rest on stone. The three checkpoints precede their landing moves. Allow
any incoming velocity up to SPEED at the first checkpoint. A local fit
does not guarantee a route through the rest of the staircase.
"""

import argparse
from collections import Counter
from dataclasses import dataclass
from fractions import Fraction
from itertools import product
from math import prod
from pathlib import Path

from separate import AIR, JUMP, RADIUS, SCALE, UNIT, check, classify, length, lengths

FIRST = [JUMP] + [AIR] * 7
RISE = [AIR] + FIRST
CUTOFF = 300  # .003 in UNIT
SPEED = 30500  # in UNIT, inductive at every checkpoint (see test_turns)
# The sum of the incoming velocity disc and first air push is a disc.
FLIGHT = [(AIR[0], AIR[1] + SPEED)] + RISE[1:] + RISE


def straight(steps, speed=0):
    position = 0
    for drag, radius in steps:
        speed += radius
        position += speed
        speed *= Fraction(drag, 1000)
    return position, speed


START = straight(FIRST)[0] ** 2
GAP = straight(RISE, SPEED)[0] ** 2
SPAN = straight(RISE * 2, SPEED)[0] ** 2


def reaches(offset, squared, slack=2 * RADIUS):
    return sum(max(0, abs(x) * UNIT - slack) ** 2 for x in offset) <= squared


def delta(a, b):
    return b[0] - a[0], b[1] - a[1]


def canonical(a, b):
    """Two successive offsets, up to a common signed axis permutation."""
    return min(
        ((s * a[i], t * a[1 - i]), (s * b[i], t * b[1 - i]))
        for i, s, t in product((0, 1), (-1, 1), (-1, 1))
    )


@dataclass(frozen=True)
class Cut:
    first: tuple
    second: tuple
    limit: int

    def excludes(self, a, b):
        # Maximize the center score over both swaps and four sign choices.
        x, z = self.first
        u, v = self.second
        return (
            abs(x * a[0] + u * b[0]) + abs(z * a[1] + v * b[1]) > self.limit
            or abs(x * a[1] + u * b[1]) + abs(z * a[0] + v * b[0]) > self.limit
        )


def reset_prices(d, end):
    """Terminal velocity prices that cancel one earlier push price."""
    yield 0, 0, 1
    if end == len(FLIGHT):
        return  # No cutoff on the final velocity.
    x = z = 0
    den = drag = 1
    for i in range(end, 0, -1):
        k = FLIGHT[i - 1][0]
        drag *= k
        den *= 1000
        x = k * x + den * d[i][0]
        z = k * z + den * d[i][1]
        yield -x, -z, drag


def limited(first, second):
    """Certify a turn inequality even with optional resets at speed <= .003."""
    # Score the two displacements. Starting position cancels.
    d = [None] + [first] * len(RISE) + [second] * len(RISE)
    best = [0] * (len(FLIGHT) + 2)
    for j in range(len(FLIGHT), 0, -1):
        # Any price on the discarded velocity is valid if we pay for
        # its norm times the cutoff. Minimize for each segment separately.
        least = {}
        for price in reset_prices(d, j):
            cost = CUTOFF * length(*price, SCALE)
            for i, q in lengths(FLIGHT, d, j, SCALE, price):
                cost += FLIGHT[i - 1][1] * q
                least[i] = min(cost, least.get(i, cost))
        for i, cost in least.items():
            best[i] = max(best[i], cost + best[j + 1])
    spread = sum(abs(a) + abs(a - b) + abs(b) for a, b in zip(first, second))
    return Cut(first, second, (best[1] + SCALE * RADIUS * spread) // (UNIT * SCALE))


# Directions suggested by solving the turns without resets. Recompute
# every threshold allowing small resets. See test_limited_catalog.
def limited_catalog():
    return [
        limited(a, b)
        for a, b in [
            ((0, -1), (0, 3)),
            ((-5, -2), (-5, -2)),
            ((-1, -2), (4, 7)),
            ((-2, 0), (0, -1)),
            ((-2, -1), (-2, 1)),
            ((-1, 0), (-1, 2)),
            ((-14, 0), (-9, 0)),
            ((0, -1), (-4, 0)),
            ((-1, -1), (0, 1)),
            ((-1, -1), (-1, -1)),
            ((-7, 0), (1, 1)),
            ((-1, -2), (-1, 1)),
            ((-6, 0), (-3, 2)),
            ((-3, -3), (-3, 4)),
            ((-2, -3), (5, 9)),
            ((0, -1), (-8, -1)),
            ((-27, -2), (1, -2)),
            ((-3, -1), (7, 4)),
            ((0, 1), (-3, -4)),
        ]
    ]


@dataclass(frozen=True)
class Split:
    tick: int
    reset: "Cut | Split"
    carry: "Cut | Split"

    def excludes(self, a, b):
        return self.reset.excludes(a, b) and self.carry.excludes(a, b)


def witness(steps, points, mix, forbidden):
    """Check a convex combination exactly. Return ticks whose resets disagree."""
    scale = 10**9
    total = 0
    positions = [[0, 0] for _ in points]
    masks = []
    for weight, controls in mix:
        mass = round(weight * scale)
        if mass <= 0:
            continue
        total += mass
        masks.append(set())
        x = z = vx = vz = 0
        for i, ((k, r), (push, reset)) in enumerate(zip(steps, controls, strict=True), 1):
            # Round towards the interior, then check without trusting floats.
            dx = int(push.real * UNIT * (scale - 1))
            dz = int(push.imag * UNIT * (scale - 1))
            if dx * dx + dz * dz > (r * scale) ** 2:
                raise ArithmeticError("push outside disc")
            vx += dx
            vz += dz
            x += vx
            z += vz
            if i % 9 == 0:
                positions[i // 9][0] += mass * x
                positions[i // 9][1] += mass * z
            if reset:
                if i in forbidden:
                    raise ArithmeticError("unexpected reset")
                masks[-1].add(i)
                vx = vz = 0
            else:
                vx *= Fraction(k, 1000)
                vz *= Fraction(k, 1000)
    if not total:
        raise ArithmeticError("no witness")
    # A common translation exists iff the intervals intersect on each axis.
    for j in (0, 1):
        offsets = [
            p[j] * UNIT * scale * total - pos[j] for p, pos in zip(points, positions, strict=True)
        ]
        if max(offsets) - min(offsets) > 2 * RADIUS * scale * total:
            raise ArithmeticError("mixture misses a checkpoint")
    return set.union(*masks) - set.intersection(*masks)


def learn(a, b, steps=FLIGHT, forbidden=frozenset()):
    """Return a reusable exclusion, or None after checking a local fit."""
    points = [(0, 0), a, (a[0] + b[0], a[1] + b[1])]
    contacts = [(9 * i, *p) for i, p in enumerate(points)]
    weights, mix = classify(steps, contacts, forbidden)
    if weights:
        # Weights sum to zero. Write the score on centers as a dot
        # product on offsets, charging for all three landing boxes.
        need, cap = check(steps, contacts, weights, forbidden)
        if need <= cap:
            raise ArithmeticError("invalid separator")
        slack = RADIUS * sum(abs(x) + abs(z) for x, z in weights)
        limit = (cap + SCALE * slack) // (UNIT * SCALE)
        x, z = weights[0]
        return Cut((-x, -z), weights[2], limit)

    # With one reset mask the average controls give a single flight.
    # Otherwise the average alone proves that no one linear cut suffices.
    different = witness(steps, points, mix or [], forbidden)
    if not different:
        return None
    tick = min(different, key=lambda t: (abs(t - 9), t))
    forced = steps.copy()
    forced[tick - 1] = (0, steps[tick - 1][1])
    ban = forbidden | {tick}
    reset = learn(a, b, forced, ban)
    if reset is None:
        return None
    carry = learn(a, b, steps, ban)
    if carry is None:
        return None
    return Split(tick, reset, carry)


def turns():
    far = (int(straight(RISE, SPEED)[0]) + 2 * RADIUS) // UNIT
    gaps = [p for p in product(range(-far, far + 1), repeat=2) if reaches(p, GAP)]
    return {canonical(a, b) for a, b in product(gaps, repeat=2)}


def catalog(patterns):
    """Reuse single inequalities. Solve each remaining turn separately
    so we know exactly which turns require a split.
    """
    cuts = []
    fits = set()
    for a, b in sorted(patterns):
        if any(c.excludes(a, b) for c in cuts if isinstance(c, Cut)):
            continue
        cut = learn(a, b)
        if cut is None:
            fits.add((a, b))
        else:
            if not cut.excludes(a, b):
                raise ArithmeticError("exclusion misses its own turn")
            cuts.append(cut)
    return cuts, fits


def count(levels, exclude=None, collect=None):
    """Count paths passing the gap, span and supplied turn tests."""
    paths = Counter((None, p) for p in levels[0] if reaches(p, START, RADIUS))
    for level in levels[1:]:
        more = Counter()
        for (a, b), n in paths.items():
            for c in level:
                if not reaches(delta(b, c), GAP):
                    continue
                if a is not None:
                    if not reaches(delta(a, c), SPAN):
                        continue
                    turn = delta(a, b), delta(b, c)
                    if collect is not None:
                        collect.add(canonical(*turn))
                    if exclude is not None and exclude(*turn):
                        continue
                more[b, c] += n
        paths = more
    return sum(paths.values())


def staircase(path):
    """Only plain stone staircases with the goal alone at the top."""
    start = False
    levels = {}
    goal = None
    for line in path.read_text().splitlines():
        words = line.partition("#")[0].split()
        if not words:
            continue
        if words == ["start", "0", "0", "0"] and not start:
            start = True
            continue
        kind, *coords = words
        x, y, z = map(int, coords)
        if y <= 0 or kind not in ("stone", "goal"):
            raise ValueError("expected stone ledges above the origin")
        if kind == "goal":
            if goal is not None:
                raise ValueError("more than one goal")
            goal = y
        levels.setdefault(y, set()).add((x, z))
    if not start or goal != len(levels) or goal != max(levels) or len(levels[goal]) != 1:
        raise ValueError("need consecutive rises with just the goal on top")
    return [levels[y] for y in range(1, goal + 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "courses", nargs="*", type=Path, help="plain staircases, choose one block per rise"
    )
    parser.add_argument("--all", action="store_true", help="classify every local turn")
    parser.add_argument("--small", action="store_true", help="only allow resets at speed <= 0.003")
    args = parser.parse_args()
    if not args.courses and not args.all:
        parser.error("supply staircases or --all")
    patterns = turns() if args.all else set()
    courses = []
    for path in args.courses:
        levels = staircase(path)
        pairs = count(levels, collect=patterns)
        courses.append((path, levels, pairs))
    if args.small:
        cuts = limited_catalog()
        fits = {p for p in patterns if not any(c.excludes(*p) for c in cuts)}
    else:
        cuts, fits = catalog(patterns)
    splits = sum(isinstance(c, Split) for c in cuts)
    print(
        f"turns {len(patterns)}, local fits {len(fits)}, "
        f"linear exclusions {len(patterns) - len(fits) - splits} "
        f"from {len(cuts) - splits} cuts, reset splits needed {splits}"
    )
    if not args.all:
        for c in cuts:
            print(c)
    for path, levels, pairs in courses:
        left = count(levels, lambda a, b: any(c.excludes(a, b) for c in cuts))
        print(path, "sequences", prod(map(len, levels)), "after pairs", pairs, "after turns", left)


if __name__ == "__main__":
    main()
