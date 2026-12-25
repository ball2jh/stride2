"""One optional ground move in the free horizontal model. See SPARE.md."""

from fractions import Fraction as Q
from math import ceil, floor, isqrt

from separate import RADIUS, UNIT
from turns import RISE, straight

RUN = 546, 13010
G = Q(RUN[0], 1000)
R = Q(RADIUS, UNIT)

# Distances along the diagonal, before resolving them onto either axis.
STEP, PUSH = straight(RISE)
CARRY, DRAG = (x - y for x, y in zip(straight(RISE, 1), (STEP, PUSH), strict=True))
STEADY = PUSH / (1 - DRAG)
STRIDE = (STEP + CARRY * STEADY) / UNIT
TAIL = CARRY / (1 - DRAG)
# TAIL prices the velocity before the landing move. Coasting one air move
# and then following LAUNCH must give TAIL again.
LAUNCH = (TAIL - 1) / Q(RISE[0][0], 1000)
BONUS = Q(RUN[1], UNIT) * (1 + G * LAUNCH)


def intercept(first):
    """Axis position after n rises is (n STRIDE + a + b DRAG**(n-1))/sqrt(2)."""
    position, speed = straight(first)
    b = (STEADY - speed) * TAIL / UNIT
    return position / UNIT - STRIDE - b, b


# Rational enclosures for the finite examples. Their use is checked in test_spare.py.
LOW = Q("2.41595051018458")
HIGH = Q("2.41595051018459")


def refute(states, length, horizon):
    """Check a pumping certificate for all uniform NFAs of this size.

    Accept the maximal word of the given length. Some splice of its accepting
    path must exceed the one-run cap at a length between 8 and horizon.
    """
    if not 0 < states <= length - 8 or length >= horizon:
        raise ValueError("need space for both shorter and longer words")
    score = floor(length * LOW - Q(".643"))
    # The extremal word scores at least 'score'. A spliced word of length k
    # is impossible if its score exceeds k * alpha - .265.
    budget = length * HIGH - Q(".265") - score
    saving = 1
    for q in range(1, states + 1):
        p = floor(q * LOW)
        if p != floor(q * HIGH):
            raise ArithmeticError("slope enclosure too wide")
        if ((horizon - length) // q) * (p + 1 - q * HIGH) <= budget:
            return False
        saving = min(saving, q * LOW - p)
    return ((length - 8) // states) * saving > budget


def corridor(horizon):
    """A deterministic monitor through horizon rises. State zero starts.

    Accept all paths staying between s_i - .22 and s_i + R. Every accepted
    path admits the same full diagonal flight with one initial run. A missing
    transition rejects. All live states accept.
    """
    if horizon <= 0:
        raise ValueError("need a positive horizon")
    # Round alpha down to within .001 / horizon. Find the smallest
    # denominator achieving another .049 / horizon by binary search.
    scale = 1000 * horizon
    target = Q(isqrt(floor((scale * STRIDE) ** 2 / 2)), scale)
    lower, upper = 0, scale
    while upper - lower > 1:
        mid = (lower + upper) // 2
        if abs(target.limit_denominator(mid) - target) * scale <= 49:
            upper = mid
        else:
            lower = mid
    p, q = target.limit_denominator(upper).as_integer_ratio()
    lo, hi = ceil(Q("-1.72") * q), floor(Q("-.36") * q)
    return {
        state: {step: state + step * q - p for step in (2, 3) if lo <= state + step * q - p <= hi}
        for state in [0, *range(lo, hi + 1)]
    }
