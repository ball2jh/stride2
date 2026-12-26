"""Measure first publication at a fixed limit, and crossings on a budget grid.

Build //evaluation/plan first. Run from the repo root with NumPy and SciPy.
Use --heldout to also score the fit on the reserved courses. Use --forks
alone to run the controlled comparison, including the two cross-replays.
"""

import argparse
import itertools
import math
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

import numpy as np
from scipy.stats import rankdata, spearmanr
from test_forks import forks as generate
from test_roofs import number

HERE = Path(__file__).resolve().parents[1] / "challenges"
PLAN = HERE.parents[1] / "scratch/bazel-bin/evaluation/plan/plan"
OPEN = ["jumps", "routes", "maps", "mixed", "chains", "long", "terrain"]
LIMITS = (2000, 8000, 32000, 128000, 512000, 2000000, 4000000, 6000000)


def replay(path, word):
    raw = subprocess.check_output([PLAN, path, "--replay", word], text=True)
    return [line.split() for line in raw.splitlines()]


def sensitivity(path, word):
    # Give every tick its own yaw so the next tick undoes the perturbation.
    yaw = "0"
    moves = []
    for move in word.split(","):
        keys, angle, tilt = re.fullmatch(r"([a-z]+)([^/]*)(.*)", move).groups()
        yaw = angle or yaw
        moves.append((keys, yaw, tilt))
    starts = [
        i
        for i, (keys, _, _) in enumerate(moves)
        if i == 0 or ("j" in keys and "j" not in moves[i - 1][0])
    ]
    if len(starts) > 12:
        starts = [starts[i * (len(starts) - 1) // 11] for i in range(12)]
    miss = 0
    route = ["".join(move) for move in moves]
    for i in starts:
        keys, yaw, tilt = moves[i]
        old = route[i]
        for delta in (-1, 1):
            route[i] = f"{keys}{float(yaw) + delta}{tilt}"
            miss += not any(r[10] == "1" for r in replay(path, ",".join(route)))
        route[i] = old
    return miss / (2 * len(starts))


def geometry(text):
    blocks = 0
    for line in text.splitlines():
        fields = line.partition("#")[0].split()
        if not fields or fields[0] == "shape":
            continue
        if fields[0] == "goal":
            x, _, z = map(int, fields[-3:])
        if len(fields) == 7:
            blocks += math.prod(
                abs(int(a) - int(b)) + 1 for a, b in zip(fields[1:4], fields[4:])
            )
        else:
            blocks += 1
    return math.hypot(x, z), blocks


def search(path, limit):
    out = subprocess.check_output([PLAN, path, "--limit", str(limit)], text=True)
    return [
        (int(t), int(at))
        for t, at in re.findall(r"^route (\d+) at (\d+)", out, re.MULTILINE)
    ]


def measure(path):
    text = path.read_text()
    match = re.search(r"^# best (\d+) (.+)", text, re.MULTILINE)
    if not match:
        return None
    ticks, word = int(match[1]), match[2]
    trace = replay(path, word)
    assert [int(r[0]) for r in trace if r[10] == "1"] == [ticks] and len(trace) == ticks
    points = [complex(0.5, 0.5)]
    points.extend(complex(number(row[1]), number(row[3])) for row in trace)
    detour = sum(abs(a - b) for a, b in itertools.pairwise(points)) - abs(
        points[-1] - points[0]
    )
    distance, blocks = geometry(text)
    features = [distance, ticks, blocks, sensitivity(path, word), detour]
    trials = [search(path, limit) for limit in LIMITS]
    return features, trials


def matched(ticks, blocks, sensitivity, work):
    # Each course can appear in several pairs. These are descriptive counts.
    more = less = ties = 0
    for a, b in itertools.combinations(range(len(work)), 2):
        if max(ticks[a], ticks[b]) > 1.25 * min(ticks[a], ticks[b]):
            continue
        if max(blocks[a], blocks[b]) > 2 * min(blocks[a], blocks[b]):
            continue
        if sensitivity[a] < sensitivity[b]:
            a, b = b, a
        if sensitivity[a] < sensitivity[b] + 0.5:
            continue
        more += work[a] > work[b]
        less += work[a] < work[b]
        ties += work[a] == work[b]
    print("Work on the more sensitive route, more / less / tied", more, less, ties)


def report(data, weights=None):
    features, trials = zip(*data, strict=True)
    distance, ticks, blocks, sensitivity, detour = np.array(features).T
    times = np.array(
        [[run[-1][0] if run else math.inf for run in row] for row in trials]
    )
    print(len(data), "courses, limits", LIMITS)
    worse = times[:, 1:] > times[:, :-1]
    print("Regressions per adjacent pair", worse.sum(axis=0))
    print("Slower finishes", (worse & np.isfinite(times[:, 1:])).sum(axis=0))
    print("Lost finishes", (worse & np.isinf(times[:, 1:])).sum(axis=0))
    print("Courses with a regression", worse.any(axis=1).sum())
    design = np.column_stack((np.ones(len(data)), np.log1p(blocks), sensitivity))
    for name, target in [
        ("any", np.full_like(ticks, 4096)),
        ("5%", ticks * 105 // 100),
        ("record", ticks),
    ]:
        hits = times <= target[:, None]
        print(
            name,
            "hits",
            hits.sum(axis=0),
            "ever",
            hits.any(axis=1).sum(),
            "losses",
            (hits[:, :-1] & ~hits[:, 1:]).sum(axis=0),
            "gains",
            (~hits[:, :-1] & hits[:, 1:]).sum(axis=0),
        )
        # Failures get a shared last rank. Keep the 2M search independent
        # of all earlier budgets, even when a cheaper run did better.
        work = np.array(
            [
                next(
                    (at for t, at in row[LIMITS.index(2000000)] if t <= goal), math.inf
                )
                for row, goal in zip(trials, target, strict=True)
            ]
        )
        if name == "5%" and weights is None:
            weights = np.linalg.lstsq(design, rankdata(work), rcond=None)[0]
            print("Open fit", weights)
        print("Spearman with distance, ticks, blocks, missed fraction, detour")
        for mask in (
            ticks > 0,
            ticks <= 40,
            (ticks > 40) & (ticks <= 100),
            ticks > 100,
        ):
            corr = [
                spearmanr(col[mask], work[mask]).statistic
                for col in (distance, ticks, blocks, sensitivity, detour)
            ]
            print(
                mask.sum(),
                "courses, hits",
                np.isfinite(work[mask]).sum(),
                "rho",
                np.round(corr, 3),
            )
        if name == "5%":
            matched(ticks, blocks, sensitivity, work)
            first = np.where(hits, LIMITS, np.inf).min(axis=1)
            score = design @ weights
            print(
                "Fit rho for 2M steps and earliest successful limit",
                *(
                    round(float(spearmanr(score, v).statistic), 3)
                    for v in (work, first)
                ),
            )
    return weights


def forks(directory):
    # Delete the unused stone at each fork, keeping the same witness.
    for n in (8, 32, 64, 102, 103, 113, 114, 128, 169):
        rng = Random(1)
        sides = [rng.choice([1, -1]) for _ in range(n)]
        both = generate(sides).splitlines()
        forced = []
        for line in both:
            if line.startswith("stone "):
                x, _, z = map(int, line.split()[1:])
                if z and sides[x // 6 - 1] != z:
                    continue
            forced.append(line)
        for label, lines in (("forced", forced), ("both", both)):
            course = directory / f"{label}.course"
            course.write_text("\n".join(lines) + "\n")
            print(n, label, search(course, 4000000))
        if n == 128:
            # Move one unreachable stand across the z = 20 tile boundary.
            pair = []
            for m in (89, 90):
                course = directory / f"{m}.course"
                high = [
                    f"stone {3 * i} 16 {19 if i <= m else 20}" for i in range(1, 257)
                ]
                course.write_text("\n".join(forced + high) + "\n")
                pair.append(course)
            for course in pair:
                out = subprocess.check_output(
                    [PLAN, course, "--limit", "4000000"], text=True
                )
                t, at, word = re.search(
                    r"^route (\d+) at (\d+) --replay (.+)", out, re.MULTILINE
                ).groups()
                print(course.stem, t, at)
                left, right = (replay(p, word) for p in pair)
                assert left == right and len(left) == int(t) == 3096
                assert [r[0] for r in left if r[10] == "1"] == ["3096"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--heldout", action="store_true")
    parser.add_argument("--forks", action="store_true")
    args = parser.parse_args()
    if args.forks:
        with TemporaryDirectory() as folder:
            forks(Path(folder))
    else:
        weights = None
        with ThreadPoolExecutor(8) as pool:
            for names in [OPEN, ["heldout"]] if args.heldout else [OPEN]:
                files = sorted(
                    p for name in names for p in (HERE / name).rglob("*.course")
                )
                weights = report(
                    [row for row in pool.map(measure, files) if row], weights
                )
