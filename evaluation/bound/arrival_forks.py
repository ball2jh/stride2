"""Run python evaluation/bound/arrival_forks.py [plan] to measure fork schedules.

The asymmetric cases were chosen for difficulty. Keep every reflection
and quarter turn, since the order of the graph's candidate moves matters.
"""

import sys
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from test_journeys import crossed, finish, write
from test_roofs import PLAN

# Relative x,z of first landing, both forks, merge and next landing.
FORKS = [
    ((2, 1), (5, 3), (5, -1), (8, 1), (11, -1)),
    ((2, 2), (5, 3), (5, 1), (8, 1), (11, -1)),
    ((2, 1), (4, 4), (4, 0), (7, 2), (10, 0)),
    ((2, 2), (4, 4), (4, 0), (7, 2), (10, 0)),
    ((2, 1), (4, 4), (4, 1), (6, 1), (9, 3)),
    ((2, 1), (4, 4), (4, 0), (6, 1), (9, 3)),
    ((2, 1), (4, 4), (4, 1), (6, 1), (9, -1)),
    ((2, 1), (4, 4), (4, -1), (6, 1), (9, -1)),
    ((2, 1), (4, 4), (4, 2), (6, 1), (9, -1)),
    ((2, 1), (4, 4), (4, 0), (6, 1), (9, -1)),
    ((2, 1), (5, 3), (5, 1), (8, 1), (10, -2)),
    ((2, 1), (5, 3), (5, -1), (8, 1), (10, -2)),
    ((2, 1), (5, 3), (5, 0), (8, 1), (10, -2)),
    ((2, 2), (5, 3), (5, 1), (8, 1), (10, -2)),
    ((1, 2), (4, 4), (4, 2), (7, 2), (9, -1)),
    ((1, 2), (4, 4), (4, 0), (7, 2), (9, -1)),
    ((1, 2), (4, 4), (4, 1), (7, 2), (9, -1)),
    ((1, 2), (4, 4), (4, 0), (7, 2), (10, 0)),
]


def course(case, extra, swap, a, b):
    points = [(0, 0, 0)]
    points.extend((x, y, z) for (x, z), y in zip(case, [1, 2, 2, 3, 4], strict=True))
    x, z = case[-1]
    points.extend((x + 2 * i, 4 + i, z) for i in range(1, 5))
    points.extend((x + 8 + 3 * i, 8, z) for i in range(1, extra + 1))
    for i, (x, y, z) in enumerate(points):
        kind = "start" if i == 0 else "goal" if i + 1 == len(points) else "stone"
        x, z = (z * b, x * a) if swap else (x * a, z * b)
        yield f"{kind} {x} {y} {z}\n"


if __name__ == "__main__":
    plan = sys.argv[1] if len(sys.argv) > 1 else PLAN
    with TemporaryDirectory() as folder:
        path = Path(folder) / "fork.course"
        scores = []
        for n, both, seed in product((4, 32, 100, 1000), (False, True), range(8)):
            rng = Random(seed)
            signs = [rng.choice((-1, 1)) for _ in range(n)]
            stones = list(crossed(signs, both))
            write(path, stones, stones[-1])
            size = len(stones)
            ticks = finish(plan, path, max(10000, 256 * size), max(4097, 21 * size))
            scores.append(0 < ticks <= 54 * n)
        print(f"Repeated forks: {sum(scores)}/{len(scores)} on time")
        for extra in (0, 500):
            scores = []
            for args in product(FORKS, (True, False), (-1, 1), (-1, 1)):
                path.write_text("".join(course(args[0], extra, *args[1:])))
                ticks = finish(plan, path, 100000, 20000)
                scores.append(0 < ticks <= 72 + extra * 12)
            print(
                f"Asymmetric + {extra} level jumps: {sum(scores)}/{len(scores)} on time"
            )
