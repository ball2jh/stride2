"""Offline diagnostic for steering through contacts, run from the Stride root.

OPENBLAS_NUM_THREADS=1 python evaluation/bound/contact_fit.py

The records provide a discrete schedule and wall choices, including which walls
are nearby. No recorded headings, velocities or precise positions enter the fit.
This measures the steering problem given that information, not route discovery.
The final drop is generated directly and uses no recorded information.
"""

import math
import pathlib
import re
import struct
import subprocess
import tempfile
from collections import Counter, defaultdict
from itertools import product
from math import atan2, floor

import numpy as np
from contacts import falls, read
from scipy.optimize import minimize
from sequences import AIR, GROUND, JUMP, PLAN, RUN, STEER

root = pathlib.Path("evaluation/challenges")


def dbl(s):
    return struct.unpack("d", struct.pack("q", int(s)))[0]


def objective(jump, ground, cap, lead, margin):
    """Squared misses and their heading derivatives for a fixed schedule.

    cap[t, axis] stores (-minimum, maximum) after move t. A lead
    (t, axis, sign) asks for that signed component to move first.
    """
    drag = np.where(ground, GROUND, AIR)
    radius = np.where(jump, JUMP, np.where(ground, RUN, STEER))
    low, high = margin - cap[1:, :, 0], cap[1:, :, 1] - margin
    if lead:
        ticks, axes, signs = np.array(lead).T
        ticks = ticks - 1

    def loss(q):
        c, s = np.cos(q), np.sin(q)
        motion = np.column_stack((radius * c, radius * s))
        for t, k in enumerate(drag[:-1]):
            motion[t + 1] += k * motion[t]
        p = motion.cumsum(axis=0)
        above = np.maximum(p - high, 0)
        below = np.maximum(low - p, 0)
        cost = np.sum(above**2 + below**2)
        # A displacement affects this position and all later ones.
        grad = (above - below)[::-1].cumsum(axis=0)[::-1]
        if lead:
            # The clearing axis must move first. Its signed travel
            # must exceed either sign of the other component.
            for side in (-1, 1):
                gap = side * motion[ticks, 1 - axes] - signs * motion[ticks, axes]
                miss = np.maximum(gap + 0.0001, 0)
                cost += miss @ miss
                np.add.at(grad, (ticks, axes), -signs * miss)
                np.add.at(grad, (ticks, 1 - axes), side * miss)
        # Pull each displacement gradient through the speed recurrence
        # to get the push gradient, then project onto the turn tangent.
        for t in reversed(range(len(drag) - 1)):
            grad[t] += drag[t] * grad[t + 1]
        grad *= radius[:, None]
        return cost / 2, grad[:, 1] * c - grad[:, 0] * s

    return loss


def fit(path, jump, ground, cap, lead, seed, signs, origin=(), margin=0.001):
    """Fit a heading per tick at full strength. Accept only replayed finishes."""
    loss = objective(jump, ground, cap, lead, margin)
    for bend in (0.55, -0.55, 1.1, -1.1):
        result = minimize(
            loss,
            np.array(seed) + bend * np.array(signs),
            jac=True,
            method="L-BFGS-B",
            options={"maxiter": 180, "ftol": 1e-14, "gtol": 1e-8},
        )
        keys = ",".join(
            ("wrj" if j else "war")
            + str(
                round((math.degrees(q) - (90 if j else 45)) * 65536 / 360) * 360 / 65536
            )
            for q, j in zip(result.x, jump)
        )
        out = subprocess.check_output(
            [PLAN, path, *origin, "--replay", keys], text=True
        )
        for t, row in enumerate(out.splitlines(), 1):
            if row.split()[10] == "1":
                return ",".join(keys.split(",")[:t])
    return None


R = 0.80000001192092896


def refit(path, rows, blocks, goal, ordered):
    """Extract contact choices from a replay, then fit fresh inputs."""

    n = len(rows)
    if not n or n > 240:
        return
    x, y, z, g, h = 0.5, 1, 0.5, True, 1.7999999523162842
    cap = np.full((n + 1, 2, 2), np.inf)

    def side(t, j, s, b):
        cap[t, j, int(s > 0)] = min(cap[t, j, int(s > 0)], s * b)

    def onto(t, i, j):
        for a, c in enumerate([i, j]):
            for s in [-1, 1]:
                side(t, a, s, c + s * R)

    def near(x, z, r):
        return product(
            range(floor(x - r + 0.5), floor(x + r + 0.5) + 1),
            range(floor(z - r + 0.5), floor(z + r + 0.5) + 1),
        )

    anchors = {0: (0, 0)}
    lead = []
    jump = []
    ground = []
    for t, row in enumerate(rows, 1):
        vals = row.split()
        u, v, w, dx, dy, dz = map(dbl, vals[1:7])
        k = 0.546000063419342 if g else 0.9100000262260437
        if (
            max(abs(dx - k * (u - x)), abs(dz - k * (w - z))) > 1e-7
            or vals[11].split(":")[1] != "0"
        ):
            return
        land = vals[7] == "1"
        jump.append(g and v > y)
        ground.append(g)
        a, b = x - 0.5, z - 0.5
        c, d = u - 0.5, w - 0.5
        if land or (v > y and abs(dy + 0.0784) < 1e-6):
            f = round(v) - 1 if land else round(v + h)
            opts = [
                ((i - a) ** 2 + (j - b) ** 2, i, j)
                for i, j in near(a, b, R)
                if (i, f, j) in blocks and max(abs(i - a), abs(j - b)) < R
            ]
            if not opts:
                return
            _, i, j = min(opts)
            onto(t - 1, i, j)
            if land:
                anchors[t - 1] = (i, j)
        for i, j in near(a, b, 1.9):
            if not any(
                (i, layer, j) in blocks
                for layer in range(floor(v + 1e-7), floor(v + h - 1e-7) + 1)
            ):
                continue
            old = [a, b]
            new = [c, d]
            wall = [i, j]

            # First try to clear one face at both ends of the move.
            def clearance(p, k, s, wall=wall):
                return s * (wall[k] - p[k]) - R

            faces = [(k, s) for k in (0, 1) for s in (-1, 1)]
            m, k, s = max(
                (min(clearance(old, k, s), clearance(new, k, s)), k, s)
                for k, s in faces
            )
            if m >= -1e-7 or not ordered:
                for t0 in (t - 1, t):
                    side(t0, k, s, wall[k] - s * R)
            else:
                # Round the corner by clearing a second face before
                # leaving the first. The longer component moves first.
                for t0, p in [(t - 1, old), (t, new)]:
                    m, k, s = max((clearance(p, k, s), k, s) for k, s in faces)
                    assert m >= -1e-7
                    side(t0, k, s, wall[k] - s * R)
                lead.append((t, k, -s))
        x, y, z, g = u, v, w, land
    anchors[n] = goal[0], goal[2]
    onto(n, *anchors[n])
    seed = []
    signs = []
    a = (0, 0)
    # Anchors are in time order. Each new bearing looks ahead to
    # the next distinct support, even on a long run over one block.
    upcoming = iter(anchors.items())
    end, b = next(upcoming)
    sgn = 1
    for step in range(n):
        if ground[step]:
            while end < n and (end <= step or b == a):
                end, b = next(upcoming)
            bearing = atan2(b[1] - a[1], b[0] - a[0])
            sgn *= -1
        seed.append(bearing)
        signs.append(sgn if ground[step] else -sgn)
        if step + 1 in anchors:
            a = anchors[step + 1]

    return len(lead), fit(path, jump, ground, cap, lead, seed, signs)


def records():
    for category in ("jumps", "routes", "maps", "terrain", "mixed", "chains", "long"):
        for path in sorted((root / category).rglob("*.course")):
            try:
                blocks, goal = read(path)
            except ValueError:
                continue
            match = re.search("^# best ([0-9]+) (.*)$", path.read_text(), re.MULTILINE)
            if not match:
                continue
            rows = subprocess.check_output(
                [PLAN, path, "--replay", match[2].strip()], text=True
            ).splitlines()

            result = refit(path, rows, blocks, goal, True)
            if result is None:
                continue
            corners, out = result
            plain = refit(path, rows, blocks, goal, False)[1] if corners else out
            yield path, corners, out, plain


def compare():
    counts = defaultdict(Counter)
    for path, corners, out, plain in records():
        category = path.relative_to(root).parts[0]
        for group in [category, "all"] + (["corner"] if corners else []):
            counts[group].update(
                n=1,
                ordered=int(bool(out)),
                plain=int(bool(plain)),
                lost=int(bool(plain) and not out),
            )
        if bool(plain) != bool(out):
            print(path, "same side", bool(plain), "ordered", bool(out))
    for category, c in counts.items():
        print(category, dict(c))


def deep(folder):
    """A drop through two offset holes, with timings from the vertical arc."""
    start = ",".join(
        [
            str(struct.unpack("q", struct.pack("d", f))[0])
            for f in [0.5, 320, 0.5, 0.0, -0.0784000015258789, 0.0]
        ]
        + ["1", "0", "0"]
    )
    n = falls(True, 0)[-383]
    goal = (4, 35)
    text = "start 0 0 0\nstone 0 319 0\ngoal 4 -64 35\n"
    gates = [(n - 1, goal, 0.76), (n, goal, 0.76)]
    for y, x, z in [(200, -4, 17), (50, 3, 26)]:
        text += (
            f"fill -12 {y} -8 {x - 1} {y} 46\n"
            f"fill {x + 1} {y} -8 15 {y} 46\n"
            f"fill {x} {y} -8 {x} {y} {z - 1}\n"
            f"fill {x} {y} {z + 1} {x} {y} 46\n"
        )
        h = 320.0
        s = 0.42
        for t in range(1, n + 1):
            old = h
            h += s
            s = (s - 0.08) * 0.98
            if old + 1.8 > y and h < y + 1:
                gates.append((t - 1, (x, z), 0.17))
            if h + 1.8 > y and h < y + 1:
                gates.append((t, (x, z), 0.17))
    path = pathlib.Path(folder) / "deep.course"
    path.write_text(text)

    cap = np.full((n + 1, 2, 2), np.inf)
    for t, p, r in gates:
        for k, x in enumerate(p):
            cap[t, k] = [r - x, r + x]
    jump = [True] + [False] * (n - 1)
    result = fit(
        path,
        jump,
        jump,
        cap,
        [],
        np.full(n, atan2(35, 4)),
        [1] + [-1] * (n - 1),
        ["--from", start],
        0,
    )
    return path, start, result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        _, _, word = deep(folder)
        print("383-block drop", len(word.split(",")) if word else "miss")
    compare()
