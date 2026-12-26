"""Opposite continuations from one landing on a fixed schedule of rises."""

import unittest
from fractions import Fraction
from pathlib import Path
from random import Random
from subprocess import check_output
from tempfile import TemporaryDirectory

from bends import Leg
from separate import AIR, JUMP, RADIUS, UNIT, check
from test_journeys import crossed, write
from test_roofs import PLAN, number, replay

# The same seven cubes are present on both courses.
COURSES = Path(__file__).resolve().parents[1] / "challenges/jumps/chain"
STEPS = ([JUMP] + [AIR] * 8) * 3 + [JUMP] + [AIR] * 7


class ArrivalForks(unittest.TestCase):
    def test_momentum_sign(self):
        # In the horizontal projection this speed cap holds inductively
        # across any number of jumps, including the drops between forks.
        cap = Fraction(2, 5)
        for drag, push in [AIR, JUMP]:
            self.assertLess((cap + Fraction(push, UNIT)) * Fraction(drag, 1000), cap)
        # From the merge's old footprint, a reset leaves no speed after
        # the landing move. Otherwise that move equals the resulting
        # velocity divided by air drag. Even .099 toward the exit falls
        # short. A later reset cannot beat the positive speed envelope.
        slow = Fraction(99, 1000)
        for reach, speed in [
            (cap + Fraction(AIR[1], UNIT), 0),
            (slow / Fraction(AIR[0], 1000), slow),
        ]:
            for drag, push in STEPS[27:]:
                move = speed + Fraction(push, UNIT)
                reach += move
                speed = move * Fraction(drag, 1000)
            self.assertLess(2 * Fraction(RADIUS, UNIT) + reach, 4)

    def test_same_side(self):
        # In the projection even refitting the entire prefix on the wrong
        # side cannot achieve the target on this schedule. Allow resets.
        for sign in (-1, 1):
            points = [(8, 2, 0), (17, 5, 2 * sign), (26, 7, 0), (35, 9, 4 * sign)]
            weights = [(0, 0), (0, 5 * sign), (0, -16 * sign), (2, 12 * sign)]
            need, cap = check(STEPS, points, weights)
            self.assertGreater(need, cap)

    def test_same_side_after_any_approach(self):
        # Now allow arbitrary incoming speed, but only the .003 speed
        # cutoff, still without collisions. Charge it as extra push.
        # Eliminating the initial speed gives v = D/A * distance + q·u
        # with |u| <= 1. Measure sideways toward this fork's exit.
        def leg(ticks):
            return Leg.from_ticks([(k, r + 300) for k, r in ticks])

        rim = Fraction(RADIUS, UNIT)
        # Same side: from the old footprint at tick 8 to the branch
        # at 17 we go at least 2 - 2*rim. Even turning back immediately,
        # the next jump starts too far out to build enough exit speed.
        a = leg(STEPS[8:17])
        slowest = (2 - 2 * rim) * a.drag / a.carry - sum(map(abs, a.following))
        nearest = 2 - rim + min(0, slowest) - Fraction(AIR[1], UNIT)
        b = leg(STEPS[18:26])
        fastest = (rim - nearest) * b.drag / b.carry + sum(map(abs, b.following))
        place, speed = rim, max(0, fastest)
        for drag, push in STEPS[26:]:
            move = speed + Fraction(push, UNIT)
            place += move
            speed = move * Fraction(drag, 1000)
        self.assertLess(place, 4 - rim)

    def test_opposite_side_composes(self):
        # In the same projection one module ends at rest on the next
        # center. Reflect and translate for any sequence of exits.
        p, v = [0, 0], [0, 0]

        def jump(goal, word):
            for i, control in enumerate(word):
                drag, radius = JUMP if i == 0 else AIR
                self.assertLessEqual(sum(u * u for u in control), 1)
                for axis in (0, 1):
                    v[axis] += Fraction(radius, UNIT) * control[axis]
                    p[axis] += v[axis]
                    v[axis] *= Fraction(drag, 1000)
                    if i + 2 == len(word):
                        self.assertLess(abs(p[axis] - goal[axis]), Fraction(4, 5))
                speed = sum(w * w for w in v)
                self.assertTrue(speed == 0 or speed > Fraction(3, 1000) ** 2)

        # Fractions of the push radius in thousandths. A linear program
        # suggested these vectors. Check them directly with exact numbers.
        for target, a, b, c in [
            ((2, 0), (901, -426), (901, -425), (938, -336)),
            ((5, -2), (984, -155), (967, 242), (594, 801)),
            ((7, 0), (426, 901), (426, 901), (512, 855)),
            ((9, 4), (581, 809), (669, 738), (938, 336)),
        ]:
            word = [a] + [b] * 4 + [c] * 4
            jump(target, [tuple(Fraction(u, 1000) for u in pair) for pair in word])

        # On the drop fix nine air pushes. In bend coordinates the
        # launch has zero speed weight. Solve for braking, then launch.
        leg = Leg.from_ticks([JUMP] + [AIR] * 17)
        h, q = leg.here, leg.following
        launch, brake = [], []
        air = (Fraction(989, 1000), Fraction(-117, 1000))
        for x, w, y, u in zip(p, v, (13, 4), air, strict=True):
            d = (y - x) / leg.carry
            stop = (-leg.drag * d - sum(q[1:10]) * u) / sum(q[10:])
            brake.append(stop)
            launch.append((d - w - sum(h[1:10]) * u - sum(h[10:]) * stop) / h[0])
        jump((13, 4), [launch] + [air] * 9 + [brake] * 8)
        self.assertEqual((p, v), ([13, 4], [0, 0]))

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_opposite_sides(self):
        for sign, name in [(-1, "north"), (1, "south")]:
            path = COURSES / f"crossed-{name}.course"
            record = next(
                s for s in path.read_text().splitlines() if s.startswith("# best ")
            )
            trace = replay(path, record.split()[3])
            self.assertEqual(len(trace), 36)
            self.assertEqual([int(r[0]) for r in trace if r[7] == "1"], [9, 18, 27, 36])
            self.assertLess(abs(number(trace[16][3]) - 0.5 + 2 * sign), 0.80001)
            self.assertLess(abs(number(trace[25][3]) - 0.5), 0.80001)
            self.assertGreater(number(trace[26][6]) * sign, 0.099)
            self.assertEqual(trace[-1][10], "1")

    def check_plan(self, stones, target):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "forks.course"
            write(path, stones, stones[-1])
            out = check_output(
                [PLAN, path, "--limit", "100000", "--horizon", str(21 * len(stones))]
            )
            routes = [s.split() for s in out.splitlines() if s.startswith(b"route ")]
            self.assertTrue(routes)
            _, ticks, _, paid, _, word = routes[-1]
            self.assertLessEqual(int(paid), 100000)
            self.assertLessEqual(int(ticks), target)
            trace = replay(path, word)
            self.assertEqual(len(trace), int(ticks))
            self.assertEqual(
                [i for i, row in enumerate(trace, 1) if row[10] == "1"], [int(ticks)]
            )

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_missed_landing(self):
        # The center estimate prefers (4,2,4). The fit needs (4,2,0).
        # Reconsidering just the first jump cannot separate them.
        stones = [
            tuple(map(int, row.split()[1:]))
            for row in (COURSES / "forked-approach.course").read_text().splitlines()
            if row.startswith(("start ", "stone ", "goal "))
        ]
        x, y, z = stones[-1]
        stones.extend((x + 3 * i, y, z) for i in range(1, 501))
        self.check_plan(stones, 72 + 500 * 12)

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_distant_goal(self):
        # Keep both exits. The 500 jumps beyond one of them decide the
        # direction of the approach to the common landing on tick 27.
        for sign in (-1, 1):
            with self.subTest(sign=sign):
                stones = list(crossed([sign], both=True))[:-1]
                stones.extend((9 + 3 * i, 4, 4 * sign) for i in range(1, 501))
                self.check_plan(stones, 36 + 500 * 12)

    @unittest.skipUnless(PLAN.is_file(), "build //evaluation/plan")
    def test_repeated_forks(self):
        # Change the required approach independently at every fork.
        rng = Random(0)
        signs = [rng.choice((-1, 1)) for _ in range(100)]
        self.check_plan(list(crossed(signs)), 54 * len(signs))


if __name__ == "__main__":
    unittest.main()
