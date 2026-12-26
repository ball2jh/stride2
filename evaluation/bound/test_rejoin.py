"""A sufficient test for rejoining a free flight with four fixed-length pushes."""

import unittest
from fractions import Fraction as Q
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from test_roofs import PLAN, course, number


def corrections(start, goal, pushes, drag):
    """Solve for the tangent response to the goal and to each radial loss."""
    x, z, v, w = start
    for a, b in pushes:
        x, z = x + v + a, z + w + b
        v, w = drag * (v + a), drag * (w + b)
    error = [goal[i] - y for i, y in enumerate((x, z, v, w))]

    # Each column sends its push through the remaining free moves.
    radial = []
    place, speed = Q(0), Q(1)
    for a, b in reversed(pushes):
        place, speed = 1 + drag * place, drag * speed
        radial.append((place * a, place * b, speed * a, speed * b))
    tangent = [(-b, a, -d, c) for a, b, c, d in radial]
    rows = [list(row) for row in zip(*tangent, error, *radial)]
    for j in range(4):
        pivot = next((i for i in range(j, 4) if rows[i][j]), None)
        if pivot is None:
            return None
        rows[j], rows[pivot] = rows[pivot], rows[j]
        rows[j] = [x / rows[j][j] for x in rows[j]]
        for i in range(4):
            if i != j:
                rows[i] = [x - rows[i][j] * y for x, y in zip(rows[i], rows[j])]
    return max(abs(row[4]) for row in rows), max(sum(map(abs, row[5:])) for row in rows)


class Rejoin(unittest.TestCase):
    def test_four_turns(self):
        # Moves 397 to 400 on wave/vary 404. Start after the local fit,
        # aim at the original endpoint. Take binary64 inputs as rationals.
        start = (
            Q(3.1446912635169446), Q(105.32791490093486),
            Q(0.09320374868770402), Q(0.07155884483829432),
        )
        goal = (
            Q(3.692444729887707), Q(105.66025024399418),
            Q(0.14162522239961067), Q(0.07628777586102184),
        )
        pushes = [
            (Q(0.02472015823763505), Q(0.008056895843943849)),
            (Q(0.023725666917794673), Q(0.010634496849392583)),
            (Q(0.023917870603485505), Q(0.010194864380108262)),
            (Q(0.025355563300141135), Q(0.005752843094193697)),
        ]
        k = Q(0.9100000262260437)
        d, c = corrections(start, goal, pushes, k)
        r = Q(8, 10**6)
        self.assertLess(d, r / 2)
        self.assertLess(c, 37)
        self.assertLess(2 * c * r, 1)
        self.assertIsNone(corrections(start, goal, [pushes[0]] * 4, k))

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_keep_the_keys(self):
        # Same player after tick 336. Same sprint keys and launch times.
        # The failed fit's headings are indices into the game's sine table.
        start = (
            "4605472917102301562 4619567317775286272 4636189553834449438 "
            "4591874501126660118 -4633058300709086167 4594108019206210195 1 1 0"
        )
        yaw = [
            -3523, 6968, 6287, -1453, 6988, 6950, 6762, 7112,
            -3842, -19172, -8560, 16625, 4774, 19311, -1175, 6057,
            2506, -1977, -6677, -10616, -13446, -15256, -16815, 11897,
            -1283, 2364, 4327, 5456, 6168, 6651, 6998, 7259,
            7466, 7537, 7590, 7548, 7474, 7350, 7035, 6082,
            6088, 6084, 6078, 6073, 6026, 5769, 4774, -4517,
            -4210, -3513, -781, 14459, 4550, -17216, -16684, -16110,
            -15483, -14784, -6866, -5956, -4893, -3817, -4009, -5789,
        ]

        def trace(changes):
            word = []
            for t, angle in enumerate(yaw, 337):
                keys = "wrj" if t in (340, 351, 360, 389) else "war"
                word.append(keys + str(changes.get(t, angle) * 360 / 65536))
            output = check_output(
                [PLAN, path, "--from", start, "--replay", ",".join(word)], text=True
            )
            return {t: line.split() for t, line in enumerate(output.splitlines(), 337)}

        with TemporaryDirectory() as directory:
            path = Path(directory) / "row.course"
            path.write_text("\n".join(course(128, 404, "vary", "wave", 4)) + "\n")
            miss = trace({})
            close = trace({
                340: 2637, 350: 11353, 351: -4422, 355: -17037,
                361: 3826, 362: 5947, 363: 6792, 364: 7228,
            })
            early = trace({
                337: 4850, 340: 2057, 347: 1498, 351: -8974,
                360: 10644, 384: -504, 389: 6701,
            })
        self.assertAlmostEqual(number(miss[369][3]), 99.7)
        self.assertEqual(number(miss[369][6]), 0)
        for flight in (close, early):
            self.assertLess(number(flight[369][3]), 99.7)
            self.assertGreater(number(flight[369][6]), 0.19)
            self.assertGreater(number(flight[375][3]), 101.3)
        # The seven-turn repair leaves sideways one move sooner.
        self.assertLess(number(close[374][1]), 2.3)
        self.assertGreater(number(early[374][1]), 2.3)
        self.assertEqual((close[375][7], early[375][7]), ("1", "0"))
        self.assertEqual((close[380][7], early[380][7]), ("1", "1"))
        for i, goal in zip((1, 3, 4, 6), (3.692445, 105.660250, 0.141625, 0.076288)):
            self.assertAlmostEqual(number(close[400][i]), goal, delta=0.0002)
