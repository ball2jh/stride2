"""Exact filters for composing free paths through a static world of full cubes.

A mask is a set of cells that have to be absent, relative to the current
stone. It covers the swept player on every tick. See CLEARANCE.md.
"""

from collections import defaultdict
from functools import cache
from itertools import combinations, product
from math import ceil, floor

import numpy as np
from bends import Leg
from freepaths import AIR, JUMP, TIMES, Q, bounds, flight, free
from schedules import hull
from separate import UNIT
from test_freepaths import RISE, SCALE, STATES, transitions, verify

# Enclose horizontal positions in billionths. States use millionths.
GRID = 10**9
PAD = 801000000
ORIGIN = (0, 0, 0)
REST = (0, 0, 0, 0)


def tracks(n, first, batch, **options):
    """All trajectories in the batch, including every possible touchdown."""
    words = verify(flight(n, first), batch, **options)
    paths = []
    for word, (src, center, dst) in zip(words, batch, strict=True):
        row = []
        for j in range(2):
            p, v = [Q(z, SCALE) for z in src[j::2]]
            path = [p] if first else []
            for i, uv in enumerate(word):
                k, r = JUMP if i == int(not first) else AIR
                a = v + uv[j] * Q(r, UNIT)
                p += a
                v = Q(k, 1000) * a
                path.append(p)
            assert p == Q(dst[j], SCALE) + center[j]
            assert v == Q(dst[j + 2], SCALE)
            path.append(p + v)
            row.append([floor(GRID * d) for d in path])
        paths.append(row)
    arr = np.array(paths, dtype="int64")
    box = np.stack([arr.min(0), arr.max(0) + 1])
    box[0, :, -1] -= 26000000
    box[1, :, -1] += 26000000
    return box


@cache
def vertices():
    """Each vertex gets one enclosure covering all incoming states."""
    batches = defaultdict(set)
    for first, n, src, dst, end in transitions():
        batches[first, n, dst].add((src, dst, end))
    data = {}
    for (first, n, dst), batch in batches.items():
        v = tracks(n, first, sorted(batch))
        for sx, sz in product((-1, 1), repeat=2):
            for s in (0, 1):
                a = v[:, [s, 1 - s]] * np.array([sx, sz])[None, :, None]
                key = first, n, (sx * dst[s], sz * dst[1 - s])
                data[key] = np.sort(a, axis=0)
    return data


def mixtures(n, x, z, first):
    # Every point is in some triangle. Use the first enclosure that works.
    for a, b, c in combinations(hull(free(n)), 3):
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        r = (x - a[0]) * (c[1] - a[1]) - (z - a[1]) * (c[0] - a[0])
        s = (b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0])
        if d >= r + s and min(r, s) >= 0:
            terms = ((a, d - r - s), (b, r), (c, s))
            box = sum(vertices()[first, n, k] * w for k, w in terms)
            yield np.stack([box[0] // d, -(-box[1] // d)])


@cache
def sweeps(h):
    # Same full-cube rows at every legal translation in the build range.
    n = TIMES[h]

    def rows(low, high):
        return range(floor(low) + 1, ceil(high + 2.801))

    result = None
    for base in range(-64, 320):
        if not -64 <= base + h <= 319:
            continue
        origin = base + 1
        y, v = origin, 0.41999998688697815
        sweep = []
        for i in range(1, n + 1):
            assert abs(v) > 0.003
            before = y
            if i == n:
                assert y > origin + h and y + v < origin + h
                y += origin + h - y
                assert y == origin + h
            else:
                y += v
                v = (v - 0.08) * 0.9800000190734863
                assert y > origin or i >= 12
            a, b = before - origin, y - origin
            sweep.append((rows(min(a, b), max(a, b)), rows(b, b)))
        if result is not None:
            assert result == sweep
        result = sweep
    return result


def span(lo, hi):
    return range(-((PAD - int(lo)) // GRID), (int(hi) + PAD) // GRID + 1)


def cells(h, box):
    """Vertical first, then cover either order of horizontal movement."""
    out = set()
    for t, (vertical, horizontal) in enumerate(sweeps(h)):
        lo, hi = box[:, :, t]
        out.update(product(span(lo[0], hi[0]), vertical, span(lo[1], hi[1])))
        a = np.minimum(lo, box[0, :, t + 1])
        b = np.maximum(hi, box[1, :, t + 1])
        out.update(product(span(a[0], b[0]), horizontal, span(a[1], b[1])))
    return out


def corners(low, high):
    # Every prelanding representative satisfies |v+p/5| <= .007.
    for x, z, a, b in product(
        (low, high), (-760000, 760000), (-7000, 7000), (-7000, 7000)
    ):
        yield x, z, -x // 5 + a, -z // 5 + b


def adjacent(z, first):
    # The final sweep of the preceding mask excluded the high face.
    # Work in a frame where this places x at most .20 before touchdown.
    sources = [REST] if first else list(corners(-760000, 200000))
    dst = tuple(Q(u * 46, 100) for u in RISE[1, 1])
    if not z:
        dst = dst[0], 0, dst[2], 0
    batch = [(p, (1, z), dst) for p in sources]

    def propose(m, rhs):
        # The same affine projection as in test_freepaths, followed by
        # projection within that space onto the second move's face bound.
        leg = Leg.from_ticks((() if first else (AIR,)) + (JUMP, AIR))
        a = np.zeros(m.shape[1])
        a[: len(leg.here)] = np.array(leg.here, float) * float(leg.carry)
        b = np.array(
            [0.195 - (p[0] + float(leg.carry) * p[2]) / SCALE for p in sources]
        )
        inverse = m.T @ np.linalg.inv(m @ m.T)
        v = a - inverse @ (m @ a)
        z = inverse @ rhs
        for _ in range(300):
            c = z / np.maximum(1, np.linalg.norm(z, axis=2) / 0.99)[:, :, None]
            u = 2 * c - z
            u += inverse @ (rhs - m @ u)
            u[:, :, 0] -= np.maximum(0, u[:, :, 0] @ a - b)[:, None] * v / (a @ v)
            if np.linalg.norm(u, axis=2).max() < 0.999:
                return np.rint(u * 10**8).astype(np.int64).tolist()
            z += u - c
        raise AssertionError("no proposal")

    obstacle = cells(1, tracks(9, first, batch, propose=propose))
    # Which face was clear at the previous landing can depend on the
    # incoming route. Reserve room for both choices on a diagonal.
    if z:
        obstacle |= {(z, h, x) for x, h, z in obstacle}
    return obstacle


@cache
def settle(x, z, first):
    # Reach center at rest. On deeper drops wait there in the air.
    sources = (
        [REST] if first else sorted({s for f, _, s, _, _ in transitions() if not f})
    )
    return tracks(13 + x, first, [(s, (x, z), REST) for s in sources])


def underneath(h, first):
    # Choose which side to leave by current position. Aim for the
    # average of four states obtained from headings (+/-3,2) in a
    # rotated frame. Keep the two escape directions separate.
    sources = [REST] if first else list(corners(0, 760000))
    u, v = STATES[12, 3, 2]
    dst = Q(-u[1] - v[1], 2), 0, Q(-u[3] - v[3], 2), 0
    box = tracks(TIMES[h], first, [(p, (0, 0), dst) for p in sources])
    obstacle = cells(h, box)
    return obstacle | {(-x, y, z) for x, y, z in obstacle}


@cache
def resets(step):
    """Finish over the center at rest. The next jump can use its opening."""
    x, h, z = step
    a, b = sorted((abs(x), abs(z)))
    return (b == 1 and h < 0) or ((a, b) == (1, 2) and h <= -2)


@cache
def canonical(x, h, z, first):
    n = TIMES[h]
    if not x and h:
        if h >= -3:
            return None
        m = underneath(h, first)
    elif x == 1 and h == 1:
        m = adjacent(z, first)
    elif resets((x, h, z)):
        tr = settle(x, z, first)
        m = cells(h, np.pad(tr, ((0, 0), (0, 0), (0, n - 13 - x)), mode="edge"))
    else:
        for tr in mixtures(n, x, z, first):
            m = cells(h, tr)
            if ORIGIN not in m and (x, h, z) not in m:
                break
        else:
            raise AssertionError((x, h, z, first))
    assert ORIGIN not in m and (x, h, z) not in m
    return frozenset(m)


@cache
def mask(step, first=False):
    x, h, z = step
    if h not in TIMES or (x, z) not in free(TIMES[h]):
        return None
    a, b = abs(x), abs(z)
    swap = a < b
    m = canonical(max(a, b), h, min(a, b), first)
    if m is None:
        return None
    sx, sz = (-1 if x < 0 else 1), (-1 if z < 0 else 1)
    return frozenset(
        (sx * (j if swap else i), y, sz * (i if swap else j)) for i, y, j in m
    )


def clear(sites, source, step, first):
    x, y, z = source
    m = mask(step, first)
    return m is not None and all((x + i, y + h, z + j) not in sites for i, h, j in m)


def solve(stones, start, goal):
    stones = set(stones)
    if any(y < -64 or y > 319 for _, y, _ in stones):
        raise ValueError("outside build range")
    return bounds(stones, start, goal, clear=clear, reset=resets)
