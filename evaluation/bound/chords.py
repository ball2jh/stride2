"""Price prescribed horizontal checkpoints with component stops and holds.

Example: python evaluation/bound/chords.py --jumps 1,10,19 8:2:2 17:4:0 26:8:3
The schedule is given, not inferred. See engine/BOUNDS.md for the model.
"""

import argparse
from math import isqrt

from contacts import AIR, JUMP, PAD, RUN, UNIT
from separate import find_weights

# Allow a millionth of error in both movement and speed each tick.
# SCALE only sets the precision of the price calculation.
SCALE = 10**8


class Exhausted(Exception):
    """The caller must retain every schedule still in question."""


class Budget:
    def __init__(self, states):
        self.left = states

    def spend(self, n):
        self.left -= n
        if self.left < 0:
            raise Exhausted


def choices(d, k, q):
    """Extremes of a*d + b*k*q for independent a,b in [0,1].

    A smaller price of the same sign is dominated: the preceding move
    can always attenuate its carry a little more to reproduce it.
    """
    carry = (abs(q) * k + UNIT - 1) // UNIT
    if q < 0:
        carry = -carry
    if d * carry < 0:
        return d, carry
    return (d + carry,)


def price(steps, ticks, weights, budget):
    """Largest score and a linked list of the maximizing push prices."""
    at = dict(zip(ticks, weights, strict=True))
    dx = dz = 0
    states = {(0, 0): (0, None)}
    for t in range(len(steps), 0, -1):
        k, r = steps[t - 1]
        x, z = at.get(t, (0, 0))
        dx += x * SCALE
        dz += z * SCALE
        if budget is not None:
            budget.spend(len(states))
        prev = {}
        for (qx, qz), (score, path) in states.items():
            # A millionth per component of both movement and carried speed.
            cost = score + abs(dx) + abs(dz) + abs(qx) + abs(qz)
            for a in choices(dx, k, qx):
                for b in choices(dz, k, qz):
                    key = a, b
                    square = a * a + b * b
                    cap = cost + (r * (isqrt(square - 1) + 1) if square else 0)
                    if key not in prev or prev[key][0] < cap:
                        prev[key] = cap, (a, b, dx, dz, path)
        states = prev
    return max(states.values(), key=lambda pair: pair[0])


def check(steps, contacts, weights, budget=None):
    """Integer lower and upper scores in UNIT * SCALE. Strict > excludes."""
    if contacts[0][0] == 0 and any(map(sum, zip(*weights))):
        raise ValueError("weights must cancel for a free start")
    need = 0
    ticks = []
    for (t, x, z), (a, b) in zip(contacts, weights, strict=True):
        if not 0 <= t <= len(steps) or (ticks and t <= ticks[-1]):
            raise ValueError("invalid checkpoint ticks")
        ticks.append(t)
        need += UNIT * (x * a + z * b) - PAD * (abs(a) + abs(b))
    return need * SCALE, price(steps, ticks, weights, budget)[0]


def extreme(steps, ticks, weights, budget=None):
    """Replay the chosen holds and stops for the LP. Only check judges a cut."""
    rounded = [(round(w.real * SCALE), round(w.imag * SCALE)) for w in weights]
    _, path = price(steps, ticks, rounded, budget)
    places = [0j]
    v = 0j
    for k, r in steps:
        x, z, dx, dz, path = path
        q = complex(x, z)
        u = v + (q * (r / UNIT / abs(q)) if q else 0j)
        # On a conflict, either the displacement wins and carry is
        # discarded or the future wins and displacement is held.
        places.append(
            places[-1]
            + complex(u.real if x * dx >= 0 else 0, u.imag if z * dz >= 0 else 0)
        )
        nx, nz = path[:2] if path else (0, 0)
        v = (
            k
            / UNIT
            * complex(u.real if x * nx >= 0 else 0, u.imag if z * nz >= 0 else 0)
        )
    return [places[t] for t in ticks]


def separate(steps, contacts, budget=None):
    # Try the direction to the nearest point in each box first. A long
    # runway often needs no LP and no turn at all.
    def nearest(x):
        return x * UNIT - (PAD if x > 0 else -PAD if x < 0 else 0)

    if contacts[0][0] > 0:
        speed = reach = previous = 0
        for i, (t, x, z) in enumerate(contacts):
            for k, r in steps[previous:t]:
                speed += r
                reach += speed + 1
                speed = (speed * k + UNIT - 1) // UNIT + 1
            previous = t
            if nearest(x) ** 2 + nearest(z) ** 2 <= reach**2:
                continue
            weights = [(0, 0)] * len(contacts)
            weights[i] = nearest(x), nearest(z)
            need, cap = check(steps, contacts, weights, budget)
            if need > cap:
                return weights
        if len(contacts) == 1:
            return None
    weights, _ = find_weights(
        contacts,
        PAD / UNIT,
        lambda ticks, w: (None, extreme(steps, ticks, w, budget)),
        lambda w: check(steps, contacts, w, budget),
    )
    return weights


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jumps", default="", help="comma-separated launch ticks")
    parser.add_argument(
        "--runs", default="", help="comma-separated ground moves without a jump"
    )
    parser.add_argument("contacts", nargs="+", metavar="tick:x:z")
    args = parser.parse_args()
    jumps = set(map(int, args.jumps.split(","))) if args.jumps else set()
    runs = set(map(int, args.runs.split(","))) if args.runs else set()
    contacts = [tuple(map(int, c.split(":"))) for c in args.contacts]
    ticks = [t for t, x, z in contacts]
    if (
        ticks != sorted(set(ticks))
        or ticks[0] < 1
        or jumps & runs
        or any(t < 1 or t > ticks[-1] for t in jumps | runs)
    ):
        parser.error("invalid schedule")
    steps = [
        JUMP if t in jumps else RUN if t in runs else AIR
        for t in range(1, ticks[-1] + 1)
    ]
    weights = separate(steps, contacts)
    if weights is None:
        print("inconclusive")
    else:
        need, cap = check(steps, contacts, weights)
        print("weights", *weights)
        print("required", need, "upper", cap, "units", UNIT * SCALE)
