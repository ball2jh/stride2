"""Exercise all compiled jumps and stream a million with bounded storage.

Run from the repo root after building //evaluation/plan. Pass a directory
to save samples for Minecraft's CheckRoutes.run. Add --replay to also
replay all one million jumps in batches through Stride.
"""

import sys
import unittest
from importlib.util import find_spec
from itertools import batched, islice, tee
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory
from time import perf_counter

from test_roofs import PLAN, number, replay

if find_spec("scipy"):
    from relay import LENGTH, OPENING, STEPS, U, compile_words, emit


def samples():
    # Include the extremes of the vertical range. Then shuffle the full
    # multiset of steps plus just enough rises to return to height zero.
    rises = [step for step in STEPS if step[1] == 1]
    yield [OPENING[0]] + [rises[i % 3] for i in range(319)]
    yield (
        [OPENING[1]]
        + [(4, -7, 3)] * 9
        + [(2, -1, -2)]
        + [rises[i % 3] for i in range(256)]
    )
    for seed in range(12):
        rng = Random(seed)
        steps = [OPENING[seed % 3]]
        for _ in range(2):
            block = STEPS + rng.choices(rises, k=-sum(y for _, y, _ in STEPS))
            rng.shuffle(block)
            steps += block
        yield steps


def course(table, steps):
    x = y = z = 0
    lines = ["start 0 0 0"]
    words = []
    ends = {}
    total = 0
    for i, (word, error) in enumerate(emit(table, steps)):
        dx, dy, dz = steps[i]
        x, y, z = x + dx, y + dy, z + dz
        tile = "goal" if i + 1 == len(steps) else "stone"
        lines.append(f"{tile} {x} {y} {z}")
        words.append(word)
        total += LENGTH[dy]
        ends[total] = (x, y, z, error)
    keys = ",".join(words)
    return f"# best {total} {keys}\n" + "\n".join(lines) + "\n", keys, ends


@unittest.skipUnless(
    PLAN.is_file() and find_spec("scipy"), "Build //evaluation/plan and install SciPy"
)
class Relay(unittest.TestCase):
    def test_composition(self):
        table = compile_words()
        self.assertEqual(len(table), 147)
        with TemporaryDirectory() as directory:
            path = Path(directory) / "relay.course"
            seen = set()
            for steps in samples():
                text, keys, ends = course(table, steps)
                seen.update(steps[1:])
                path.write_text(text)
                rows = replay(path, keys)
                self.assertEqual(len(rows), max(ends))
                for i, row in enumerate(rows, 1):
                    self.assertEqual(
                        row[7:11],
                        [str(int(i in ends)), "1", "0", str(int(i == len(rows)))],
                    )
                    if i in ends:
                        x, y, z, (a, b, u, v) = ends[i]
                        p, h, q, s, _, t = map(number, row[1:7])
                        self.assertEqual(h, y + 1)
                        self.assertLess(
                            max(abs(p - x - 0.5 - a), abs(q - z - 0.5 - b)), 1e-9
                        )
                        self.assertLess(
                            max(abs(s - U[0] - u), abs(t - U[1] - v)), 2e-12
                        )
            self.assertEqual(seen, set(STEPS))
            # Cross the replay interface's 4096-input limit, carrying the
            # real player from one batch to the next without a fresh spawn.
            long = list(islice(stream(), 500))
            ticks, x, y, z, error = verify(table, long)
            self.assertEqual(ticks, sum(LENGTH[dy] for _, dy, _ in long))
            self.assertGreater(ticks, 4096)
            self.assertEqual((x, y, z), tuple(map(sum, zip(*long))))
            self.assertLess(error, 1e-9)


def stream():
    rng = Random(4262)
    rises = [step for step in STEPS if step[1] == 1]
    yield OPENING[0]
    yield from rng.choices(rises, k=100)
    while True:
        block = STEPS + rng.choices(rises, k=-sum(y for _, y, _ in STEPS))
        rng.shuffle(block)
        yield from block


def million():
    return islice(stream(), 1_000_000)


def verify(table, steps):
    """Keep the full previous player, including memory. Leave out only
    stones beyond the batch, separated in X from every move in it.
    """
    geometry, commands = tee(steps)
    x = y = z = ticks = 0
    discrepancy = 0
    state = []
    with TemporaryDirectory() as directory:
        path = Path(directory) / "piece.course"
        for batch in batched(zip(geometry, emit(table, commands), strict=True), 190):
            lines = ["start 0 0 0"]
            if x:
                lines.append(f"stone {x} {y} {z}")
            words = []
            checks = []
            t = 0
            for (dx, dy, dz), (word, error) in batch:
                x, y, z = x + dx, y + dy, z + dz
                lines.append(f"stone {x} {y} {z}")
                words.append(word)
                t += LENGTH[dy]
                checks.append((t, x, y, z, error))
            lines[-1] = f"goal {x} {y} {z}"
            path.write_text("\n".join(lines) + "\n")
            rows = check_output(
                [PLAN, path, *state, "--replay", ",".join(words)]
            ).splitlines()
            assert len(rows) == t
            for i, a, b, c, (ex, ez, u, v) in checks:
                row = rows[i - 1].split()
                assert row[7:10] == [b"1", b"1", b"0"]
                p, h, q, s, _, w = map(number, row[1:7])
                assert h == b + 1
                assert max(abs(s - U[0] - u), abs(w - U[1] - v)) < 2e-12
                discrepancy = max(
                    discrepancy, abs(p - a - 0.5 - ex), abs(q - c - 0.5 - ez)
                )
            assert row[10] == b"1"
            assert discrepancy < 0.01
            state = ["--from", b" ".join(row[1:10] + row[11:])]
            ticks += t
    return ticks, x, y, z, discrepancy


if __name__ == "__main__":
    start = perf_counter()
    table = compile_words()
    print(f"{len(table)} words compiled in {perf_counter() - start:.3f}s")
    if len(sys.argv) > 1 and sys.argv[1] != "--replay":
        directory = Path(sys.argv[1])
        directory.mkdir(exist_ok=True)
        for i, steps in enumerate(samples()):
            text, _, _ = course(table, steps)
            (directory / f"{i}.course").write_text(text)
    # This produces the actual inputs but does not replay them.
    steps = million()
    start = perf_counter()
    ticks = 0
    worst = 0
    for keys, (x, z, u, v) in emit(table, steps):
        ticks += keys.count(",") + 1
        worst = max(worst, abs(x), abs(z))
    print(
        f"1,000,000 jumps, {ticks:,} inputs in {perf_counter() - start:.3f}s, worst predicted position error {worst:.6f}"
    )
    if "--replay" in sys.argv:
        start = perf_counter()
        count, x, y, z, error = verify(table, million())
        assert count == ticks
        print(
            f"{count:,} inputs replayed in {perf_counter() - start:.3f}s, "
            f"goal {(x, y, z)}, worst landing discrepancy {error:.6g}"
        )
