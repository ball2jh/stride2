"""Exact all-length certificates for the two-lane schedule compiler.

Run directly to measure a million columns. Passing a directory also refits
selected short schedules to legal keys and saves them for Minecraft replay.
"""

import sys
import unittest
from fractions import Fraction as Q
from importlib.util import find_spec
from itertools import combinations, product
from math import atan2, degrees
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from time import perf_counter

from bends import Leg, dot
from lanes import STATES, TABLE, shortest
from separate import UNIT
from steering import norm
from test_roofs import PLAN, replay

AIR = (910, 2600)
JUMP = (546, 32740)
FLIGHT = (AIR, JUMP) + (AIR,) * 10
R = Q(".76")
CAP = Q(".30")

# Relative position and incoming velocity just before the landing move.
# Use inward-positive z. S is spawn. Z and T follow straight displacements
# of zero and three. C follows a lane switch.
STATES_XZ = {
    "S": (0, 0, 0, 0),
    "Z": (71207, 700025, 71145, 79612),
    "T": (-486104, 711700, 192858, 67937),
    "C": (-760000, 760000, 166895, -193231),
}
# Millionths of unit pushes. A linear program proposed these controls
# using 56 tangent planes per disc and shared endpoint variables. Round,
# drop two pushes and solve for them exactly below. No LP is trusted.
# fmt: off
SEEDS = {
    "SZ": (959758, 276501, 887167, 427237, 984681, 167304, 965941, 239846, 202705, 323118),
    "ST": (959758, 276501, 959758, 276501, 959758, 276501, 982679, 176075, -300364, 792859),
    "ZZ": (-665543, -744742, 665543, 744742, 665543, 744742, 665543, 744742, 665543, 744742, 665543, 744742),
    "ZT": (-483135, -874167, 922765, 382222, 814577, 577973, 814577, 577973, 769597, 634376, 744742, 665543),
    "ZC": (665543, 744742, 665543, 744742, 665543, 744742, 621758, 779660, 665543, 744742, 665543, 744742),
    "TZ": (-18732, -138251, -37229, 163109, 55946, 718178, 825112, 456023, 646073, 755344, 515764, 840228),
    "TT": (0, 0, 498611, 0, 768344, 0, 905899, 299171, 553409, 685469, 661358, 740060),
    "TC": (665543, 744742, 665543, 744742, 621758, 779660, 621758, 779660, 577973, 814577, -95089, 653042),
    "CZ": (55651, -990952, 0, 984681, 141660, 833754, 325220, 929424, 167304, 984681, 891601, -446934),
    "CT": (935695, 213566, 528967, 732029, 899629, 372639, 711872, 683837, 431628, 883665, -487431, 438100),
}
# fmt: on


def endpoints(pair, axis):
    start, end = pair
    shift = (0 if end == "Z" else 3, 4 if end == "C" else 0)
    sign = -1 if end == "C" and axis == 1 else 1
    p, v = (Q(x, 10**6) for x in STATES_XZ[start][axis::2])
    q, w = (Q(sign * x, 10**6) for x in STATES_XZ[end][axis::2])
    return p, v, shift[axis] + q, w


def controls(pair, ticks, axis):
    p, v, y, w = endpoints(pair, axis)
    leg = Leg.from_ticks(ticks)
    d = (y - p) / leg.carry
    draws = [Q(x, 10**6) for x in SEEDS[pair][axis::2]]
    # Repeated ticks share the push vector. Leave the launch and the
    # penultimate pair of air moves free, with independent endpoint effects.
    first = len(ticks) - 11
    a, b, c, f, g = draws[first:]
    u = draws[:first] + [0, a, b, b, c, c, f, f, 0, 0, g]
    demand = (d - v - dot(leg.here, u), w - leg.drag * d - dot(leg.following, u))
    h, q = leg.here, leg.following
    H, Q2 = sum(h[-3:-1]), sum(q[-3:-1])
    determinant = h[first] * Q2 - q[first] * H
    u[first] = (demand[0] * Q2 - demand[1] * H) / determinant
    u[-3] = u[-2] = (h[first] * demand[1] - q[first] * demand[0]) / determinant
    return u


def upper(v, ticks):
    x = 0
    for k, r in ticks:
        v += Q(r, UNIT)
        x += v
        v *= Q(k, 1000)
    return x, v


def excludes():
    """The first displacement price has zero x, negative z. Set both
    displacements of that first leg to zero for the weakest exclusion.
    """
    leg = Leg.from_ticks(FLIGHT)
    b = leg.drag
    prices = [(24 * b, 0), (24, 45), (20, -100), (0, 0)]
    deltas = [(0, 0), (3, 4), (3, -4)]
    earn = 0
    cost = CAP * 24 * b
    last = (0, 0)
    for i, delta in enumerate(deltas):
        pq = list(zip(prices[i], prices[i + 1]))
        d = tuple((p - b * q) / leg.carry for p, q in pq)
        if i == 0:
            assert d[0] == 0 and d[1] < 0
        earn += dot(d, delta) - R * sum(abs(x - y) for x, y in zip(last, d))
        last = d
        cost += sum(
            norm(*(h * p + r * q for p, q in pq))
            for h, r in zip(leg.here, leg.following)
        )
    return earn - R * sum(map(abs, last)), cost


def exhaustive(masks):
    """Independent BFS. Permit even arbitrary lateral and backward moves."""
    sites = [(0, 0)] + [
        (i, j) for i, m in enumerate(masks, 1) for j in range(2) if m & (1 << j)
    ]
    queue = [((0, 0), True)]
    depth = {queue[0]: 0}
    for (i, lane), locked in queue:
        n = depth[(i, lane), locked]
        if i == len(masks):
            return 12 * n
        for j, other in sites:
            cross = j == i + 1 and lane != other
            key = (j, other), cross
            if abs(i - j) <= 1 and not (locked and cross) and key not in depth:
                queue.append(key)
                depth[key] = n + 1


def check_path(masks, path):
    before = (0, 0)
    locked = True
    for i, j in path:
        assert (i, j) == (0, 0) or i >= 1 and masks[i - 1] & (1 << j)
        assert before == (i, j) or i == before[0] + 1
        cross = j != before[1]
        assert not (cross and locked)
        locked = cross
        before = i, j
    assert before[0] == len(masks)


class Lanes(unittest.TestCase):
    def test_all_transitions(self):
        for start, end in product("SZTC", "ZTC"):
            if start in "SC" and end == "C":
                continue
            pair = start + end
            ticks = FLIGHT[1:] if start == "S" else FLIGHT
            pushes = [controls(pair, ticks, j) for j in range(2)]
            for u in zip(*pushes, strict=True):
                self.assertLess(dot(u, u), Q(".999") ** 2, pair)
            for j in range(2):
                x, v, y, w = endpoints(pair, j)
                self.assertLessEqual(abs(x), R)
                for i, ((k, r), a) in enumerate(zip(ticks, pushes[j], strict=True)):
                    v += Q(r, UNIT) * a
                    x += v
                    v *= Q(k, 1000)
                    if not i and start != "S":
                        self.assertLess(abs(x), Q(".80"))
                self.assertEqual((x, v), (y, w))

    def test_impossible(self):
        dx, v = upper(0, FLIGHT[1:])
        self.assertLess(dx, 4 - R)
        self.assertLess(v, CAP)
        dx, v = upper(CAP, FLIGHT)
        self.assertLess(dx + 2 * R, 6)
        self.assertLess(v, CAP)
        need, cost = excludes()
        self.assertGreater(need, Q("91.67"))
        self.assertLess(cost, Q("91.12"))

    def test_all_projections(self):
        # With pre-touchdown windows alone every projected problem fits
        # on the same three moves the joint inequality rules out.
        from test_coupled import impulses

        cols = list(impulses([FLIGHT[1:], FLIGHT, FLIGHT]))
        basis = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
        normals = set()
        for a, b in combinations(cols + basis, 2):
            p = [a[j - 2] * b[j - 1] - a[j - 1] * b[j - 2] for j in range(3)]
            if any(p):
                first = next(t for t in p if t)
                normals.add(tuple(Q(t, first) for t in p))
        self.assertEqual(len(normals), 170)
        for p in normals:
            cap = sum(abs(dot(p, c)) for c in cols)
            pad = sum(map(abs, p)) * R
            need = sum(
                max(0, abs(dot(p, values)) - pad) ** 2
                for values in ((3, 6, 9), (0, 4, 0))
            )
            self.assertLess(need, Q(".955") ** 2 * cap**2)

    @unittest.skipUnless(
        PLAN.is_file() and find_spec("scipy"),
        "Build //evaluation/plan and install SciPy for replay",
    )
    def test_holding_jump(self):
        self.assertIn("sj", record(8, 7))

    def test_paths(self):
        for n in range(7):
            for masks in product((1, 2, 3), repeat=n):
                ticks, path = shortest(masks, trace=True)
                self.assertEqual(ticks, 12 * len(path))
                self.assertEqual(ticks, shortest(masks))
                self.assertEqual(ticks, exhaustive(masks))
                check_path(masks, path)

    def test_states(self):
        self.assertEqual(len(STATES), 9)
        group = [0] * len(TABLE)
        while True:
            seen = {}
            next_group = []
            for row in TABLE:
                key = tuple((d, group[k]) for d, k, _ in row.values())
                next_group.append(seen.setdefault(key, len(seen)))
            if next_group == group:
                break
            group = next_group
        self.assertEqual(len(seen), 5)


def record(n, seed):
    from test_coupled import Chain, headings, square

    rng = Random(seed)
    masks = [rng.randrange(1, 4) for _ in range(n - 1)] + [rng.randrange(1, 3)]
    ticks, path = shortest(masks, True)
    points = [(3 * i, 4 * k) for i, k in path]
    # The sprint kick is too strong on many holds. Jump with the back
    # key instead, reversing the heading to get a .098 push.
    hold = [p == q for p, q in zip(points, [(0, 0)] + points)]
    legs = [
        Leg.from_ticks(t)
        for h in hold
        for t in [((546, 9800),) + FLIGHT[2:] if h else FLIGHT[1:], (AIR,)]
    ]
    boxes = [square(p, r) for p in points for r in (0.754, 0.788)]
    chain = Chain(legs, boxes)
    lines = ["start 0 0 0"]
    for i, m in enumerate(masks, 1):
        for k in range(2):
            if m & (1 << k):
                role = "goal" if i == n else "stone"
                lines.append(f"{role} {3 * i} 0 {4 * k}")
    with TemporaryDirectory() as directory:
        file = Path(directory) / "level.course"
        file.write_text("\n".join(lines) + "\n")
        for controls in headings(chain):
            keys = []
            for i, (a, b) in enumerate(controls):
                if i % 12:
                    key, offset = "war", 45
                elif hold[i // 12]:
                    key, offset = "sj", -90
                else:
                    key, offset = "wrj", 90
                keys.append(key + str(round(degrees(atan2(b, a)) - offset, 6)))
            word = ",".join(keys)
            trace = replay(file, word)
            if [int(s[0]) for s in trace if s[10] == "1"] == [ticks]:
                return f"# best {ticks} {word}\n" + file.read_text()
    raise AssertionError("no replay")


def measure():
    rng = Random(2213)
    masks = [rng.randrange(1, 4) for _ in range(10**6)]
    start = perf_counter()
    ticks = shortest(masks)
    t = perf_counter()
    check, path = shortest(masks, trace=True)
    end = perf_counter()
    assert ticks == check == 12 * len(path)
    check_path(masks, path)
    print(
        ticks,
        "ticks",
        len(path) - len(masks),
        "holding jumps",
        t - start,
        "seconds,",
        end - t,
        "with trace",
    )


if __name__ == "__main__":
    measure()
    if len(sys.argv) > 1:
        folder = Path(sys.argv[1])
        folder.mkdir(parents=True, exist_ok=True)
        for n in (8, 16, 32, 64):
            for seed in range(12):
                (folder / f"{n}-{seed}.course").write_text(record(n, seed))
