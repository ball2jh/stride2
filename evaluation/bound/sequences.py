"""Fit contacts on static stone from the blocks alone. Requires NumPy and SciPy.

    ./stride bazel build //evaluation/plan
    python evaluation/bound/sequences.py evaluation/challenges/maps/lc-rank-viii/4.course

This is an experiment. Only Stride's replay decides whether a guess works.
"""

from argparse import ArgumentParser
from collections import defaultdict
from functools import cache
from heapq import heappop, heappush
from itertools import groupby, pairwise
from math import atan2, ceil, degrees, floor, hypot
from pathlib import Path
from subprocess import check_output

import numpy as np
from contacts import START, falls, read
from scipy.optimize import minimize

# Rounded free flight. Measure positions relative to the spawn center.
GROUND, AIR = 0.546, 0.91
JUMP, STEER, RUN = 0.3274, 0.026, 0.13
RIM, MARGIN = 0.8, 0.002
PLAN = Path("scratch/bazel-bin/evaluation/plan/plan")


def coefficients(ticks):
    """After a launch and n air moves, holding one heading in the air,
    displacement = A (incoming speed + launch) + B air push.
    Exit speed has coefficients C and D on the same two vectors.
    """
    n = ticks - 1
    power = AIR**n
    series = (1 - power) / (1 - AIR)
    return (
        1 + GROUND * series,
        (n - AIR * series) / (1 - AIR),
        GROUND * power,
        AIR * series,
    )


def stride():
    """Fixed point of repeated three-tick jumps at full sprint."""
    a, b, c, d = coefficients(3)
    speed = (c * JUMP + d * STEER) / (1 - c)
    return speed, a * (speed + JUMP) + b * STEER


SPEED, LENGTH = stride()


def roof(blocks, a):
    # Predict the height above the source will persist until the hit.
    x, y, z = a
    if (x, y + 3, z) in blocks:
        return 1
    if (x, y + 4, z) in blocks:
        return 5
    return 0


@cache
def flight(ticks, stop):
    """For each move, the fraction of launch carry and occupied layers.
    Interpolate to the footprint one move before landing. The landing
    move itself can carry the player beyond that footprint.
    """
    y, v = 1, 0.42
    last = coefficients(ticks - 1)[0]
    rows = []
    for t in range(1, ticks):
        y += v
        if t == stop:
            y, v = (1.2 if stop == 1 else 2.2), 0
        v = (v - 0.08) * 0.98
        rows.append(
            (coefficients(t)[0] / last, range(floor(y + 1e-6), floor(y + 1.79999) + 1))
        )
    return rows


def outside(boxes, x, z):
    """Subtract a forbidden square from a union of offset rectangles."""
    w = RIM + MARGIN
    left, right, near, far = x - w, x + w, z - w, z + w
    for a, b, c, d in boxes:
        if a >= right or b <= left or c >= far or d <= near:
            yield a, b, c, d
            continue
        if a < left:
            yield a, left, c, d
        if b > right:
            yield right, b, c, d
        if c < near:
            yield max(a, left), min(b, right), c, near
        if d > far:
            yield max(a, left), min(b, right), far, d


def clearance(blocks, a, b, ticks, stop):
    """Find the smallest common translation clearing every sampled wall.
    A curved jump can work even if every translation is obstructed.
    """
    ax, ay, az = a
    bx, _, bz = b
    rim = RIM - MARGIN
    boxes = [(-rim, rim, -rim, rim)]
    for q, layers in flight(ticks, stop):
        x, z = ax + q * (bx - ax), az + q * (bz - az)
        for y in layers:
            for i in range(floor(x - 2 * RIM) + 1, floor(x + 2 * RIM) + 1):
                for j in range(floor(z - 2 * RIM) + 1, floor(z + 2 * RIM) + 1):
                    if (i, ay + y, j) in blocks:
                        boxes = list(outside(boxes, i - x, j - z))
                        if not boxes:
                            return None
    return min(hypot(max(l, -r, 0), max(u, -v, 0)) for l, r, u, v in boxes)


def schedule(blocks, goal):
    """Find a line of supports. Price a stretch beyond nominal reach
    between centers, even when the near edges are close enough.
    """
    levels = defaultdict(list)
    for x, y, z in sorted(blocks):
        if (x, y + 1, z) not in blocks and (x, y + 2, z) not in blocks:
            levels[y].append((x, y, z))

    todo = [(0, START)]
    best = {START: 0}
    parent = {}
    while todo:
        cost, a = heappop(todo)
        if cost != best[a]:
            continue
        if a == goal:
            reverse = [a]
            while a != START:
                a, count = parent[a]
                reverse.extend([a] * count)
            return tuple(reversed(reverse))
        stop = roof(blocks, a)
        # Measure from the footprint *before* the previous landing move.
        # Use steady running speed at spawn unless we can build up with bumps.
        speed, last = SPEED, SPEED / AIR
        if a == START and stop != 1:
            last = RUN / (1 - GROUND)
            speed = GROUND * last
        times = falls(True, stop)
        for y, row in levels.items():
            ticks = times.get(y - a[1])
            if ticks is None:
                continue
            carry, air, _, _ = coefficients(ticks - 1)
            reach = last + carry * (speed + JUMP) + air * STEER
            for b in row:
                dx, dz = abs(b[0] - a[0]), abs(b[2] - a[2])
                if a == b or hypot(max(0, dx - 2 * RIM), max(0, dz - 2 * RIM)) > reach:
                    continue
                gap = max(0, hypot(dx, dz) - reach)
                # Charge a second flight when even starting at the
                # front edge would only just reach the next center.
                score = cost + ticks * (1 + gap / RIM)
                if score >= best.get(b, float("inf")):
                    continue
                shift = clearance(blocks, a, b, ticks, stop)
                score += 100 if shift is None else 16 * shift
                if score < best.get(b, float("inf")):
                    best[b] = score
                    parent[b] = a, 1 + (ceil(gap / LENGTH) if stop == 1 else 0)
                    heappush(todo, (score, b))


def walls(levels, a, b, ticks, stop):
    """Fit nearby obstacles. A large deviation still has to pass replay."""
    rows = list(flight(ticks, stop))
    rows.append((1, (b[1] + 1 - a[1], b[1] + 2 - a[1])))
    for t, (q, layers) in enumerate(rows, 1):
        x = a[0] + q * (b[0] - a[0])
        z = a[2] + q * (b[2] - a[2])
        for y in layers:
            near = [
                (i, j)
                for i, j in levels.get(a[1] + y, ())
                if abs(i - x) < 2.5 and abs(j - z) < 2.5
            ]
            if near:
                yield t, near


class Line:
    """Each position is a row of coefficients on unit heading vectors."""

    def __init__(self, levels, path, soft):
        rows, targets, faces, indices = [], [], [], []
        self.walls = []
        self.keys, self.bearings, self.turns = [], [], []
        # Reserve two columns per contact, even for a one-tick run.
        p = np.zeros(2 * (len(path) - 1))
        v = np.zeros_like(p)
        # Use the first bend to orient the alternating initial turns.
        side = 1
        for a, b in pairwise(path):
            cross = a[0] * b[2] - a[2] * b[0]
            if cross:
                side = -1 if cross > 0 else 1
                break
        for i, (a, b) in enumerate(pairwise(path)):
            stop = roof(levels.blocks, a)
            run = a == b and stop != 1
            ticks = 1 if run else falls(True, stop)[b[1] - a[1]]
            target = next(c for c in path[i + 1 :] if c != a)
            bearing = atan2(target[2] - a[2], target[0] - a[0])
            self.bearings.extend([bearing, bearing])
            self.turns.extend([side, -side])
            side = -side
            if run:
                key, radius = "war", RUN
            elif i == 0 and soft:
                key, radius = "waj", 0.1
            else:
                key, radius = "wrj", JUMP
            self.keys.extend([(key, 2 * i)] + [("war", 2 * i + 1)] * (ticks - 1))
            v[2 * i] += radius

            def position(t, p=p, v=v, i=i):
                if t == 0:
                    return p
                carry, air, _, _ = coefficients(t)
                row = p + carry * v
                row[2 * i + 1] += air * STEER
                return row

            # The floor catches the old footprint. The new one may
            # already be beyond the edge, except at the finish.
            rows.append(position(ticks - 1))
            targets.append((b[0], b[2]))
            for t, blocks in walls(levels, a, b, ticks, 0 if run else stop):
                indices.extend([len(faces)] * len(blocks))
                faces.append((position(t - 1), position(t)))
                # Each vertically overlapping block uses the same move.
                self.walls.extend(blocks)
            p = position(ticks)
            _, _, c, d = coefficients(ticks)
            v = c * v
            v[2 * i + 1] += d * STEER

        rows.append(p)
        targets.append((b[0], b[2]))
        self.land = np.array(rows)
        self.targets = np.array(targets)
        self.indices = np.array(indices, dtype=int)
        if faces:
            self.faces = np.array(faces)
            self.walls = np.array(self.walls)

    def loss(self, angles):
        s, c = np.sin(angles), np.cos(angles)
        u = np.array([c, s]).T
        dx = self.land @ u - self.targets
        miss = dx - np.clip(dx, MARGIN - RIM, RIM - MARGIN)
        cost = (miss**2).sum()
        grad = self.land.T @ miss
        if self.indices.size:
            # Keep both endpoints on one side so either axis order works.
            # Reconsider the cheapest side at every iteration.
            moves = self.faces @ u
            a = moves[self.indices, 0] - self.walls
            b = moves[self.indices, 1] - self.walls
            sides = np.hstack((np.minimum(a, b), -np.maximum(a, b)))
            pick = sides.argmax(axis=1)
            error = np.minimum(0, sides.max(axis=1) - RIM - MARGIN)
            cost += error @ error
            for j in np.flatnonzero(error):
                axis = pick[j] % 2
                sign = 1 if pick[j] < 2 else -1
                end = int(sign * a[j, axis] >= sign * b[j, axis])
                grad[:, axis] += sign * error[j] * self.faces[self.indices[j], end]
        return cost / 2, grad[:, 1] * c - grad[:, 0] * s

    def fit(self, turn):
        seed = np.array(self.bearings) + turn * np.array(self.turns)
        result = minimize(
            self.loss,
            seed,
            jac=True,
            method="L-BFGS-B",
            options={"maxiter": 180, "ftol": 1e-12, "gtol": 1e-7},
        )
        keys = list(self.word(result.x)) if result.fun < 0.0001 else None
        return result.fun, keys

    def word(self, angles):
        for key, i in self.keys:
            yaw = degrees(angles[i]) - (90 if key == "wrj" else 45)
            yield key + str(round(yaw * 65536 / 360) * 360 / 65536)


class Levels(defaultdict):
    def __init__(self, blocks):
        super().__init__(list)
        self.blocks = blocks
        for x, y, z in sorted(blocks):
            self[y].append((x, z))


def replay(binary, course, keys):
    result = check_output([binary, course, "--replay", ",".join(keys)], text=True)
    for i, row in enumerate(result.splitlines(), 1):
        if row.split()[10] == "1":
            return keys[:i]


def neighbors(path):
    i = 0
    for a, group in groupby(path[:-1]):
        count = len(list(group))
        if count < 5:
            yield path[:i] + (a,) + path[i:]
        if count > 1:
            yield path[:i] + path[i + 1 :]
        i += count


def solve(course, binary=PLAN, limit=64):
    blocks, goal = read(course)
    first = schedule(blocks, goal)
    if not first or len(first) < 2 or limit <= 0:
        return
    levels = Levels(blocks)
    todo = []
    seen = set()
    fits = replays = 0

    # Try a new schedule once at full sprint. Spend extra fits on
    # promising ones, including a weaker takeoff from rest.
    def offer(path):
        nonlocal fits
        if path in seen or fits >= limit:
            return
        seen.add(path)
        loss, keys = Line(levels, path, False).fit(0.7)
        fits += 1
        heappush(todo, (loss + 0.003 * len(path), path, loss, keys))

    offer(first)
    # On an open runway a longer run can repair the first gap
    # without changing the rest of the line.
    if not roof(blocks, START) and not todo[0][-1]:
        for n in (2, 4, 1, 3, 5):
            offer((START,) * n + first)
    while todo:
        _, path, loss, keys = heappop(todo)
        retries = iter(((True, -1.2), (True, 0.7), (False, -0.25)))
        while True:
            if keys:
                replays += 1
                result = replay(binary, course, keys)
                if result:
                    return result, path, fits, replays
            retry = next(retries, None)
            if loss > 0.04 or fits >= limit or retry is None:
                break
            soft, turn = retry
            loss, keys = Line(levels, path, soft).fit(turn)
            fits += 1
        for candidate in neighbors(path):
            if fits >= limit:
                break
            offer(candidate)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("course", type=Path)
    parser.add_argument("--plan", type=Path, default=PLAN)
    parser.add_argument("--fits", type=int, default=64)
    args = parser.parse_args()
    result = solve(args.course, args.plan, args.fits)
    if result:
        keys, path, fits, replays = result
        print("supports", *path)
        print(f"fits {fits} replays {replays}")
        print(f"route {len(keys)} --replay", ",".join(keys))
    else:
        print("upper unknown")
