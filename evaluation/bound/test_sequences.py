"""Check the free-flight map independently and replay fresh contact sequences."""

import unittest
from importlib.util import find_spec
from itertools import product
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

if find_spec("scipy") and find_spec("numpy"):
    import numpy as np
    import sequences as seq
else:
    seq = None


def chain(n, spacing, roof, seed):
    rng = Random(seed)
    x = z = low = high = 0
    yield "start 0 0 0"
    for i in range(1, n + 1):
        x += spacing
        z += rng.randint(-1, 1)
        low, high = min(low, z), max(high, z)
        yield ("goal" if i == n else "stone") + f" {x} 0 {z}"
    yield f"fill -3 {roof} {low - 3} {x + 3} {roof} {high + 3}"


@unittest.skipIf(seq is None, "Requires NumPy and SciPy")
class Sequences(unittest.TestCase):
    def test_coefficients(self):
        v = 0.24
        x = 0
        for t in range(1, 39):
            v += 0.3274 if t == 1 else -0.026
            x += v
            v *= 0.546 if t == 1 else 0.91
            a, b, c, d = seq.coefficients(t)
            self.assertAlmostEqual(x, a * (0.24 + 0.3274) - b * 0.026)
            self.assertAlmostEqual(v, c * (0.24 + 0.3274) - d * 0.026)

    def test_one_shift_for_the_whole_flight(self):
        a, b = (0, 0, 0), (4, 0, 1)
        left, right = (1, 2, 0), (3, 2, 1)
        self.assertEqual(seq.clearance(set(), a, b, 12, 0), 0)
        for wall in (left, right):
            self.assertGreater(seq.clearance({wall}, a, b, 12, 0), 0)
        self.assertIsNone(seq.clearance({left, right}, a, b, 12, 0))

    def test_gradient(self):
        # Include a wall active on the rising arc.
        path = ((0, 0, 0), (0, 1, 2), (2, 1, 2))
        levels = seq.Levels({*path, (0, 1, 1)})
        line = seq.Line(levels, path, False)
        angles = np.array([1.27, 1.48, 0.12, -0.3])
        cost, grad = line.loss(angles)
        self.assertGreater(cost, 0)
        for i, step in enumerate(1e-6 * np.eye(len(angles))):
            delta = line.loss(angles + step)[0] - line.loss(angles - step)[0]
            self.assertAlmostEqual(delta / 2e-6, grad[i], places=6)

    @unittest.skipUnless(
        seq and seq.PLAN.is_file(), "Build //evaluation/plan for replay"
    )
    def test_replays(self):
        course = (
            Path(__file__).resolve().parents[1]
            / "challenges/maps/lc-rank-viii/4.course"
        )
        with TemporaryDirectory() as directory:
            path = Path(directory) / "blank.course"
            lines = [
                s for s in course.read_text().splitlines() if not s.startswith("#")
            ]
            path.write_text("\n".join(lines) + "\n")
            result = seq.solve(path)
            self.assertIsNotNone(result)
            keys, _, _, _ = result
            self.assertLessEqual(len(keys), 42)
            families = [(2, 3, 6), (3, 4, 11), (3, 5, 12)]
            for n, seed, (spacing, roof, ticks) in product(
                (16, 64, 128), range(4), families
            ):
                with self.subTest(n=n, seed=seed, roof=roof):
                    layout = chain(n, spacing, roof, seed)
                    path.write_text("\n".join(layout) + "\n")
                    result = seq.solve(path, limit=1)
                    self.assertIsNotNone(result)
                    self.assertEqual(len(result[0]), n * ticks)
