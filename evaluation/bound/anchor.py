"""Rejoin anywhere on a clear dry stone, down to binary64 position bits.

A finite displacement table covers every grid point near a chosen target.
See ANCHOR.md. Only use a route after checking its replay.
"""

from functools import cache, lru_cache
from itertools import product
from math import atan2, copysign, degrees, frexp, hypot
from subprocess import check_output

import numpy as np
from test_roofs import PLAN, number

N = 65536
K = 0.546000063419342
R = 0.2940000295639038 * 0.10000000149011612
SCALE = 10430.378350470453
SIN = np.sin(np.arange(N) / SCALE).astype("f").astype(float)
SIN[N // 2] = 0
PUSH = R * np.column_stack((SIN, np.roll(SIN, -N // 4)))


def proposals():
    # First two walk headings near south. Solve for the last heading
    # to make X travel close to zero. Quantization supplies the spread.
    rng = np.random.default_rng(0)
    for _ in range(5):
        a, b = rng.integers(-2500, 2501, (2, 1_000_000))
        x = (1 + K + K * K) * PUSH[a, 0] + (1 + K) * PUSH[b, 0]
        c = N // 2 + np.rint(SCALE * np.arcsin(x / R)).astype(int)
        yield a, b, c
    # Coarse translations. Turn back on the third tick.
    a, b = np.indices((16385, 40))
    a = a.ravel()
    yield a, a, a + N // 2 + b.ravel() - 20


def certify(a, b, c):
    u = PUSH[a]
    v = K * u + PUSH[b]
    w = K * v + PUSH[c]
    moves = np.stack((u, v, w), axis=1)
    # Avoid position rounding ties on *all* grids from 2^-53 up.
    q = moves * 2**54
    ok = (q != np.rint(q)).all(axis=(1, 2))
    ok &= (np.abs(moves) > 1.1e-7).all(axis=(1, 2))
    ok &= (w * w).sum(axis=1) < 0.00545**2
    m = moves[ok]
    lengths = np.linalg.norm(m, axis=2)
    assert np.all(lengths[:, :2] > 0.01) and np.all(lengths[:, 2] > 0.001)
    assert np.max(np.linalg.norm(np.cumsum(m, axis=1), axis=2)) < 0.076
    return (
        np.column_stack((a, b, c))[ok].astype("i"),
        m[:, :, 0].copy(),
        m[:256, :, 1].copy(),
    )


@cache
def catalogs():
    # Verify axis exchange and both signs, including table rounding.
    i = np.arange(N)
    assert np.array_equal(PUSH[-i], PUSH * [-1, 1])
    assert np.array_equal(PUSH[N // 4 - i], PUSH[:, ::-1])
    *small, large = [certify(*abc) for abc in proposals()]
    words = np.concatenate([t[0] for t in small])
    x = np.concatenate([t[1] for t in small])
    assert np.abs(x.sum(axis=1)).max() < 0.000002
    return (words, x), large


def steps(moves, bits):
    return np.rint(moves * 2**bits).astype("int64").sum(axis=1)


def nearest(values, target):
    i = np.searchsorted(values, target)
    if i and (i == len(values) or target - values[i - 1] < values[i] - target):
        i -= 1
    return i


@lru_cache(maxsize=4)
def coverage(bits):
    """Construct and check the three nested covers on one axis."""
    (small, x), (large, y, _) = catalogs()
    h, indices = np.unique(steps(x, bits), return_index=True)
    tiny = small[indices]
    fine = np.unique(np.abs(h))
    radius = int(np.diff(np.r_[0, fine]).max() // 2)
    # Cover every remaining integer by a difference of two small walks.
    pairs = np.full((radius + 1, 2), -1, dtype="i")
    for k in range(1, 33):
        if (pairs[1:, 0] >= 0).all():
            break
        diff = h[k:] - h[:-k]
        j = np.where(diff <= radius)[0]
        pairs[diff[j], 0] = j + k
        pairs[diff[j], 1] = j
    assert (pairs[1:, 0] >= 0).all()
    # One more 6-tick word covers a macroscopic interval.
    charge = steps(y, bits)
    coarse, idx = np.unique(np.abs(charge), return_index=True)
    assert np.diff(np.r_[0, coarse]).max() <= 2 * (fine[-1] + radius) + 1
    assert coarse[-1] >= 0.065 * 2**bits
    return (
        h,
        tiny,
        pairs,
        coarse,
        np.where((charge[idx] < 0)[:, None], -large[idx], large[idx]),
    )


@cache
def parities(bx, bz):
    _, (words, x, z) = catalogs()
    masks = zip(steps(x[: len(z)], bx) % 2, steps(z, bz) % 2)
    out = dict(zip(masks, words))
    assert len(out) == 4
    return out


def axis(bits, distance):
    """Units of two spacings. A reflection doubles the requested axis."""
    h, tiny, pairs, coarse, big = coverage(bits)
    i = nearest(coarse, abs(distance))
    empty = np.array([], dtype=int)
    if abs(distance) < abs(abs(distance) - coarse[i]):
        yield empty
    else:
        sign = -1 if distance < 0 else 1
        yield sign * big[i]
        distance -= sign * coarse[i]
    j = min(
        (nearest(h, distance), nearest(h, -distance)),
        key=lambda j: abs(abs(h[j]) - abs(distance)),
    )
    if abs(distance) < abs(abs(distance) - abs(h[j])):
        yield empty
    else:
        sign = -1 if (h[j] < 0) != (distance < 0) else 1
        yield sign * tiny[j]
        distance -= sign * h[j]
    if distance:
        a, b = pairs[abs(distance)]
        s = -1 if distance < 0 else 1
        yield s * tiny[a]
        yield -s * tiny[b]
    else:
        yield np.array([], dtype=int)
        yield np.array([], dtype=int)


def keys(word):
    if not len(word):
        return ["c"] * 3
    return [f"wc{-int(i % N) * 360 / N}" for i in word]


def align(p, target):
    """From a resting crouch to an exact standing start, before release."""
    bx, bz = bits = [53 - frexp(t)[1] for t in target]
    dist = [round((t - u) * 2**b) for t, u, b in zip(target, p, bits)]
    assert all(abs(t - u) <= 0.04 for t, u in zip(target, p))
    assert all(28 <= b <= 53 for b in bits)
    initial = parities(bx, bz)[dist[0] % 2, dist[1] % 2]
    route = keys(initial)
    a, b, c = PUSH[initial]
    v = K * a + b
    w = K * v + c
    for i in range(2):
        offset = sum(round(move[i] * 2 ** bits[i]) for move in (a, v, w))
        for word in axis(bits[i], (dist[i] - offset) // 2):
            for part in (word, N // 2 - word):
                route.extend(keys(N // 4 - part if i else part))
    return route


def target(x, z):
    # +/- .5 are grid boundaries. Back up the final cardinal or
    # diagonal steps to choose a waypoint in the interior.
    center = (x + 0.5, z + 0.5)
    dx, dz = (c if abs(c) == 0.5 else 0 for c in center)
    if not (dx or dz):
        return center, []
    n, t = (5, 0.7242963938673772) if dx and dz else (4, 0.7527245528447333)
    final = [f"wc{degrees(atan2(dx, -dz))}"] * n + ["c"] * 4
    return tuple(copysign(t, c) if abs(c) == 0.5 else c for c in center), final


def anchors(blocks):
    """Sufficient geometry for capture over an isolated support.

    Use a set of ordinary stone cubes from contacts.read(). A replay may
    still succeed elsewhere. Neighbors strictly below this floor are fine.
    """
    for stone in blocks:
        x, y, z = stone
        if all(
            (x + i, y + j, z + k) not in blocks
            for i, j, k in product((-1, 0, 1), (0, 1, 2), (-1, 0, 1))
            if (i, j, k) != (0, 0, 0)
        ):
            yield stone


def play(path, start, keys):
    raw = check_output(
        [PLAN, path, "--from", " ".join(start), "--replay", ",".join(keys)],
        text=True,
    )
    rows = [s.split() for s in raw.splitlines()]
    assert len(rows) == len(keys) and all(s[7] == "1" for s in rows)
    last = rows[-1]
    return last[1:10] + last[11:]


def pos(state):
    return number(state[0]), number(state[2])


def choices(state):
    # Holding back kills sprint. Face near our velocity, preferring
    # the closest heading within a quadrant of the compass.
    angle = degrees(atan2(-number(state[3]), number(state[5]))) % 360
    base = int(angle // 90) * 90
    first = base + max(0, min(60, angle - base - 15))
    # In a quadrant each component varies by less than one .05 nudge.
    # At most one yaw per axis can land inside the last millionth.
    for yaw in sorted((first, first + 15, first + 30), key=lambda y: abs(y - angle)):
        yield f"sc{yaw}"


def brake(path, player, stone):
    """Stay on this stone while shedding arbitrary incoming momentum."""
    x, y, z = stone

    def inside(state):
        a, b = pos(state)
        return (
            abs(a - (x + 0.5)) <= 0.799999
            and abs(b - (z + 0.5)) <= 0.799999
            and number(state[1]) == y + 1
            and state[6] == "1"
        )

    assert inside(player)
    assert hypot(number(player[3]), number(player[5])) <= 0.395
    route = []
    for _ in range(5):
        for key in choices(player):
            after = play(path, player, [key])
            if inside(after):
                player = after
                route.append(key)
                break
        else:
            raise AssertionError("no safe brake")
    assert hypot(number(player[3]), number(player[5])) < 0.0192
    # Both components of the next push exceed every residual speed.
    a, b = pos(player)
    yaw = (90 if a > x + 0.5 else 0) if b <= z + 0.5 else (180 if a > x + 0.5 else -90)
    stop = [f"wac{yaw}"] + ["c"] * 4
    return route + stop, play(path, player, stop)


def reset(path, player, stone):
    """Given a --from state over the stone, produce and verify the reset."""
    x, y, z = stone
    goal, last = target(x, z)

    def settled(state):
        return number(state[3]) ** 2 + number(state[5]) ** 2 < 0.003**2 and state[
            6:9
        ] == ["1", "0", "0"]

    wait, state = brake(path, player, stone)
    assert settled(state)
    dx, dz = (t - a for t, a in zip(goal, pos(state)))
    n = round(hypot(dx, dz) * (1 - K) / R)
    assert n <= 23
    aim = [f"wc{-degrees(atan2(dx, dz))}"] * n + ["c"] * 5
    state = play(path, state, aim)
    assert settled(state)
    word = align(pos(state), goal) + last + ["x0"]
    final = play(path, state, word)
    assert pos(final) == (x + 0.5, z + 0.5) and number(final[1]) == y + 1
    assert final[3:] == [
        "0",
        "-4633058300709086167",
        "0",
        "1",
        "0",
        "0",
        "0:0:0:0:0:0:0:0:-:-",
    ]
    return wait + aim + word, final
