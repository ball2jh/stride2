"""Run as a script to certify all binary-height rows of spacing three."""

import sys
import unittest
from importlib.util import find_spec
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter

from contacts import falls
from deadlines import Deadlines
from schedules import Row
from test_roofs import PLAN, replay
from test_schedules import branch, check_path
from transducer import compiler


def course(word, spacing=3):
    return [(spacing * i, int(h)) for i, h in enumerate(word)]


def verify(machine, prices, stones):
    result = machine.solve(stones)
    assert prices.time(stones) == result[0]
    row = Row(stones, exact=True)
    check_path(row, result)
    best, _ = row.solve()
    assert result[0] == best[0], stones


class Transducer(unittest.TestCase):
    def test_skips(self):
        machine = compiler((2, 4), (0,), 21)
        prices = machine.prices()
        self.assertEqual((len(machine.table), len(prices.table)), (21, 2))
        self.assertEqual(machine.solve([(0, 0)]), (0, ()))
        for gaps in product((2, 4), repeat=3):
            stones = [(0, 0)]
            for d in gaps:
                stones.append((stones[-1][0] + d, 0))
            verify(machine, prices, stones)
        result = machine.solve(branch(65))
        self.assertEqual(result[0], 2340)
        self.assertEqual(prices.time(branch(65)), 2340)
        check_path(Row(branch(3), exact=True), machine.solve(branch(3)))

    def test_heights(self):
        machine = compiler((4,), (0, 1), 18)
        prices = machine.prices()
        self.assertEqual((len(machine.table), len(prices.table)), (18, 4))
        for word in product("01", repeat=3):
            verify(machine, prices, course(("0",) + word, 4))

    @unittest.skipUnless(
        PLAN.is_file() and find_spec("scipy"),
        "Build //evaluation/plan and install SciPy for replay",
    )
    def test_handoff(self):
        machine = compiler((2, 4), (0,), 21)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "row.course"
            ticks = record(machine, branch(6), path)
            self.assertEqual(ticks, 216)
            trace = replay(path, path.read_text().split()[3])
            self.assertEqual([i for i, r in enumerate(trace, 1) if r[10] == "1"], [216])

    def test_limit(self):
        with self.assertRaises(ArithmeticError):
            compiler((2, 3), (0, 1), 5)
        machine = compiler((6,), (0,), 10)
        self.assertIsNone(machine.solve([(0, 0), (6, 0)]))
        with self.assertRaises(ValueError):
            machine.prices()


def opening(machine, tail, jump, run):
    # The same normalized suffix, including every label, after four
    # more stones. This preserves even costs conditional on the opening.
    state = machine.initial[int(tail[-1])]
    for h in reversed(tail[:-1]):
        state = machine.table[state][3, int(h)][1]
    old = state
    extra = 0
    for h in (0, 1, 0, 1):
        t, state, _ = machine.table[state][3, h]
        extra += t
    assert state == old and extra == 37
    stones = course("00" + tail)
    for running, time in ((False, jump), (True, run)):
        solver = Deadlines(stones)
        # The original cover at spawn is still an admissible lower bound.
        solver.edges[0] = [e for e in solver.edges[0] if (e.leg is None) == running]
        result = solver.solve()
        check_path(Row(stones, exact=True), result)
        assert result[0] == time
    for n in (0, 1, 3):
        stones = course("00" + "1010" * n + tail)
        answer = machine.solve(stones)
        check_path(Row(stones, exact=True), answer)
        assert answer[0] == min(jump, run) + 37 * n
        assert bool(answer[1][0].runs) == (run < jump)


def record(machine, stones, path):
    from row_keys import fit

    lines = ["start 0 0 0"]
    for x, h in stones[1:-1]:
        lines.append(f"stone {x} {h} 0")
    x, h = stones[-1]
    lines.append(f"goal {x} {h} 0")
    text = "\n".join(lines) + "\n"
    with path.open("x") as out:
        out.write(text)
    answer = machine.solve(stones)
    keys = fit(path, Row(stones), answer)
    if keys is None:
        return None
    path.write_text(f"# best {answer[0]} {keys}\n" + text)
    return answer[0]


def examples(machine, folder):
    folder.mkdir(parents=True, exist_ok=True)
    for n, seeds in ((32, 64), (128, 4), (256, 4), (512, 4), (1024, 4), (4096, 1)):
        for seed in range(seeds):
            rng = Random(seed)
            stones = [(0, 0)] + [(3 * i, rng.getrandbits(1)) for i in range(1, n + 1)]
            path = folder / f"{n}-{seed}.course"
            print(path, record(machine, stones, path), flush=True)


def measure():
    start = perf_counter()
    machine = compiler((3,), (0, 1), 1402)
    prices = machine.prices()
    print(
        "states",
        len(machine.table),
        len(prices.table),
        "seconds",
        perf_counter() - start,
        flush=True,
    )
    assert (len(machine.table), len(prices.table)) == (1402, 184)
    opening(machine, "1010111", 82, 83)
    opening(machine, "1010101", 81, 75)
    for word in product("01", repeat=3):
        verify(machine, prices, course(("0",) + word))
    rng = Random(202)
    stones = [(0, 0)] + [(3 * i, rng.getrandbits(1)) for i in range(1, 1000001)]
    start = perf_counter()
    ticks = prices.time(stones)
    print("time", ticks, "seconds", perf_counter() - start, flush=True)
    start = perf_counter()
    total, path = machine.solve(stones)
    print("schedule", total, len(path), "seconds", perf_counter() - start, flush=True)
    count = i = 0
    for leg in path:
        assert leg.start == i and leg.end > i
        dy = stones[leg.end][1] - stones[i][1]
        count += leg.runs + falls(leg.jump, 0)[dy]
        i = leg.end
    assert count == total == ticks and i == len(stones) - 1
    print(
        "falls",
        sum(not e.jump for e in path),
        "runs",
        sum(e.runs for e in path),
        flush=True,
    )

    if len(sys.argv) > 1:
        examples(machine, Path(sys.argv[1]))


if __name__ == "__main__":
    measure()
