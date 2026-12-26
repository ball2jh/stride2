"""Dense rows with 2**bits distinguishable approaches. See DENSE_PHASE.md.

Each pair is one rise and one drop. Treat two such pairs separated by
j flat jumps as a digit. The generator needs only the nominal position
and pulse count, without propagating the exponentially small speed error.
"""

from dataclasses import dataclass
from fractions import Fraction as Q
from math import ceil, lcm

from test_row_phase import DOWN, FLAT, OPEN, PAIR, UP

A = FLAT.a
L = FLAT.cycle()
F = FLAT.b / (1 - A)
H = FLAT.c / (1 - A)
ALPHA = PAIR.a
BETA = PAIR.b + (ALPHA - 1) * F
GAMMA = PAIR.c + (ALPHA - 1) * H
C = PAIR.d + PAIR.c * F + H * BETA
DELTA = GAMMA * BETA
W = OPEN.d + H * (OPEN.b - F)

# A fixed scale suffices for all marker placements.
SCALE = lcm(W.denominator, L.denominator, C.denominator, 100)
START, FLAT_STEP, PAIR_STEP = (int(SCALE * x) for x in (W, L, C))


def delay(w, gap=0):
    """Put both rises in the safe part of a unit cell."""
    for i in range(31):
        a = w + i * FLAT_STEP
        b = a + PAIR_STEP + gap * FLAT_STEP if gap else a
        if all(2 * SCALE <= 100 * (x % SCALE) <= 62 * SCALE for x in (a, b)):
            return i
    raise AssertionError("uncovered phase")


@dataclass(frozen=True)
class Family:
    bits: int
    extra: int
    goal: int
    digits: tuple

    @property
    def guard(self):
        return 2 * self.bits + 12

    @property
    def width(self):
        return 2 * self.guard + 61

    @property
    def slots(self):
        return 7 * self.bits + 10

    @property
    def flats(self):
        return self.width * self.slots + 2 * self.guard + self.extra

    @property
    def ticks(self):
        return 12 * (1 + self.flats) + 46 * self.slots

    @property
    def join(self):
        return 1 + 2 * (self.bits * (self.width + 4) + self.guard)

    @property
    def gaps(self):
        return 1 + 2 * (self.flats + 4 * self.slots)

    def settings(self, i, j):
        """The left word writes i. The right word subtracts j."""
        if not (0 <= i < 2**self.bits and 0 <= j < 2**self.bits):
            raise ValueError("out of range")
        for r in range(self.bits):
            yield r + 2 if i & (1 << (self.bits - 1 - r)) else 0
        for r, digit in enumerate(self.digits):
            capacity = 5
            if r < self.bits:
                capacity += 1
                digit += 1 - ((j >> (self.bits - 1 - r)) & 1)
            for s in range(capacity):
                yield r + 2 if s < digit else 0

    def markers(self, i, j):
        """The unique visits at the nominal price, if that price fits."""
        yield 0, 0
        yield 3, 0
        w = START
        left = self.guard
        for index, gap in enumerate(self.settings(i, j)):
            if index == self.bits:
                left += self.guard
            first = left + delay(w + left * FLAT_STEP, gap)
            if gap:
                second = first + gap
            else:
                lower = left + self.guard + 31
                second = lower + delay(w + lower * FLAT_STEP + PAIR_STEP)
            for count in (first, second - first):
                for _ in range(count - 1):
                    w += FLAT_STEP
                    yield (w + SCALE // 2) // SCALE, 0
                w += FLAT_STEP
                center = w // SCALE
                yield center, 0
                yield center + 4, 1
                yield center + 9, 0
                w += PAIR_STEP
            left += self.width - second
        for _ in range(left + self.extra - 1):
            w += FLAT_STEP
            yield (w + SCALE // 2) // SCALE, 0
        yield self.goal, 0

    def stones(self, i, j):
        """Every gap after the opening is split in two."""
        marker = iter(self.markers(i, j))
        yield next(marker)
        previous = next(marker)
        yield previous
        for p in marker:
            yield previous[0] + 2, 0
            yield p
            previous = p


def family(bits):
    if bits < 1:
        raise ValueError("need at least one bit")
    m = Family(bits, 0, 0, ())
    base = W + L * m.flats + 2 * C * m.slots + Q(".76")
    base += DELTA * sum(A**r for r in range(2, bits + 2))
    for extra in range(12001):
        x = base + extra * L
        goal = ceil(x)
        if goal - x < 4 * DELTA * A**2:
            break
    else:
        raise AssertionError("uncovered ending")
    residual = (goal - x) / DELTA + 2 * A ** (bits + 3)
    digits = []
    for r in range(2, bits + 4):
        d, residual = divmod(residual, A**r)
        assert 0 <= d <= 5
        digits.append(d)
    return Family(bits, extra, goal, tuple(digits))


def affine(f):
    scale = lcm(*(x.denominator for x in (f.a, f.b, f.c, f.d)))
    return scale, *(int(p * scale) for p in (f.a, f.b, f.c, f.d))


MOVES = {k: affine(f) for k, f in enumerate((DOWN, FLAT, UP, OPEN), -1)}


def scan(stones, precision=24):
    """Certify (ticks, fraction of maximum thrust, opening run push).

    Accept any compatible stream. Return None if inconclusive. A zero
    opening push means no run. On the final touchdown brake by min(v,.026).
    """
    if precision < 4:
        raise ValueError("need at least four decimal digits")
    unit = 10**precision
    rim = 76 * unit // 100
    fraction = 0
    top = unit
    push = 0
    limit = 13 * unit // 100
    short = False
    x = y = ticks = 0
    # The maximum trajectory without a run and the response to an opening
    # run of unit push. Each is enclosed between lower and upper states.
    low = high = (0, 0, unit, 546 * unit // 1000)

    def move(state, coef, bias):
        p, v, q, u = state
        s, a, b, c, d = coef
        return (
            p + (c * v + d * unit + bias) // s,
            (a * v + b * unit + bias) // s,
            q + (c * u + bias) // s,
            (a * u + bias) // s,
        )

    def gate(minimum, maximum, landing=False):
        nonlocal fraction, top, push, limit, short
        p, _, q, _ = low
        r, w, t, z = high
        # All thrusts scaled together with no run, or full thrust
        # preceded by a nonnegative run. Intersect over every gate.
        fraction = max(fraction, -(-minimum * unit // p))
        push = max(push, -((p - minimum) * unit // q))
        if landing:
            r += w
            t += z
            maximum += 26 * unit // 1000
        top = min(top, maximum * unit // r)
        limit = min(limit, (maximum - r) * unit // t)
        short |= high[0] < minimum

    it = iter(stones)
    if next(it, None) != (0, 0):
        return None
    for b, h in it:
        if type(b) is not int:
            return None
        if not ticks:
            if h or b not in (2, 3):
                return None
            mode = 2
        else:
            end = next(it, None)
            if end is None or h or b - x not in (2, 3) or end[0] - b not in (2, 3):
                return None
            b, h = end
            if type(b) is not int or (b - x, y, h) not in (
                (4, 0, 0),
                (5, 0, 0),
                (4, 0, 1),
                (5, 1, 0),
            ):
                return None
            mode = h - y
        coef = MOVES[mode]
        low = move(low, coef, 0)
        high = move(high, coef, coef[0] - 1)
        x, y = b, h
        ticks += 12 if mode in (0, 2) else 9 if mode == 1 else 14
        gate(x * unit - rim, x * unit + rim)
    if not ticks or y:
        return None
    gate(x * unit - rim, x * unit + rim, True)
    if fraction <= top:
        return ticks, Q(fraction, unit), Q(0)
    if short and push <= limit:
        return ticks + 1, Q(1), Q(push, unit)
    return None
