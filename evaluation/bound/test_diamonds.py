"""Check a lattice of arbitrary turns under the stone tick."""

import struct
import sys
import unittest
from importlib.util import find_spec
from itertools import batched, product
from math import degrees
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory
from time import perf_counter

from diamonds import DURATIONS, branch, check, diamond, lower
from test_roofs import PLAN, number
from windows import lower as windows

if find_spec("scipy"):
    import numpy as np
    from relay import AIR, GROUND, Word
    from scipy.optimize import minimize

U = (0.2, 0.002)


def guesses(sign, first, initial, sx, sz):
    p = np.array(branch(1, first))[:, [0, 2]]
    t = sum(DURATIONS)
    jumps = np.zeros(t, bool)
    ends = np.cumsum(DURATIONS)
    jumps[np.r_[0, ends[:-1]]] = True
    # Endpoints are linear in the heading unit vectors.
    w = np.eye(t + 1)
    v = w[-1]
    a = np.zeros_like(v)
    P = []
    V = []
    for i, j in enumerate(jumps):
        v = v + w[i] * (0.3274 if j else 0.026)
        a = a + v
        v = (GROUND if j else AIR) * v
        P.append(a)
        V.append(v)
    P = np.array(P)
    speed = np.array((U[0], sign * U[1]))
    m = np.concatenate(
        [P[ends - 2], P[ends - 1], P[[ends[1] + 1, ends[2] + 1]], P[[-1]], [V[-1] * 6]]
    )
    offset = np.array([sx, sign * sz]) * 0.009
    target = np.concatenate([p[1:], p[1:], p[[2, 3]], p[[-1]] + offset, [speed * 6]])
    box = np.concatenate(
        [np.full((14, 2), 0.65), np.array([[1.07, 10], [1.07, 10]]), np.zeros((2, 2))]
    )
    if initial:
        box[0] = 0.73
    else:
        target -= np.outer(m[:, -1], speed)
    m = m[:, :-1]

    def loss(theta):
        u = np.column_stack((np.cos(theta), np.sin(theta)))
        d = m @ u - target
        err = d - np.clip(d, -box, box)
        g = m.T @ err
        return (err * err).sum() / 2, g[:, 1] * u[:, 0] - g[:, 0] * u[:, 1]

    for seed in range(10):
        rng = np.random.default_rng(seed)
        theta = np.repeat(
            np.angle(np.diff(p[:, 0] + 1j * p[:, 1])), DURATIONS
        ) + rng.normal(0, 0.6, size=t)
        res = minimize(
            loss,
            theta,
            jac=True,
            method="L-BFGS-B",
            options={"maxiter": 2000, "gtol": 1e-10, "ftol": 1e-18},
        )
        if res.fun < 1e-14:
            yield ",".join(
                ("wrj" if j else "war")
                + str(round(sign * degrees(t) - (90 if j else 45), 6))
                for j, t in zip(jumps, res.x, strict=True)
            )


def write(file, stones, goal, word=None):
    lines = [f"# best {word.count(',') + 1} {word}"] if word else []
    for x, y, z in sorted(stones):
        role = (
            "start"
            if (x, y, z) == (0, 0, 0)
            else "goal"
            if (x, y, z) == goal
            else "stone"
        )
        lines.append(f"{role} {x} {y} {z}")
    file.write_text("\n".join(lines) + "\n")


def attempt(file, sign, first, sx, sz):
    initial = sx == 0
    path = branch(sign, first)
    write(file, path, path[-1])
    state = (
        " ".join(
            str(struct.unpack("q", struct.pack("d", v))[0])
            for v in (0.5, 1, 0.5, U[0], 0, U[1])
        )
        + " 1 1 0"
    )
    start = [] if initial else ["--from", state]
    ends = dict(zip(np.cumsum(DURATIONS), path[1:], strict=True))
    for keys in guesses(sign, first, initial, sx, sz):
        rows = check_output(
            [PLAN, file, *start, "--replay", keys], text=True
        ).splitlines()
        if len(rows) != 81:
            continue
        px = pz = 0.5
        carry, drag = 0, 1
        launch = {1, *[e + 1 for e in ends]}
        for i, line in enumerate(rows, 1):
            r = line.split()
            a, y, b, vx, _, vz = map(number, r[1:7])
            k = GROUND if i in launch else AIR
            carry += drag
            drag *= k
            if r[7:10] != [str(int(i in ends)), "1", "0"]:
                break
            if not (0.005 < vx < 0.5 and 0.00005 < abs(vz) < 0.5):
                break
            if max(abs(a - px - vx / k), abs(b - pz - vz / k)) > 1e-12:
                break
            px, pz = a, b
            if i in (26, 35) and a - 0.5 > (6 if i == 26 else 8) + 1.1:
                break
            if i == 65 and a - 0.5 < 13.9:
                break
            if i in ends or i + 1 in ends:
                x, h, z = ends[i if i in ends else i + 1]
                if max(abs(a - 0.5 - x), abs(b - 0.5 - z)) > 0.74:
                    break
                if i in ends and y != h + 1:
                    break
        else:
            offset = (a - 0.5 - 20, b - 0.5 - sign * 10)
            speed = (vx - U[0], vz - U[1])
            assert carry < 7 and drag < 0.0001
            if (
                max(map(abs, speed)) <= 0.00001
                and max(abs(offset[0] - 0.009 * sx), abs(offset[1] - 0.009 * sz))
                <= 0.0005
            ):
                return Word(keys, offset, speed, carry, drag)
    raise AssertionError((sign, first, sx, sz))


def table():
    with TemporaryDirectory() as folder:
        file = Path(folder) / "half.course"
        return {
            (s, f, x, z): attempt(file, s, f, x, z)
            for s, f in product((-1, 1), (1, 2))
            for x, z in [(0, 0), *product((-1, 1), repeat=2)]
        }


def emit(words, settings):
    x = z = u = v = 0
    for i, (s, f) in enumerate(settings):
        assert i < 100000
        sx, sz = (-1 if x >= 0 else 1, -1 if z >= 0 else 1) if i else (0, 0)
        word = words[s, f, sx, sz]
        x += word.offset[0] + word.carry * u
        z += word.offset[1] + word.carry * v
        u = word.speed[0] + word.drag * u
        v = word.speed[1] + word.drag * v
        yield word.keys


def layout(n):
    return {p for i in range(n) for p in diamond(i)}


def sample(words, n, seed, file):
    rng = Random(seed)
    settings = []
    for _ in range(n):
        sign = rng.choice((-1, 1))
        settings.extend([(sign, rng.choice((1, 2))), (-sign, rng.choice((1, 2)))])
    word = ",".join(emit(words, settings))
    write(file, layout(n), (40 * n, 0, 0), word)
    rows = check_output([PLAN, file, "--replay", word], text=True).splitlines()
    assert len(rows) == 162 * n and rows[-1].split()[10] == "1"
    return len(rows)


def stream(words, n, seed):
    rng = Random(seed)

    def settings():
        for _ in range(n):
            s = rng.choice((-1, 1))
            yield s, rng.choice((1, 2))
            yield -s, rng.choice((1, 2))

    return emit(words, settings())


def verify(words, n, seed):
    # Every live stone in the diamond is present. The enclosing
    # diamonds have no new columns within three blocks of the ends.
    state = []
    start = 0
    with TemporaryDirectory() as folder:
        path = Path(folder) / "piece.course"
        for pieces in batched(stream(words, n, seed), 48):
            end = start + len(pieces) // 2
            stones = {(0, 0, 0)} | {p for j in range(start, end) for p in diamond(j)}
            write(path, stones, (end * 40, 0, 0))
            rows = check_output(
                [PLAN, path, *state, "--replay", ",".join(pieces)]
            ).splitlines()
            assert len(rows) == 81 * len(pieces)
            for i in range(161, len(rows), 162):
                r = rows[i].split()
                a, y, b, vx, _, vz = map(number, r[1:7])
                assert (
                    max(abs(a - (start + (i + 1) // 162) * 40 - 0.5), abs(b - 0.5))
                    < 0.02
                )
                assert y == 1 and r[7:10] == [b"1", b"1", b"0"]
                assert max(abs(vx - U[0]), abs(vz - U[1])) < 0.00002
            assert r[10] == b"1"
            state = ["--from", b" ".join(r[1:10] + r[11:])]
            start = end
    assert start == n


def lattice(n):
    """All 2n-module paths whose net transverse displacement is zero."""
    stones = set()
    for i in range(2 * n):
        width = min(i, 2 * n - i)
        for j in range(-width, width + 1, 2):
            for sign, first in product((-1, 1), (1, 2)):
                if abs(j + sign) <= 2 * n - i - 1:
                    for x, y, z in branch(sign, first):
                        stones.add((20 * i + x, y, 10 * j + z))
    return stones


class Diamonds(unittest.TestCase):
    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_live_planner(self):
        # Only the cubes go to the planner, without module boundaries,
        # controller, best known input or the periodic lower bound.
        with TemporaryDirectory() as folder:
            file = Path(folder) / "lattice.course"
            stones = lattice(25)
            self.assertEqual(len(stones), 9151)
            write(file, stones, (1000, 0, 0))
            out = check_output([PLAN, file, "--limit", "100000"], text=True)
            routes = [s.split() for s in out.splitlines() if s.startswith("route ")]
            self.assertTrue(routes)
            self.assertEqual(int(routes[-1][1]), 50 * check())
            self.assertLessEqual(int(routes[-1][3]), 100000)
            rows = check_output([PLAN, file, "--replay", routes[-1][-1]]).splitlines()
            self.assertEqual(len(rows), 4050)
            self.assertEqual(rows[-1].split()[10], b"1")

    def test_period(self):
        self.assertEqual(check(), 81)
        self.assertEqual(windows(layout(1), (40, 0, 0), 162), 142)
        for n in (1, 3):
            self.assertEqual(lower(layout(n), (40 * n, 0, 0)), 162 * n)
        with self.assertRaises(ValueError):
            lower(layout(1) | {(2, 2, 0)}, (40, 0, 0))

    @unittest.skipUnless(
        PLAN.is_file() and find_spec("scipy"), "build //evaluation/plan with SciPy"
    )
    def test_words(self):
        words = table()
        self.assertEqual(len(words), 20)
        verify(words, 25, 67)
        with TemporaryDirectory() as folder:
            self.assertEqual(sample(words, 20, 1, Path(folder) / "test.course"), 3240)


if __name__ == "__main__":
    print("ticks per half", check())
    start = perf_counter()
    words = table()
    print(len(words), "words in", perf_counter() - start, flush=True)
    start = perf_counter()
    ticks = sum(keys.count(",") + 1 for keys in stream(words, 50000, 67))
    print(ticks, "inputs in", perf_counter() - start, flush=True)
    if "--replay" in sys.argv:
        start = perf_counter()
        verify(words, 50000, 67)
        print("replay", perf_counter() - start, flush=True)
    if len(sys.argv) > 1 and sys.argv[1] != "--replay":
        directory = Path(sys.argv[1])
        directory.mkdir(exist_ok=True, parents=True)
        for i in range(10):
            print(sample(words, 24, i, directory / f"{i}.course"), flush=True)
