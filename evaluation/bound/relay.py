"""Compile actual key sequences for arbitrary concatenations of isolated jumps.

Start at rest at the center of a stone at (0,0,0). Choose any OPENING,
then any letters of STEPS keeping all heights in [-64,319]. No other
blocks. Each step gives (dx,dy,dz). X strictly increases. See test_relay
for the independent replay and how to stream a million jumps.

Each step has four words. Their reference flights start at the center
with speed U and finish .012 either side of each target coordinate,
restoring U. Select the signs opposite the current position error.
No knowledge of the next block after the target is needed.

Certificate for Stride's dry full-cube tick
-------------------------------------------
calibrate() checks all the constants used below on one isolated pair.
Every key holds forward and sprint, every jump releases jump on move 2.
Standing, no wall hits and ordinary stone suffice to decouple all other
memory. Air and ground pushes are fixed. Relative to the reference,
incoming speed error w induces final speed error B*w and displacement
error A*w, up to rounding. B is the product of drags and A is the sum
of the prefix products, including 1 and excluding B.

Maintain errors below .03 in place and .00005 in speed on each axis.
During a flight the speed difference stays below .000051. The reference
has vx > .005 and |vz| > .00008 after every move. Thus no speed cutoff,
tiny snap, suppression of a clipped move, or reversal of X can occur.
Position differs by less than .031 at every move (A < 7). The horizontal
sweep cannot meet an earlier or later stone, at least two blocks farther
in X. The references keep .1 beyond the .801 overlap requirement while
the next stone could block a rise or the old one could catch a drop.
Immediately before and after touchdown both axes are within .3 of
target center. Vertical resolves first, so all these footprints land.
The vertical arc checks in vertical() cover every integer translation.
These checks induct on the first move that could differ from free flight.

For speed magnitudes below one, the launch impulse and push additions
and the drag multiply each cost < 1e-15 in binary64, including the
reference rounding. For <= 21 moves, 1e-12 covers total speed error and
1e-10 covers the sum of these errors and local transfer arithmetic
(all coefficients and local positions below 10). Repeated speed error
in the predictor versus replay stays below 2e-12 since B < .26.
At world positions below 2^22 each binary64 position addition costs
at most 2^-32. A whole step therefore adds < 1e-8 to the position
discrepancy, including reference arithmetic, speed and transfer errors.

Both predicted and actual speed errors from U stay below .00005 since
.26*.00005 + .00002 < .000034. A predicted coordinate in [-.014,.014]
is moved inward by .012 +/- (.00025 + 7*.00005 + 1e-10), staying in
that interval. The opening gives the same invariant directly. Up to a
million steps, discrepancy is <= .01 and actual place stays within .024,
closing the induction. World positions are below 4,000,002 on each axis.
With a live position observation in place of the prediction the same
inward shift works from the whole .03 box without accumulated error.

This certifies a family of routes, not their optimality. The ordinary
replay interface still has its own limit on the number of inputs.
"""

import struct
from dataclasses import dataclass
from itertools import product
from math import degrees
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

import numpy as np
from scipy.optimize import least_squares
from test_roofs import PLAN, number

U = (0.16, 0.002)
GROUND = 0.546000063419342
AIR = 0.9100000262260437
LENGTH = {1: 9, 0: 12, -1: 14, -2: 15, -3: 17, -7: 21}
OPENING = [(2, 0, z) for z in range(-1, 2)]
STEPS = [
    (x, y, z)
    for x, y, r in [
        (2, 1, 1),
        (2, 0, 1),
        (3, 0, 1),
        (2, -1, 2),
        (3, -1, 1),
        (4, -1, 0),
        (3, -2, 2),
        (4, -2, 1),
        (4, -3, 2),
        (4, -7, 3),
    ]
    for z in range(-r, r + 1)
    if z or x != 2 or y > 0
]


def vertical(dy):
    """Check all unclipped vertical moves and the final clip for each height."""
    n = LENGTH[dy]
    for base in range(-64, 320):
        if not -64 <= base + dy <= 319:
            continue
        y, v = base + 1, 0.41999998688697815
        target = base + 1 + dy
        for i in range(1, n + 1):
            assert abs(v) > 0.003
            if i == n:
                assert y > target + 0.001 and y + v < target - 0.001
                assert y + (target - y) == target
            else:
                y += v
                if i >= 3:
                    assert y > target + 0.001
                if i < 12:
                    assert y > base + 1 + 0.001
                v = (v - 0.08) * 0.9800000190734863


def candidates(step, signs, initial):
    """Find heading guesses. Only the calibrated game traces matter."""
    x, y, z = step
    n = LENGTH[y]
    # Position and speed responses at the end of the jump.
    w = np.zeros((2, n))
    w[:, -1] = 1, AIR
    for i in range(n - 2, -1, -1):
        w[:, i] = w[:, i + 1] * (GROUND if i == 0 else AIR) + [1, 0]
    target = np.array([[x, z], U])
    target[0] += 0.012 * np.array(signs)
    if not initial:
        target -= np.outer(w[:, 0], U)
    w[1] *= 6
    target[1] *= 6
    w[:, 0] *= 0.3274
    w[:, 1:] *= 0.026

    def loss(q):
        return (w @ np.column_stack((np.cos(q), np.sin(q))) - target).ravel()

    def jac(q):
        return np.stack((-w * np.sin(q), w * np.cos(q)), axis=1).reshape(4, n)

    for seed in range(12):
        rng = np.random.default_rng(seed)
        guess = np.angle(x + 1j * z) + rng.normal(size=n) * 1.25
        fit = least_squares(loss, guess, jac=jac, max_nfev=90)
        if fit.cost < 1e-10:
            yield ",".join(
                ("wrj" if i == 0 else "war")
                + str(round(degrees(q) - (90 if i == 0 else 45), 5))
                for i, q in enumerate(fit.x)
            )


@dataclass(frozen=True)
class Word:
    keys: str
    offset: tuple
    speed: tuple
    carry: float
    drag: float


def calibrate(path, step, signs, initial):
    x, y, z = step
    path.write_text(f"start 0 0 0\ngoal {x} {y} {z}\n")
    u, v = (0, 0) if initial else U
    start = (
        " ".join(
            str(struct.unpack("q", struct.pack("d", a))[0])
            for a in (0.5, 1, 0.5, u, 0, v)
        )
        + " 1 1 0"
    )
    n = LENGTH[y]
    for keys in candidates(step, signs, initial):
        raw = check_output([PLAN, path, "--from", start, "--replay", keys], text=True)
        rows = [line.split() for line in raw.splitlines()]
        if len(rows) != n or rows[-1][10] != "1":
            continue
        px = pz = 0.5
        carry, drag = 0, 1
        for i, row in enumerate(rows, 1):
            a, _, b, vx, _, vz = map(number, row[1:7])
            k = GROUND if i == 1 else AIR
            carry += drag
            drag *= k
            if row[7:10] != [str(int(i == n)), "1", "0"]:
                break
            if not (0.005 < vx < 0.5 and 0.00008 < abs(vz) < 0.5):
                break
            if max(abs(a - px - vx / k), abs(b - pz - vz / k)) > 1e-12:
                break
            px, pz = a, b
            if y == 1 and i <= 2 and a - 0.5 > x - 0.91:
                break
            if y < 0 and i == 11 and a - 0.5 < 0.91:
                break
            if i >= n - 1 and max(abs(a - 0.5 - x), abs(b - 0.5 - z)) > 0.3:
                break
        else:
            assert carry < 7 and drag < 0.26
            offset = (a - 0.5 - x, b - 0.5 - z)
            speed = (vx - U[0], vz - U[1])
            if max(map(abs, speed)) > 0.00002:
                continue
            if max(abs(d - 0.012 * s) for d, s in zip(offset, signs)) <= 0.00025:
                return Word(keys, offset, speed, carry, drag)
    raise ValueError((step, signs))


def compile_words():
    for dy in LENGTH:
        vertical(dy)
    with TemporaryDirectory() as directory:
        path = Path(directory) / "leg.course"
        table = {(step, 0, 0): calibrate(path, step, (0, 0), True) for step in OPENING}
        for step in STEPS:
            for sx, sz in product((-1, 1), repeat=2):
                table[step, sx, sz] = calibrate(path, step, (sx, sz), False)
    return table


def emit(table, steps):
    """Predict only at landings. Yield the keys and predicted local errors."""
    x = z = u = v = height = 0
    for i, step in enumerate(steps):
        height += step[1]
        if not -64 <= height <= 319 or i >= 1_000_000:
            raise ValueError("outside certified length or height")
        if i:
            word = table[step, -1 if x >= 0 else 1, -1 if z >= 0 else 1]
        else:
            word = table[step, 0, 0]
        x += word.offset[0] + word.carry * u
        z += word.offset[1] + word.carry * v
        u = word.speed[0] + word.drag * u
        v = word.speed[1] + word.drag * v
        yield word.keys, (x, z, u, v)
