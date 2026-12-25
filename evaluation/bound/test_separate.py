"""Run with python -m unittest discover -s evaluation/bound (needs SciPy)."""

import unittest
from fractions import Fraction
from itertools import product
from random import Random

from separate import AIR, JUMP, RADIUS, SCALE, UNIT, check, extreme, separate


def exhaustive(steps, weights, forbidden=()):
    # Send an impulse forward from each tick and count its contribution
    # to each checkpoint. No backward recurrence or choice of last reset.
    best = 0
    for resets in product([False, True], repeat=len(steps) - 1):
        if any(resets[i - 1] for i in forbidden):
            continue
        score = 0
        for i, (_, push) in enumerate(steps):
            price = 0j
            place, speed = 0, 1
            for j in range(i, len(steps)):
                place += speed
                price += place * weights.get(j + 1, 0)
                if j < len(resets):
                    speed *= 0 if resets[j] else steps[j][0] / 1000
            score += abs(price) * push / UNIT
        best = max(score, best)
    return best


class Separation(unittest.TestCase):
    def test_every_reset_mask(self):
        rng = Random(13)
        for n in range(1, 11):
            steps = rng.choices([AIR, JUMP], k=n)
            ticks = sorted(rng.sample(range(1, n + 1), k=min(n, 4)))
            prices = [(rng.randint(-3, 3), rng.randint(-3, 3)) for t in ticks]
            weights = [complex(a, b) for a, b in prices]
            exact = exhaustive(steps, dict(zip(ticks, weights)))
            places = extreme(steps, ticks, weights)
            self.assertAlmostEqual(
                exact, sum((p.conjugate() * w).real for p, w in zip(places, weights))
            )
            _, cap = check(steps, [(t, 0, 0) for t in ticks], prices)
            excess = cap / (UNIT * SCALE) - exact
            self.assertGreaterEqual(excess, -1e-12)
            self.assertLessEqual(excess, n / SCALE)

    def test_restricted_resets(self):
        steps = [AIR, JUMP, AIR, (0, 2611), AIR, AIR, AIR]
        ticks = [2, 5, 7]
        prices = [(1, -3), (-4, 7), (2, -5)]
        weights = [complex(x, z) for x, z in prices]
        for mask in product([False, True], repeat=6):
            forbidden = {i for i, ban in enumerate(mask, 1) if ban}
            exact = exhaustive(steps, dict(zip(ticks, weights)), forbidden)
            path = extreme(steps, ticks, weights, forbidden)
            score = sum((p.conjugate() * w).real for p, w in zip(path, weights))
            self.assertAlmostEqual(exact, score)
            _, cap = check(steps, [(t, 0, 0) for t in ticks], prices, forbidden)
            self.assertAlmostEqual(exact, cap / (UNIT * SCALE))

    def test_turns_and_controls(self):
        steps = [JUMP if i in (1, 10) else AIR for i in range(1, 18)]
        for mid, goal, expected in [
            (2, (4, -1), True),
            (2, (4, 0), False),
            (2, (5, 0), True),
            (-2, (5, 0), True),
            (-2, (5, -1), False),
        ]:
            contacts = [(8, 2, mid), (17, *goal)]
            self.assertEqual(separate(steps, contacts) is not None, expected)
        # The old free-flight separation fails when speed can be dropped.
        need, cap = check(steps, [(8, 2, 2), (17, 4, -1)], [(0, 11), (3, -5)])
        self.assertLess(need, cap)

    def test_three_landings_need_all_three_prices(self):
        steps = [JUMP if i in (1, 10, 19) else AIR for i in range(1, 27)]
        contacts = [(8, 2, 2), (17, 4, 0), (26, 8, 3)]
        weights = separate(steps, contacts)
        self.assertIsNotNone(weights)
        need, cap = check(steps, contacts, weights)
        self.assertGreater(need, cap)

        # Drop any one checkpoint. These rational pushes reach both others
        # without a reset. Each pair is a fraction of the push, in percent.
        self.check_deletions(
            steps,
            contacts,
            100,
            [
                [(99, -13), (86, 50), (78, 62)],
                [(71, 70), (99, 2), (99, 2)],
                [(70, 70), (72, -69), (0, 0)],
            ],
        )

    def test_six_landings_need_all_six_prices(self):
        steps = [JUMP if i % 9 == 1 else AIR for i in range(1, 54)]
        contacts = [(8, 1, 2), (17, 4, 0), (26, 7, 2), (35, 10, 0), (44, 13, 3), (53, 17, 2)]
        prices = [(0, 11), (0, -7), (0, 7), (0, -10), (0, 6), (4, 0)]
        need, cap = check(steps, contacts, prices)
        self.assertGreater(need, cap)

        # One push direction and fraction per leg, in thousandths.
        self.check_deletions(
            steps,
            contacts,
            1000,
            [
                [(984, -156), (786, 615), (995, -87), (967, -240), (566, 819), (994, -105)],
                [(761, 647), (995, -89), (961, -270), (995, -98), (586, 806), (990, -125)],
                [(754, 654), (819, -566), (995, -20), (957, 290), (794, 602), (995, -98)],
                [(730, 678), (781, -623), (851, 518), (995, 98), (995, 87), (995, -98)],
                [(753, 654), (818, -567), (891, 448), (904, -418), (993, 108), (957, 290)],
                [(768, 640), (841, -532), (909, 405), (923, -373), (505, 859), (-773, -634)],
            ],
        )

    def check_deletions(self, steps, contacts, scale, witnesses):
        self.assertEqual(len(witnesses), len(contacts))
        for skip, pushes in enumerate(witnesses):
            for axis in (0, 1):
                p = v = 0
                j = 0
                for tick, (drag, power) in enumerate(steps, 1):
                    x, z = pushes[j]
                    self.assertLessEqual(x * x + z * z, scale**2)
                    v += Fraction(pushes[j][axis] * power, scale * UNIT)
                    p += v
                    v *= Fraction(drag, 1000)
                    if tick == contacts[j][0]:
                        if j != skip:
                            self.assertLess(abs(p - contacts[j][axis + 1]), Fraction(RADIUS, UNIT))
                        j += 1
                self.assertEqual(j, len(contacts))


if __name__ == "__main__":
    unittest.main()
