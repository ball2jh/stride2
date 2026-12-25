"""Steering forced by timed landings in free flight from rest.

    python evaluation/bound/steering.py --jumps 1,10,19 8:2:1 17:5:0 26:9:0

As in separate.py, except a reset can discard at most 0.003 blocks per tick.
No clipping, edge holds, vertical checks or game rounding. Angles describe
pushes measured from +X towards +Z. Displayed values are approximate.
"""

from dataclasses import dataclass
from fractions import Fraction as Q
from math import acos, atan2, degrees, isqrt

from separate import JUMP, RADIUS, UNIT, arguments

RESET = Q(3, 1000)
SCALE = 10**10


def norm(x, z):
    """Round length up to a rational, including at zero."""
    square = (x * x + z * z) * SCALE**2
    return Q(isqrt((square.numerator - 1) // square.denominator) + 1, SCALE) if square else Q(0)


@dataclass(frozen=True)
class Budget:
    need: Q
    free: Q
    reset: Q | None
    prices: list

    @property
    def excluded(self):
        return self.free < self.need and (self.reset is None or self.reset < self.need)

    def cone(self, tick):
        """Necessary projection as a fraction of push strength, or no restriction."""
        if not 1 <= tick <= len(self.prices):
            raise ValueError("tick outside flight")
        if self.excluded or (self.reset is not None and self.reset >= self.need):
            return None
        x, z, value = self.prices[tick - 1]
        if value <= self.free - self.need:
            return None
        return x, z, 1 - (self.free - self.need) / value


def budget(steps, contacts, weights, threshold=RESET):
    """Check integer checkpoint prices. No optimizer is trusted here.

    A last reset after tick i costs at least the accumulated steering loss
    through i plus the price of the velocity discarded then. All later
    pushes earn at most their free-flight contributions.
    """
    threshold = Q(threshold)
    if threshold < 0 or not steps:
        raise ValueError("need a nonnegative reset threshold and at least one move")
    targets = [(0, 0)] * len(steps)
    need = 0
    for (tick, x, z), (a, b) in zip(contacts, weights, strict=True):
        if not 1 <= tick <= len(steps):
            raise ValueError("checkpoint outside flight")
        m, n = targets[tick - 1]
        targets[tick - 1] = m + a, n + b
        need += a * x + b * z - Q(RADIUS, UNIT) * (abs(a) + abs(b))

    # Pull position prices back into push prices, assuming no resets.
    dx = dz = qx = qz = 0
    prices = []
    for (drag, push), (a, b) in zip(reversed(steps), reversed(targets), strict=True):
        if drag <= 0 or push <= 0:
            raise ValueError("need positive drags and push radii")
        dx += a
        dz += b
        qx = dx + Q(drag, 1000) * qx
        qz = dz + Q(drag, 1000) * qz
        prices.append((qx, qz, Q(push, UNIT) * norm(qx, qz)))
    prices.reverse()
    free = sum(value for x, z, value in prices)

    # At velocity v, loss so far plus allowance >= A |v - s|².
    # s follows the preferred pushes. Any downward rounding of A is safe.
    sx = sz = allowance = A = 0
    reset = None
    for i, (drag, push) in enumerate(steps[:-1]):
        k, r = Q(drag, 1000), Q(push, UNIT)
        x, z, value = prices[i]
        length = value / r
        a = length / (2 * r)
        if length:
            # Truncate the preferred heading towards zero to keep s small.
            ux = Q(int(SCALE * x / length), SCALE)
            uz = Q(int(SCALE * z / length), SCALE)
            allowance += r * norm(x - length * ux, z - length * uz)
        else:
            ux = uz = 0
        sx, sz = k * (sx + r * ux), k * (sz + r * uz)
        if i == 0:
            A = a / k**2
        elif A:
            A = A * a / ((A + a) * k**2)

        # Resetting adds q_next dot v to the loss. Complete the square
        # and bound the remaining linear term on |v| <= threshold.
        x, z, _ = prices[i + 1]
        square = sx * sx + sz * sz
        cost = A * square - threshold * norm(x - 2 * A * sx, z - 2 * A * sz)
        cap = free + allowance - cost
        reset = cap if reset is None else max(reset, cap)
        # A reset leaves error -s. Keep the same invariant for BOTH
        # branches by weakening A, or paying any deficit outright.
        if square:
            A = Q(int(SCALE * max(0, cost) / square), SCALE)
        allowance += max(0, -cost)

    return Budget(need, free, reset, prices)


def choose(steps, contacts):
    """Minimize free support at unit demand. Only suggests prices for budget()."""
    import numpy as np
    from scipy.optimize import minimize

    # Map each normalized push to each checkpoint position.
    impact = np.zeros((len(contacts), len(steps)))
    centers = []
    for row, (tick, x, z) in zip(impact, contacts, strict=True):
        centers.extend((x, z))
        carry = 0
        for i in reversed(range(tick)):
            drag, push = steps[i]
            carry = 1 + carry * (drag / 1000)
            row[i] = carry * (push / UNIT)

    # Split signed prices into positive and negative parts. Recompute
    # demand after rounding, even if both parts were positive.
    demand = np.r_[centers, -np.array(centers)] - RADIUS / UNIT
    start = np.maximum(demand, 0)
    if not start.any():
        return [(0, 0)] * len(contacts)

    def support(parts):
        weights = (parts[: len(centers)] - parts[len(centers) :]).reshape(-1, 2)
        prices = impact.T @ weights
        lengths = np.sqrt((prices**2).sum(axis=1) + 1e-24)
        gradient = (impact @ (prices / lengths[:, None])).ravel()
        return lengths.sum(), np.r_[gradient, -gradient]

    result = minimize(
        support,
        start / (start @ demand),
        jac=True,
        method="SLSQP",
        bounds=[(0, None)] * len(start),
        constraints=[{"type": "eq", "fun": lambda p: p @ demand - 1, "jac": lambda p: demand}],
        options={"ftol": 1e-11},
    )
    parts = result.x if np.isfinite(result.x).all() and result.x @ demand > 0 else start
    signed = parts[: len(centers)] - parts[len(centers) :]
    return [(round(x), round(z)) for x, z in (signed * (10000 / abs(signed).max())).reshape(-1, 2)]


def analyze(steps, contacts):
    weights = choose(steps, contacts)
    result = budget(steps, contacts, weights)
    if not result.excluded and result.free < result.need:
        # A price near zero lets a player change velocity almost for free.
        # Trade a little of the free-flight margin for a stronger reset test.
        for power in range(10, -1, -1):
            delta = 2**power
            for i, (x, z) in enumerate(weights):
                for pair in [(x + delta, z), (x - delta, z), (x, z + delta), (x, z - delta)]:
                    candidate = weights.copy()
                    candidate[i] = pair
                    trial = budget(steps, contacts, candidate)
                    if trial.excluded:
                        return candidate, trial
    return weights, result


def main():
    steps, contacts = arguments(__doc__)
    weights, result = analyze(steps, contacts)
    print("weights", *weights)
    print(f"required {float(result.need):.8f}, free cap {float(result.free):.8f}")
    if result.reset is not None:
        print(f"cap with a small reset before the last move {float(result.reset):.8f}")
    if result.excluded:
        print("excluded under the specified horizontal schedule")
    elif result.reset is not None and result.reset >= result.need:
        print("inconclusive, a reset was not excluded")
    else:
        print("inconclusive, any solution must avoid resets before the last move")
        for tick, step in enumerate(steps, 1):
            cone = result.cone(tick)
            if step == JUMP and cone is not None:
                x, z, fraction = cone
                print(
                    f"tick {tick} needs at least {float(fraction):.2%} of launch strength "
                    f"along {degrees(atan2(z, x)):.2f}° (within {degrees(acos(fraction)):.2f}°)"
                )


if __name__ == "__main__":
    main()
