"""Find integer weights separating prescribed landings from free flight.

    python evaluation/bound/separate.py --jumps 1,10 8:2:2 17:4:-1

Each checkpoint is tick:x:z relative to spawn, before the landing move.
Assumes the horizontal projection in engine/specs/Turn.antt. This offline
tool does not check the vertical schedule, other blocks or side collisions.
Only the certificates checked in engine/proofs/Turn.antt feed the planner.
"""

import argparse
from decimal import Decimal
from math import isqrt

# Drag in thousandths, push and footprint in hundred-thousandths.
JUMP = 546, 32751
AIR = 910, 2611
RADIUS = 80001
UNIT = 100000
SCALE = 10**8


def directions(n, ticks, weights):
    # A displacement earns every later position's weight.
    d = [0j] * (n + 1)
    for tick, w in zip(ticks, weights, strict=True):
        d[tick] = w
    for i in range(n - 1, 0, -1):
        d[i] += d[i + 1]
    return d


def steer(steps, ticks, weights, forbidden=()):
    """One maximizing trajectory, using complex numbers for (x,z)."""
    n = len(steps)
    d = directions(n, ticks, weights)
    best = [0.0] * (n + 1)
    start = [0] * (n + 1)
    for j in range(1, n + 1):
        # Suppose the last reset before j was at i-1. The suffix starts
        # from rest, so each push can independently follow its own price q.
        q = cost = 0
        for i in range(j, 0, -1):
            drag, push = steps[i - 1]
            q = d[i] + drag / 1000 * q
            cost += push / UNIT * abs(q)
            if (i == 1 or i - 1 not in forbidden) and best[i - 1] + cost >= best[j]:
                best[j] = best[i - 1] + cost
                start[j] = i

    controls = [None] * n
    j = n
    while j:
        q = 0j
        for i in range(j, start[j] - 1, -1):
            drag, push = steps[i - 1]
            q = d[i] + drag / 1000 * q
            controls[i - 1] = (q * (push / UNIT / abs(q)) if q else 0j, i == j)
        j = start[j] - 1
    return controls


def places(steps, ticks, controls):
    path = [0j]
    v = 0j
    for (drag, _), (push, reset) in zip(steps, controls, strict=True):
        v += push
        path.append(path[-1] + v)
        v = 0j if reset else drag / 1000 * v
    return [path[t] for t in ticks]


def extreme(steps, ticks, weights, forbidden=()):
    return places(steps, ticks, steer(steps, ticks, weights, forbidden))


def length(x, z, denominator, scale):
    """Ceiling of scale times the length of (x,z)/denominator."""
    square = (x * x + z * z) * scale**2
    return 0 if not square else isqrt(square - 1) // denominator + 1


def lengths(steps, d, end, scale, terminal=(0, 0, 1)):
    """Prices of pushes since the last reset, with no intermediate rounding."""
    x, z, den = terminal
    for i in range(end, 0, -1):
        drag, _ = steps[i - 1]
        den *= 1000
        x = den * d[i][0] + drag * x
        z = den * d[i][1] + drag * z
        yield i, length(x, z, den, scale)


def check(steps, contacts, weights, forbidden=()):
    """Independent integer bounds on required and possible scores, in UNIT*SCALE."""
    if contacts[0][0] == 0 and any(map(sum, zip(*weights))):
        raise ValueError("weights must cancel for a free start")
    need = 0
    d = [(0, 0)] * (len(steps) + 1)
    for (t, x, z), (a, b) in zip(contacts, weights, strict=True):
        need += UNIT * (x * a + z * b) - RADIUS * (abs(a) + abs(b))
        d[t] = a, b
    for i in range(len(steps) - 1, 0, -1):
        d[i] = d[i][0] + d[i + 1][0], d[i][1] + d[i + 1][1]

    # Work backwards over the first reset, independent of the search's
    # backtracking. By the time j is reached, best[j+1] is final.
    best = [0] * (len(steps) + 2)
    for j in range(len(steps), 0, -1):
        # A segment may cross a forbidden reset, but cannot end there.
        if j in forbidden and j < len(steps):
            continue
        cost = best[j + 1]
        for i, price in lengths(steps, d, j, SCALE):
            cost += steps[i - 1][1] * price
            best[i] = max(best[i], cost)
    return need * SCALE, best[1]


def certificate(steps, first, weights):
    """Norm witnesses in units of 1/10000 for a two-checkpoint AnTT proof."""
    (a, b), (x, z) = weights
    out, back = (a + x, b + z), (x, z)
    d = [out] * (first + 1) + [back] * (len(steps) - first)
    prices = [n for i, n in lengths(steps, d, len(steps), 10000) if i <= first]
    return length(*out, 1, 10000), length(*back, 1, 10000), prices[::-1]


def separate(steps, contacts):
    """Cut off one bad choice of weights at a time. Failure is inconclusive."""
    weights, _ = classify(steps, contacts)
    return weights


def classify(steps, contacts, forbidden=()):
    """Return checked separating weights or a candidate convex combination.

    A tick-zero checkpoint lets the initial position vary within its box.
    Then the score must be invariant under a common translation.
    Forbid resets after the given ticks. To force a reset use zero drag.
    """
    def maximize(ticks, w):
        controls = steer(steps, ticks, w, forbidden)
        return controls, places(steps, ticks, controls)

    return find_weights(contacts, RADIUS / UNIT, maximize,
                        lambda w: check(steps, contacts, w, forbidden))


def find_weights(contacts, radius, maximize, verify):
    """Share the LP across projections. Only verify can certify an exclusion."""
    from scipy.optimize import linprog

    ticks = [t for t, x, z in contacts]
    centers = [complex(x, z) for t, x, z in contacts]
    size = 4 * len(ticks)
    equations = [[1] * size + [0]]
    rhs = [1]
    w = centers.copy()
    if ticks[0] == 0:
        for axis in ([1, -1, 0, 0], [0, 0, 1, -1]):
            equations.append(axis * len(ticks) + [0])
            rhs.append(0)
        w[0] = -sum(w[1:])
    cuts = []
    flights = []
    for _ in range(100):
        flight, path = maximize(ticks, w)
        flights.append(flight)
        # Split each coordinate into nonnegative + and - parts with total
        # mass 1. The last variable is the least advantage over any player
        # seen so far. The footprint costs radius per unit of mass.
        row = []
        advantage = 0
        for p, c, a in zip(path, centers, w):
            delta = p - c
            advantage -= (delta.conjugate() * a).real + radius * (abs(a.real) + abs(a.imag))
            row.extend((delta.real, -delta.real, delta.imag, -delta.imag))
        if advantage > 0:
            for factor in range(1, 257):
                weights = [(round(a.real * factor), round(a.imag * factor)) for a in w]
                if ticks[0] == 0:
                    weights[0] = tuple(-sum(p[i] for p in weights[1:]) for i in (0, 1))
                need, cap = verify(weights)
                if need > cap:
                    return weights, None
        cuts.append(row + [1])
        lp = linprog([0] * size + [-1], A_ub=cuts, b_ub=[0] * len(cuts), A_eq=equations, b_eq=rhs)
        if not lp.success:
            break
        # The multipliers of the flight constraints suggest how to mix
        # those flights so that their average reaches all the boxes.
        if -lp.fun <= radius:
            return None, list(zip(-lp.ineqlin.marginals, flights, strict=True))
        w = [complex(a - b, c - d) for a, b, c, d in lp.x[:-1].reshape(-1, 4)]
    return None, None


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--jumps", required=True, help="comma-separated takeoff ticks")
    parser.add_argument("contacts", nargs="+", metavar="tick:x:z")
    args = parser.parse_args()
    try:
        jumps = set(map(int, args.jumps.split(",")))
        contacts = [tuple(map(int, c.split(":"))) for c in args.contacts]
        ticks = [t for t, x, z in contacts]
    except ValueError:
        parser.error("expected integer jump ticks and tick:x:z checkpoints")
    if ticks != sorted(set(ticks)) or ticks[0] < 1 or min(jumps) < 1 or max(jumps) > ticks[-1]:
        parser.error("checkpoints must increase and jumps must be within the flight")
    steps = [JUMP if t in jumps else AIR for t in range(1, ticks[-1] + 1)]
    return steps, contacts


def main():
    steps, contacts = arguments(__doc__)
    weights = separate(steps, contacts)
    if weights is None:
        print("inconclusive")
        return
    need, cap = check(steps, contacts, weights)
    print("weights", *weights)
    unit = UNIT * SCALE
    print(f"required {Decimal(need) / unit}, flight at most {Decimal(cap) / unit}")
    if len(weights) == 2:
        print("norms / 10000", *certificate(steps, contacts[0][0], weights))


if __name__ == "__main__":
    main()
