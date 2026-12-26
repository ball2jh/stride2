"""All incoming horizontal states taking a fixed tape through finite walls.

Exact rational projection. Each tick specifies a push vector and a common
nonnegative drag. Obstacles are open rectangles already enlarged by body
radius. Start clear. Sweep the larger requested component first, X on ties.
A clipped axis loses its speed iff the overshoot is at least the tolerance.
A gate asks for the center in a closed box after a given tick.

The only unknowns are the initial x, z, vx, vz. Each position is affine
in its own two unknowns. Impact overwrites the position, even on a soft
clip. Until its first speed loss each velocity has the same coefficient
on its initial speed (the product of drags). Hence the only mixed tests,
from order, compare vx + vz or vx - vz to constants. Projecting the
position bounds leaves two speed intervals cut by two diagonal strips.
Each branch is exactly two position envelopes over a velocity octagon.

There are O(T^6) nonempty pieces for T ticks on full cubes, independent
of the number of walls. Assume bounded starting intervals, drags <= d < 1
and a fixed tolerance. Before any clip, p + A*v + b has bounded width
since A <= 1/(1-d). Faces lie on two translates of the integers. Only
O(1) face and gate thresholds per tick can cut this interval. This gives
O(T) lines per axis. After a soft clip p is replaced by a face. For each
last clip time and current time only O(1) face *differences* can matter,
by the same width bound. That gives O(T^2) scalar speed cuts. After a
speed-killing collision the whole axis is constant on the branch.

Order contributes O(T) diagonals and, if only one speed survives, O(T^2)
scalar cuts (the other speed depends only on its last stop time). Add
the O(T^2) crossings between position lines on each axis. These lines
partition the speed plane into O(T^4) cells including edges and points.
In each cell the position lines have fixed order, so O(T^2) position
cells suffice. Every test is constant on each such product, including
equality decisions. At fixed incoming speeds only O(T^2) cells remain.
These count regions for one tape, not runtime or the number of tapes.

This is not game pruning. There is no rounding, epsilon overlap, tiny
movement suppression, speed cutoff, sprint decision, sneak or step retry.
The tape must supply any effects of vertical motion on walls and pushes.
"""

from dataclasses import dataclass
from fractions import Fraction as Q
from itertools import product


def project(lower, upper):
    """Eliminate y from lower(x) <= y <= upper(x), keeping open boundaries."""
    lo = hi = None
    for (a, b, strict), (c, d, open_) in product(lower, upper):
        # (a - c) x <= d - b
        gap, slope, excluded = d - b, a - c, strict or open_
        if slope == 0:
            if gap < 0 or (gap == 0 and excluded):
                return None
        elif slope > 0:
            cut = (-Q(gap, slope), excluded)
            hi = cut if hi is None else max(hi, cut)
        else:
            cut = (Q(gap, slope), excluded)
            lo = cut if lo is None else max(lo, cut)
    return lo, hi


def intersect(interval, cuts):
    # Store upper endpoints negated so max always selects the tighter bound.
    if cuts is None:
        return None
    (a, s), (b, t) = out = tuple(
        max(old, cut) if cut is not None else old
        for old, cut in zip(interval, cuts, strict=True)
    )
    if a + b < 0 or (a + b == 0 and not (s or t)):
        return out


def middle(interval):
    return Q(interval[0][0] - interval[1][0], 2)


def between(lines, v):
    return Q(
        max(a * v + b for a, b, _ in lines[0]) + min(a * v + b for a, b, _ in lines[1]),
        2,
    )


def replace(pair, i, item):
    return (item, pair[1]) if i == 0 else (pair[0], item)


@dataclass(frozen=True)
class Region:
    positions: tuple  # Per axis, lower and upper lines over the initial speed.
    speeds: tuple  # Per axis, lower and negated upper endpoints.
    diagonal: tuple = ((), ())  # Bounds on vz over vx.

    @classmethod
    def box(cls, x, z, vx, vz):
        if any(lo > hi for lo, hi in (x, z, vx, vz)):
            raise ValueError("empty input")
        return cls(
            tuple((((0, lo, False),), ((0, hi, False),)) for lo, hi in (x, z)),
            tuple(((lo, False), (-hi, False)) for lo, hi in (vx, vz)),
        )

    def velocity_domain(self):
        (lo, s), (hi, t) = self.speeds[1]
        lines = (self.diagonal[0] + ((0, lo, s),), self.diagonal[1] + ((0, -hi, t),))
        return intersect(self.speeds[0], project(*lines)), lines

    def sample(self):
        interval, lines = self.velocity_domain()
        vx = middle(interval)
        vz = between(lines, vx)
        return between(self.positions[0], vx), between(self.positions[1], vz), vx, vz

    def contains(self, point):
        x, z, vx, vz = point
        for lines, y, v in zip(
            (*self.positions, self.diagonal), (x, z, vz), (vx, vz, vx)
        ):
            for sign, group in zip((1, -1), lines):
                for a, b, strict in group:
                    gap = sign * (y - a * v - b)
                    if gap < 0 or (gap == 0 and strict):
                        return False
        for v, interval in zip((vx, vz), self.speeds):
            for y, (bound, strict) in zip((v, -v), interval):
                if y < bound or (y == bound and strict):
                    return False
        return True

    def cut(self, i, a, b, c, strict):
        """a*p_i + b*v_i <= c. Axis 2 denotes a*vz + b*vx <= c."""
        positions, speeds, diagonal = self.positions, self.speeds, self.diagonal
        if a:
            j = int(a > 0)
            line = (-Q(b, a), Q(c, a), strict)
            lines = diagonal if i == 2 else positions[i]
            extended = replace(lines, j, lines[j] + (line,))
            if i == 2:
                diagonal = extended
            else:
                positions = replace(positions, i, extended)
                # Only comparisons involving the new line are missing.
                bounds = intersect(
                    speeds[i],
                    project((line,), lines[1])
                    if j == 0
                    else project(lines[0], (line,)),
                )
                if bounds is None:
                    return None
                speeds = replace(speeds, i, bounds)
        elif b:
            j = int(b > 0)
            bounds = intersect(
                speeds[i], replace((None, None), j, (-Q(c, abs(b)), strict))
            )
            if bounds is None:
                return None
            speeds = replace(speeds, i, bounds)
        else:
            return self if c > 0 or (c == 0 and not strict) else None
        result = Region(positions, speeds, diagonal)
        if diagonal == ((), ()) or result.velocity_domain()[0] is not None:
            return result


def split(region, conditions):
    """Partition by a conjunction. A failed conjunction can leave several pieces."""
    yes = region
    rest = []
    for i, a, b, c, strict in conditions:
        part = yes.cut(i, a, b, c, strict)
        if part is None:
            return None, [region]
        other = yes.cut(i, -a, -b, -c, not strict)
        if other is not None:
            rest.append(other)
            yes = part
    return yes, rest


@dataclass(frozen=True)
class Axis:
    # p = live*p0 + carry*v0 + offset, v = scale*v0 + speed
    live: int = 1
    carry: Q = 0
    offset: Q = 0
    scale: Q = 1
    speed: Q = 0

    def pushed(self, push):
        return Axis(self.live, self.carry, self.offset, self.scale, self.speed + push)

    def free(self, drag):
        return Axis(
            self.live,
            self.carry + self.scale,
            self.offset + self.speed,
            self.scale * drag,
            self.speed * drag,
        )

    def test(self, i, sign, limit, strict=False):
        return (
            i,
            sign * self.live,
            sign * self.carry,
            sign * (limit - self.offset),
            strict,
        )

    def at(self, p, v):
        return self.live * p + self.carry * v + self.offset, self.scale * v + self.speed


def slide(region, state, i, walls, drag, tol):
    old, other = state[i], state[1 - i]
    end = old.free(drag)
    left = [region]
    for sign in (1, -1):
        for wall in sorted(walls, key=lambda w: sign * w[i][int(sign < 0)]):
            face = wall[i][int(sign < 0)]
            lo, hi = wall[1 - i]
            enters = (
                old.test(i, sign, face),
                end.test(i, -sign, face, True),
                other.test(1 - i, -1, lo, True),
                other.test(1 - i, 1, hi, True),
            )
            remaining = []
            for current in left:
                hit, miss = split(current, enters)
                remaining.extend(miss)
                if hit is not None:
                    stop, soft = split(hit, (end.test(i, -sign, face + sign * tol),))
                    if stop is not None:
                        yield stop, replace(state, i, Axis(0, 0, face, 0, 0))
                    for kept in soft:
                        yield (
                            kept,
                            replace(state, i, Axis(0, 0, face, end.scale, end.speed)),
                        )
            left = remaining
    for free in left:
        yield free, replace(state, i, end)


def sweep(region, state, first, walls, drag, tol):
    for part, half in slide(region, state, first, walls, drag, tol):
        yield from slide(part, half, 1 - first, walls, drag, tol)


def order(state, sign, side, strict):
    # sign*(dx + side*dz) <= 0
    x, z = state
    c = -sign * (x.speed + side * z.speed)
    if not z.scale:
        return 0, 0, sign * x.scale, c, strict
    if not x.scale:
        return 1, 0, sign * side * z.scale, c, strict
    assert x.scale == z.scale
    return 2, sign * side * z.scale, sign * x.scale, c, strict


def advance(region, state, push, drag, walls, tol):
    if drag < 0 or tol < 0:
        raise ValueError("negative drag or tolerance")
    requested = tuple(a.pushed(u) for a, u in zip(state, push, strict=True))
    # If both orders agree, the velocity diagonal need never be cut.
    for part, x_first in sweep(region, requested, 0, walls, drag, tol):
        for cell, z_first in sweep(part, requested, 1, walls, drag, tol):
            if x_first == z_first:
                yield cell, x_first
                continue
            # Z wins iff the sum and difference have opposite, nonzero signs.
            left = [cell]
            for sign in (1, -1):
                remaining = []
                for old in left:
                    z, rest = split(
                        old,
                        (
                            order(requested, sign, 1, True),
                            order(requested, -sign, -1, True),
                        ),
                    )
                    if z is not None:
                        yield z, z_first
                    remaining.extend(rest)
                left = remaining
            for x in left:
                yield x, x_first


def pullback(region, tape, tolerance=0):
    """Return disjoint incoming regions and affine final states.

    Each tick is (push, drag, walls, gate). Rectangles are pairs of intervals.
    Gate may be None. Use integers or Fractions throughout.
    """
    active = [(region, (Axis(), Axis()))]
    for push, drag, walls, gate in tape:
        result = []
        for previous, start in active:
            for cell, state in advance(previous, start, push, drag, walls, tolerance):
                if gate is not None:
                    for i, (lo, hi) in enumerate(gate):
                        cell = cell.cut(*state[i].test(i, -1, lo))
                        if cell is not None:
                            cell = cell.cut(*state[i].test(i, 1, hi))
                        if cell is None:
                            break
                if cell is not None:
                    result.append((cell, state))
        active = result
    return active
