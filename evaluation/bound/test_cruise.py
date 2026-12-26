"""Run directly with a fresh directory to produce Minecraft fixtures.
Add --replay to simulate the million jumps in Stride.
"""

import sys
import unittest
from importlib.util import find_spec
from itertools import batched, islice, pairwise, tee
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory
from time import perf_counter

from test_roofs import PLAN, number, replay

if find_spec("scipy"):
    from cruise import LETTERS, TIMES, clear, compile_words, emit, inputs, route


def stream():
    rng = Random(713)
    steps = [s for s in LETTERS if s[0] >= 2]
    up = [s for s in steps if s[1] == 1]
    yield from rng.choices(up, k=120)
    while True:
        batch = steps + rng.choices(up, k=-sum(y for _, y, _ in steps))
        rng.shuffle(batch)
        yield from batch


def jumps(table, steps):
    a, b = tee(steps)
    prev = head = expected = None
    for step, (word, p) in zip(a, emit(table, b), strict=True):
        if prev:
            last, word = word.split(",", 1)
            yield prev, head + "," + last, expected
        prev, head, expected = step, word, p
    if prev:
        yield prev, head + ",war-45", expected


def verify(table, steps):
    start = []
    x = y = z = ticks = 0
    worst = 0
    with TemporaryDirectory() as d:
        path = Path(d) / "slice.course"
        for batch in batched(jumps(table, steps), 185):
            blocks = ["start 0 0 0"]
            if x:
                blocks.append(f"stone {x} {y} {z}")
            keys = []
            checks = []
            n = 0
            for (a, b, c), word, p in batch:
                x += a
                y += b
                z += c
                blocks.append(f"stone {x} {y} {z}")
                n += TIMES[b]
                keys.append(word)
                checks.append((n, x, z, p))
            blocks[-1] = f"goal {x} {y} {z}"
            path.write_text("\n".join(blocks) + "\n")
            rows = check_output(
                [PLAN, path, *start, "--replay", ",".join(keys)]
            ).splitlines()
            assert len(rows) == n
            for i, a, b, (dx, dz, du, dv) in checks:
                r = rows[i - 2].split()
                h, _, k, u, _, v = map(number, r[1:7])
                assert max(abs(u - du), abs(v - dv)) < 2e-12
                worst = max(worst, abs(h - a - 0.5 - dx), abs(k - b - 0.5 - dz))
                assert rows[i - 1].split()[7:10] == [b"1", b"1", b"0"]
            row = rows[-1].split()
            assert row[10] == b"1" and worst < 0.011
            start = ["--from", b" ".join(row[1:10] + row[11:])]
            ticks += n
    return ticks, (x, y, z), worst


def examples():
    # Euler circuit of the complete digraph on level displacements.
    # Split the cyclic word into short pieces with a one-letter overlap.
    horizontal = [s for s in LETTERS if not s[1]]
    rng = Random(49)
    outgoing = {s: rng.sample(horizontal, len(horizontal)) for s in horizontal}
    path = [horizontal[0]]
    circuit = []
    while path:
        if outgoing[path[-1]]:
            path.append(outgoing[path[-1]].pop())
        else:
            circuit.append(path.pop())
    assert len(set(pairwise(circuit))) == len(horizontal) ** 2
    for i in range(0, len(circuit) - 1, 121):
        steps = circuit[i : i + 122]
        x = far = 0
        for dx, _, _ in steps:
            x += dx
            far = max(x, far)
        while x < far + 2:
            steps.append((3, 0, 0))
            x += 3
        yield steps
    # Monotone in one axis, arbitrary lateral turns. Supplement drops
    # with enough rises to stay in the world.
    forward = [s for s in LETTERS if s[0] >= 2]
    up = [s for s in forward if s[1] == 1]
    rng.shuffle(forward)
    for i in range(7):
        raw = []
        for step in forward[i::7]:
            raw.append(step)
            raw += rng.choices(up, k=max(0, -step[1]))
        for sign in (1, -1):
            yield [(sign * x, y, z) for x, y, z in raw]
            yield [(z, y, sign * x) for x, y, z in raw]


def record(table, path, steps):
    track = [(0, 0, 0)]
    for a, b, c in steps:
        x, y, z = track[-1]
        track.append((x + a, y + b, z + c))
    sites = set(track)
    assert all(clear(sites, p, q) for p, q in pairwise(track))
    x, y, z = track[-1]
    lines = (
        ["start 0 0 0"]
        + [f"stone {u} {v} {w}" for u, v, w in sorted(sites - {track[0], track[-1]})]
        + [f"goal {x} {y} {z}"]
    )
    keys = inputs(table, track)
    time = sum(TIMES[b] for _, b, _ in steps)
    path.write_text(f"# best {time} {keys}\n" + "\n".join(lines) + "\n")
    rows = replay(path, keys)
    assert len(rows) == time
    t = 0
    for (a, b, c), (word, (dx, dz, du, dv)), (x, y, z) in zip(
        steps, emit(table, steps), track[1:], strict=True
    ):
        t += TIMES[b]
        u, _, v, p, _, q = map(number, rows[t - 2][1:7])
        assert max(abs(u - x - 0.5 - dx), abs(v - z - 0.5 - dz)) < 1e-8
        assert max(abs(p - du), abs(q - dv)) < 2e-12
        assert rows[t - 1][7:10] == ["1", "1", "0"]
    assert [int(row[0]) for row in rows if row[10] == "1"] == [time]
    return time


@unittest.skipUnless(
    PLAN.is_file() and find_spec("scipy"), "Build //evaluation/plan and install SciPy"
)
class Cruise(unittest.TestCase):
    def test_compile(self):
        table = compile_words()
        self.assertEqual(len(table), 180908)
        self.assertEqual(len(LETTERS), 548)
        self.assertEqual(set().union(*map(set, examples())), set(LETTERS))
        with TemporaryDirectory() as d:
            for i, steps in enumerate(examples()):
                if i in (0, 16, 19):
                    record(table, Path(d) / "slice.course", steps)
        t, _, worst = verify(table, islice(stream(), 400))
        self.assertGreater(t, 3700)
        self.assertLess(worst, 1e-8)

    def test_clearance(self):
        a, b, c = (0, 0, 0), (2, 0, 2), (4, 1, 1)
        self.assertEqual(route([a, b, c], a, c), (21, [a, b, c]))
        self.assertEqual(inputs({}, [a]), "")
        with self.assertRaises(ValueError):
            route([a, b, c], b, c)
        with self.assertRaises(ValueError):
            route([a, b, c, (2, -65, 0)], a, c)
        self.assertIsNone(route([a, b, c, (1, 3, 0)], a, c))
        self.assertTrue(clear([a, b, (3, 0, 1)], a, b))
        self.assertFalse(clear([a, b, (3, 1, 1)], a, b))


if __name__ == "__main__":
    start = perf_counter()
    table = compile_words()
    print("Compiled", len(table), "in", perf_counter() - start, flush=True)
    if len(sys.argv) > 1 and sys.argv[1] != "--replay":
        folder = Path(sys.argv[1])
        folder.mkdir(parents=True, exist_ok=True)
        print(
            "Example ticks",
            sum(
                record(table, folder / f"{i}.course", steps)
                for i, steps in enumerate(examples())
            ),
            flush=True,
        )
    start = perf_counter()
    emitted = (
        sum(word.count(",") + 1 for word, _ in emit(table, islice(stream(), 10**6))) + 1
    )
    print("Emitted", emitted, "in", perf_counter() - start, flush=True)
    if "--replay" in sys.argv:
        start = perf_counter()
        ticks, end, worst = verify(table, islice(stream(), 10**6))
        assert ticks == emitted
        print(ticks, end, worst, perf_counter() - start, flush=True)
