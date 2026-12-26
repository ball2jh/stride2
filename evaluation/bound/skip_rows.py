"""Compare level jump shortcuts on shuffled rows, with 128 steps per stone.

Run python evaluation/bound/skip_rows.py [old-plan [new-plan]].
Each planner receives all the stones, including the ones it might skip.
"""

import sys
from itertools import cycle, islice, product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from test_journeys import finish, write
from test_roofs import PLAN

# These periodic pairs exhausted the fit budget when a (4,1) skip
# counted as partial recovery from the preceding (4,2).
PERIODS = (
    (2, 1),
    (2, 0, 2, 2),
    (2, 1, 1, 2),
    (2, -2, -2, -1, 2),
    (2, 0, -2, -2, -1),
    (2, 0, 2, 1, 2),
    (2, 0, 2, 2, 1),
)
OPENINGS = (
    ((2, 0), (2, 0)),
    ((2, 0), (2, 1)),
    ((2, 1), (2, 1)),
    ((2, 1), (1, 2)),
    ((2, 0), (1, 3)),
    ((2, 0), (2, 2)),
    ((1, 2), (2, 0)),
    ((1, 2), (2, 1)),
    ((2, 2), (2, -1)),
)
TURNS = (
    [(2, 0), (2, 1), (1, 2), (2, -1), (1, -2)],
    [(2, 2), (2, -2), (2, 1), (2, -1), (3, 2), (3, -2)],
    [(2, 1), (2, 0), (2, 2), (0, 2), (1, 2)],
    *[
        [(2, z) for z in offsets]
        for offsets in ((-2, 2), (-2, -1, 0, 1, 2), (-1, 0, 1), (1, -1), (-2, -1, 1, 2))
    ],
)
RUN = [(3, 0)] * 4


def bends(n, seed):
    # Alternate the axes. Also try reversing direction every other turn.
    rng = Random(seed)
    row = RUN.copy()
    while len(row) < n:
        for _ in range(rng.randrange(3, 9)):
            row.append(rng.choice([(2, 0), (3, 0), (2, rng.choice([1, -1]))]))
        for _ in range(rng.randrange(4, 11)):
            row.append(rng.choice([(0, 2), (0, 3), (rng.choice([1, -1]), 2)]))
    yield row + RUN

    rng = Random(seed)
    row = RUN.copy()
    sign = 1
    while len(row) < n:
        row.extend((sign * rng.choice([2, 3]), 0) for _ in range(rng.randrange(3, 13)))
        sign *= -1
        row.extend((0, rng.choice([2, 3])) for _ in range(rng.randrange(3, 6)))
    yield row + [(0, 3)] * 4

    rng = Random(seed)
    row = [(2, rng.choice([1, -1])) for _ in range(0, n, 12)]
    yield RUN + [row[i // 12] for i in range(n)] + RUN
    for choices in TURNS:
        rng = Random(seed)
        yield RUN + [rng.choice(choices) for _ in range(n)] + RUN


def rows():
    for n, pattern in product((120, 350, 1000), PERIODS):
        pair = [(2, z) for p in pattern for z in (p // 2, p - p // 2)]
        yield RUN + list(islice(cycle(pair), n)) + RUN
    for n in (100, 350, 1000):
        for pair, lead, sign, swap in product(
            OPENINGS, (0, 1, 4), (-1, 1), (False, True)
        ):
            row = RUN[:lead] + [(x, z * sign) for x, z in pair] * (n // 2) + RUN[:lead]
            yield [(z, x) for x, z in row] if swap else row
        for seed in range(32):
            yield from bends(n, seed)


def courses():
    # Reflections can give the same course. Count it once.
    for row in dict.fromkeys(map(tuple, rows())):
        stones = [(0, 0, 0)]
        for dx, dz in row:
            x, _, z = stones[-1]
            stones.append((x + dx, 0, z + dz))
        yield stones


if __name__ == "__main__":
    plans = sys.argv[1:]
    if len(plans) < 2:
        plans.append(PLAN)
    with TemporaryDirectory() as folder:
        file = Path(folder) / "row.course"
        results = []
        for stones in courses():
            write(file, stones, stones[-1])
            size = len(stones)
            results.append(
                [finish(plan, file, 128 * size, 4096 + 21 * size) for plan in plans]
            )
    for plan, times in zip(plans, zip(*results), strict=True):
        reached = sum(t > 0 for t in times)
        print(f"{plan} {reached}/{len(times)} finished, {sum(times)} ticks")
    if len(plans) == 2:
        both = [(a, b) for a, b in results if a and b]
        faster = sum(b < a for a, b in both)
        slower = sum(b > a for a, b in both)
        print(f"{len(both)} both finished, {faster} faster, {slower} slower")
