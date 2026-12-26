"""Compile a library of sprint jumps. All states are just before landing.

See CRUISE.md for clearance, position and velocity error budgets.
"""

from functools import cache, lru_cache
from heapq import heappop, heappush
from itertools import pairwise, product

import numpy as np
from anchor import SCALE, SIN, N
from freepaths import TIMES, free
from relay import AIR, GROUND
from test_freepaths import RISE, STATES

SIGNS = tuple(product((-1, 1), repeat=2))
ZERO = (0, 0, 0, 0)
GOALS = [
    (n, x, z)
    for n in TIMES.values()
    for x, z in sorted(free(n))
    if x >= z >= 0 and (x >= 2 or (n == 12 and x))
]
ORIENT = tuple((u, v, swap) for u, v in SIGNS for swap in (False, True))


def turn(orientation, a, b):
    u, v, swap = orientation
    return (u * b, v * a) if swap else (u * a, v * b)


def rotate(r, state):
    return turn(r, *state[:2]) + turn(r, *state[2:])


def templates(n, x, z, first):
    """Adapt the extremal states to intermediate displacements."""
    if n == 9:
        options = (
            [STATES[9, 2, 2][0]]
            if first
            else [*RISE.values(), (-620000, -620000, 123000, 123000)]
        )
        for p, q, u, v in options:
            yield p, q * z // 2, u, v * z // 2 if z else 2000
    elif (n, x, z) in STATES:
        yield STATES[n, x, z][int(not first)]
    elif (n, x, z) in [(15, 4, 0), (19, 5, 0)]:
        a, _, b, _ = STATES[n, x, 1][int(not first)]
        yield a, 0, b, 2000
    elif n == 12 and x == 3:
        a, b, u, v = STATES[n, 3, 2][int(not first)]
        yield a, b * z // 2, u, v * z // 2 if z else 1000
    elif n == 12:
        yield -200000 * x, -200000 * z, 45000 * x, 45000 * z or 1000
    else:
        yield (
            max(-170000 * x, -700000),
            max(-170000 * z, -700000),
            min(34000 * x, 135000),
            min(34000 * z, 135000) or 2000,
        )


def sources():
    return sorted(
        {
            rotate(r, t)
            for g in GOALS
            for first in (True, False)
            for t in templates(*g, first)
            for r in ORIENT
        }
    )


@cache
def response(n, first):
    drag = [AIR] * (not first) + [GROUND] + [AIR] * (n - 2)
    a, b = 0, 1
    w = []
    for r in reversed(drag):
        a, b = 1 + r * a, r * b
        w.append((a, b))
    return np.array(w[::-1]).T


def aim(n, first, src, dst, targ, rng):
    # Batched damped Gauss-Newton on continuous headings. Fit all
    # positions and velocities, then quantize for the independent check.
    w = response(n, first)
    mat = w * 0.026
    mat[:, int(not first)] = w[:, int(not first)] * 0.3274
    wanted = targ.copy()
    wanted[:, 0] += dst - src[:, 0]
    wanted -= w[:, 0, None] * src[:, 1:2]
    mat[1] *= 8
    wanted[:, 1] *= 8
    fitted = np.zeros((len(src), mat.shape[1]), float)
    todo = np.arange(len(src))
    q = (
        rng.normal(0, 1, (len(todo), mat.shape[1]))
        + np.angle(wanted[:, 0, 0] + 1j * wanted[:, 0, 1])[:, None]
    )
    for _ in range(25):
        ux = np.cos(q)
        uz = np.sin(q)
        h = np.stack((ux, uz), axis=2)
        dx = (wanted[todo] - mat @ h).reshape(len(q), 4)
        done = abs(dx).max(axis=1) < 2e-6
        if done.any():
            fitted[todo[done]] = q[done]
            todo = todo[~done]
            q = q[~done]
            ux = ux[~done]
            uz = uz[~done]
            dx = dx[~done]
            if not len(todo):
                break
        jac = np.stack((-mat * uz[:, None], mat * ux[:, None]), axis=2).reshape(
            len(q), 4, -1
        )
        J = jac.transpose(0, 2, 1)
        y = J @ np.linalg.solve(jac @ J + 0.000001 * np.eye(4), dx[:, :, None])
        q += np.clip(y[:, :, 0], -1, 1)
    return np.rint(fitted * N / (2 * np.pi)).astype("int64") % N


def check(src, dst, targ, n, first, idx):
    # Movement in the first octant. Test the actual quantized thrusts
    # with the same order of additions as Stride and Minecraft.
    p = src[:, 0].copy()
    v = src[:, 1].copy()
    ok = np.ones(len(p), dtype=bool)
    for j, code in enumerate(idx.T):
        tick = j - 1 + first
        if tick == 0:
            z = SIN[code]
            xx = SIN[(code + N // 4) % N]
            ray = np.stack((xx, z), axis=1)
            v = v + ray * 0.2 + ray * (0.1300000101327896 * 0.9800000190734863)
        else:
            u = SIN[code - N // 8] * (0.025999998673796654 * 0.7071067094802856)
            w = SIN[(code + N // 8) % N] * (0.025999998673796654 * 0.7071067094802856)
            v = v + np.stack((w - u, w + u), axis=1)
        p += v
        v *= GROUND if tick == 0 else AIR
        ok &= (abs(v).min(axis=1) > 0.000045) & ((v * v).sum(axis=1) > 0.00306**2)
        if n == 9 and 0 <= tick <= 1:
            ok &= (dst[:, 0] - p[:, 0]) > 0.83
        if n > 12 and tick >= 10:
            ok &= p[:, 0] > 0.83
        ok &= ((p > -1.16) & (p < dst + 1.16)).all(axis=1)
    dp = p - dst - targ[:, 0]
    dv = v - targ[:, 1]
    ok &= (abs(dp).max(axis=1) < 0.00025) & (abs(dv).max(axis=1) < 0.00002)
    return ok, dp, dv


def group(n, first, states, rng):
    tasks = []
    for _, x, z in (g for g in GOALS if g[0] == n):
        goals = list(templates(n, x, z, first))
        for state in states:
            choices = goals
            if n == 9 and not first:
                head = 2 * (state[2] < 0) + (state[3] < 0)
                choices = goals[head : head + 1] + goals[:head] + goals[head + 1 :]
            for sx, sz in SIGNS:
                tasks.append(((x, z), state, choices, (sx, sz)))
    dest = np.array([d for d, _, _, _ in tasks])
    src = np.array([s for _, s, _, _ in tasks]).reshape(-1, 2, 2) / 1e6
    sign = np.array([s for *_, s in tasks])
    todo = np.arange(len(src))
    table = {}
    for attempt in range(24):
        if not len(todo):
            break
        end = [tasks[i][2][attempt % len(tasks[i][2])] for i in todo]
        targ = np.array(end).reshape(-1, 2, 2) / 1e6
        targ[:, 0] += 0.0015 * sign[todo]
        idx = aim(n, first, src[todo], dest[todo], targ, rng)
        ok, dp, dv = check(src[todo], dest[todo], targ, n, first, idx)
        for j in np.where(ok)[0]:
            d, s, _, (sx, sz) = tasks[todo[j]]
            table[(n, d, s, sx, sz)] = (
                end[j],
                tuple(idx[j].tolist()),
                tuple((dp[j] + 0.0015 * sign[todo[j]]).tolist()),
                tuple(dv[j].tolist()),
            )
        todo = todo[~ok]
    if len(todo):
        raise AssertionError((n, first, len(todo)))
    return table


LETTERS = tuple(
    sorted(
        {
            (a, h, b)
            for h, n in TIMES.items()
            for a, b in free(n)
            if max(abs(a), abs(b)) >= (1 if h == 0 else 2)
        }
    )
)


@cache
def orient(step):
    x, h, z = step
    sx = 1 if x >= 0 else -1
    sz = 1 if z >= 0 else -1
    swap = abs(z) > abs(x)
    rev = (sz, sx, True) if swap else (sx, sz, False)
    return TIMES[h], turn(rev, x, z), rev, (sx, sz, swap)


def clear(blocks, start, end):
    """Sufficient clearance for *every* approach in the table."""
    x, y, z = start
    a, b, c = end
    return not any(
        (i, j, k) not in (start, end) and (i, j, k) in blocks
        for j in range(min(y, b) + 1, y + 5)
        for i in range(min(x, a) - 1, max(x, a) + 2)
        for k in range(min(z, c) - 1, max(z, c) + 2)
    )


def route(blocks, start, goal):
    """Shortest certified jump sequence. Other jumps can be faster."""
    sites = set(blocks)
    if start not in sites or goal not in sites:
        raise ValueError("missing endpoint")
    if start != (0, 0, 0) or any(
        not -64 <= p[1] <= 319 or any(type(v) is not int for v in p) for p in sites
    ):
        raise ValueError("expected integer cubes in build range and spawn at origin")
    dist = {start: 0}
    prev = {start: None}
    q = [(0, start)]
    while q:
        t, p = heappop(q)
        if dist[p] != t:
            continue
        if p == goal:
            path = []
            while p is not None:
                path.append(p)
                p = prev[p]
            if len(path) > 1_000_001:
                raise ValueError("path exceeds the controller's roundoff guarantee")
            return t, path[::-1]
        x, y, z = p
        for a, b, c in LETTERS:
            u = (x + a, y + b, z + c)
            if u in sites and t + TIMES[b] < dist.get(u, 10**18) and clear(sites, p, u):
                dist[u] = t + TIMES[b]
                prev[u] = p
                heappush(q, (dist[u], u))
    return None


def vertical(h):
    for base in range(-64, 320):
        if not -64 <= base + h <= 319:
            continue
        target = base + h + 1
        y = base + 1
        v = 0.41999998688697815
        for i in range(1, TIMES[h] + 1):
            assert abs(v) > 0.003
            if i == TIMES[h]:
                assert y > target + 0.001 and y + v < target - 0.001
                assert y + (target - y) == target
            else:
                y += v
                assert y < base + 2.26
                if i >= 3:
                    assert y > target + 0.001
                if i < 12:
                    assert y > base + 1.001
                v = (v - 0.08) * 0.9800000190734863


def symmetry():
    """Check every emitted heading survives the binary32 yaw lookup.
    Both thrusts transform by the same signed coordinate permutation.
    """
    index = np.arange(N)
    radians = (index * 360 / N).astype("f") * np.float32(0.017453292)
    assert np.array_equal(index, (radians.astype(float) * SCALE + 0.5).astype(int))
    air = 0.025999998673796654 * 0.7071067094802856
    x = SIN[(index + N // 4) % N]
    z = SIN[index]
    u = SIN[index - N // 8] * air
    w = SIN[(index + N // 8) % N] * air
    for r in ORIENT:
        sign, rot = rotation(r)
        j = (rot + sign * index) % N
        for a, b in ((x, z), (w - u, w + u)):
            c, d = turn(r, a, b)
            assert np.array_equal(c, a[j]) and np.array_equal(d, b[j])


def compile_words():
    table = {}
    symmetry()
    states = sources()
    assert max(max(abs(x), abs(z)) for x, z, _, _ in states) <= 760000
    assert max(max(abs(x + u), abs(z + v)) for x, z, u, v in states) < 700000
    rng = np.random.default_rng(120)
    for h, n in TIMES.items():
        vertical(h)
        for first in (True, False):
            w = response(n, first)
            assert w[0, 0] < 8 and w[1, 0] < 0.29
            table.update(group(n, first, [ZERO] if first else states, rng))
    return table


def rotation(r):
    a, b, swap = r
    sign = a * b * (-1 if swap else 1)
    rot = b * (N // 4) if swap else (0 if a > 0 else N // 2)
    return sign, rot


@lru_cache(maxsize=16384)
def keys(r, word, first):
    sign, rot = rotation(r)
    return ",".join(
        ("wrj" if launch else "war")
        + str((rot + sign * i - (N // 4 if launch else N // 8)) % N * 360 / N)
        for j, i in enumerate(word)
        for launch in (j == int(not first),)
    )


def emit(table, steps):
    """Yield keys through prelanding and the expected relative state.

    Append one terminal air input. All earlier touchdown moves are
    included at the start of the following word.
    """
    state = ZERO
    x = z = u = v = 0.0
    height = 0
    for i, step in enumerate(steps):
        height += step[1]
        if i >= 1_000_000 or not -64 <= height <= 319:
            raise ValueError("length or elevation")
        n, d, rev, r = orient(step)
        sx, sz = turn(rev, -1 if x >= 0 else 1, -1 if z >= 0 else 1)
        end, word, dp, dv = table[n, d, rotate(rev, state), sx, sz]
        a, b = turn(r, *dp)
        c, e = turn(r, *dv)
        w = response(n, i == 0)
        x += float(w[0, 0]) * u + a
        z += float(w[0, 0]) * v + b
        u = float(w[1, 0]) * u + c
        v = float(w[1, 0]) * v + e
        state = rotate(r, end)
        yield (
            keys(r, word, i == 0),
            (
                state[0] * 1e-6 + x,
                state[1] * 1e-6 + z,
                state[2] * 1e-6 + u,
                state[3] * 1e-6 + v,
            ),
        )


def inputs(table, path):
    if len(path) < 2:
        return ""
    steps = ((a - x, b - y, c - z) for (x, y, z), (a, b, c) in pairwise(path))
    return ",".join(word for word, _ in emit(table, steps)) + ",war-45"
