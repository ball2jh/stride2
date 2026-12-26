"""Which arrivals can inherit a whole flight? See DOMINANCE.md.

One coordinate at a time, oriented toward the gate. A state is (position,
velocity). Use rational arithmetic and the free horizontal model of bends.py.
"""

from bisect import bisect_left
from itertools import accumulate


class Flight:
    def __init__(self, leg):
        # With a full push, max displacement is c, max speed gain is c*t.
        self.a, self.b = leg.carry, leg.drag
        if self.b <= 0:
            raise ValueError("positive drags required")
        self.c = tuple(self.a * h for h in leg.here)
        self.t = tuple(
            (q + self.b * h) / c
            for q, h, c in zip(leg.following, leg.here, self.c, strict=True)
        )
        self.distance = tuple(accumulate(self.c, initial=0))
        self.speed = tuple(
            accumulate((c * t for c, t in zip(self.c, self.t)), initial=0)
        )

    def first(self, amount):
        """Speed from spending this much displacement as early as possible."""
        i = bisect_left(self.distance, amount, lo=1) - 1
        return self.speed[i] + (amount - self.distance[i]) * self.t[i]

    def coast(self, state):
        p, v = state
        return p + self.a * v

    def covers(self, new, old, gate):
        """Can we recover every old endpoint on or beyond the gate?

        Require this on each changed axis. The caller checks the time cost.
        False only means this test does not grant a replacement.
        """
        if new == old:
            return True
        need = gate - self.coast(old)
        shift = self.coast(new) - self.coast(old)
        total = self.distance[-1]
        if not 0 < shift <= 2 * need <= 2 * total:
            return False
        # In the earliest possible fill, take the last shift/2.
        # In the latest possible fill, take the first shift/2.
        half = shift / 2
        high = self.first(need) - self.first(need - half)
        low = self.first(total - need + half) - self.first(total - need)
        return 2 * low <= self.b * (new[1] - old[1]) <= 2 * high

    def repair(self, new, old, gate, pushes):
        """Recover this endpoint. Pushes are signed fractions of each radius."""
        pushes = tuple(pushes)
        if new == old:
            return pushes
        if not self.covers(new, old, gate):
            raise ValueError("uncertified change")
        change = self.b * (new[1] - old[1])
        room = [2 * c * max(0, u) for c, u in zip(self.c, pushes, strict=True)]

        def reduce_in(order):
            left = self.coast(new) - self.coast(old)
            reduction = [0] * len(room)
            speed = 0
            for i in order:
                reduction[i] = min(left, room[i])
                left -= reduction[i]
                speed += self.t[i] * reduction[i]
            if left:
                raise ValueError("insufficient forward push")
            return reduction, speed

        order = range(len(room))
        early, lo = reduce_in(order)
        late, hi = reduce_in(reversed(order))
        if not lo <= change <= hi:
            raise ValueError("incompatible speed")
        mix = 0 if lo == hi else (change - lo) / (hi - lo)
        return tuple(
            u - (x + mix * (y - x)) / c
            for u, x, y, c in zip(pushes, early, late, self.c, strict=True)
        )
