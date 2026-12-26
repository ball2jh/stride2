"""Check the ordered wall constraints and a full-height drop."""

import unittest
from importlib.util import find_spec
from subprocess import check_output
from tempfile import TemporaryDirectory

from test_roofs import PLAN, number, replay

if find_spec("scipy") and find_spec("numpy"):
    import contact_fit as model
    import numpy as np
else:
    model = None


@unittest.skipIf(model is None, "Requires NumPy and SciPy")
class Contacts(unittest.TestCase):
    def test_gradient(self):
        # Multiple walls can charge the same turn. Include positions
        # both above and below target and both orders of the axes.
        cap = np.full((7, 2, 2), np.inf)
        cap[3, 0, 1] = -0.5
        cap[6, 1, 0] = -1.5
        lead = [(2, 0, -1), (2, 0, -1), (4, 1, 1)]
        loss = model.objective([0, 1, 0, 0, 0, 0], [1, 1, 0, 0, 0, 0], cap, lead, 0)
        q = np.arange(6) * -0.31
        _, grad = loss(q)
        for d, value in zip(np.eye(len(q)), grad, strict=True):
            delta = d * 1e-6
            self.assertAlmostEqual(
                (loss(q + delta)[0] - loss(q - delta)[0]) / 2e-6, value
            )

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_maze(self):
        path = model.root / "routes/maze/1.course"
        word = next(
            s.split()[3]
            for s in path.read_text().splitlines()
            if s.startswith("# best ")
        )
        rows = check_output([PLAN, path, "--replay", word], text=True).splitlines()
        turns, fresh = model.refit(path, rows, *model.read(path), ordered=True)
        self.assertGreater(turns, 0)
        self.assertTrue(fresh)
        self.assertNotEqual(fresh, word)
        self.assertEqual(replay(path, fresh)[-1][10], "1")

    @unittest.skipUnless(PLAN.is_file(), "Build //evaluation/plan for replay")
    def test_drop(self):
        with TemporaryDirectory() as folder:
            path, start, word = model.deep(folder)
            self.assertTrue(word)
            rows = check_output(
                [PLAN, path, "--from", start, "--replay", word], text=True
            )
        trace = [line.split() for line in rows.splitlines()]
        self.assertEqual([int(row[0]) for row in trace if row[7] == "1"], [151])
        self.assertEqual(trace[-1][10], "1")
        for tick, x, z in [(73, -4, 17), (118, 3, 26)]:
            for row in trace[tick - 1 : tick + 1]:
                self.assertLess(abs(number(row[1]) - x - 0.5), 0.2)
                self.assertLess(abs(number(row[3]) - z - 0.5), 0.2)
