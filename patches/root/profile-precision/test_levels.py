"""Independent controls for the likelihood and well scorers."""

import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.special import xlogy

from check_levels import conditional, deviance, load
from check_wells import score
from traces import compare, complete


class Checks(unittest.TestCase):
    def test_signed_deviance(self):
        n = np.array([0, 5, 10, 20, 20, 75])
        y = np.array([1.0, 2.0, 10.0, 20.0 - 1.0e-5, 20.0 + 1.0e-5, 100.0])
        r, d = deviance(n, y)
        np.testing.assert_allclose(r * r, 2 * (y - n + xlogy(n, n / y)), atol=2.0e-14)
        np.testing.assert_allclose(r * d, 1 - n / y, atol=1.0e-15)
        h = 1.0e-5
        plus, _ = deviance(n, y + h)
        minus, _ = deviance(n, y - h)
        np.testing.assert_allclose((plus - minus) / (2 * h), d, rtol=1.0e-7)

    def test_gaussian_crossing(self):
        f = conditional("gauss", 7)
        data = np.random.default_rng(7).normal(1, 2, size=200)
        for sign in (-1, 1):
            self.assertAlmostEqual(
                f("mu", data.mean() + sign * data.std() * np.sqrt(np.expm1(1 / 200))),
                1.0,
            )

    def test_residual_fits(self):
        for kind, name, x in (("expdecay", "tau", 2.0), ("poisson", "s", 80.0)):
            self.assertGreaterEqual(conditional(kind, 0)(name, x), 0.0)

    def test_duplicate_inputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "input.json"
            p.write_text('[["gauss",3,"mu"],["gauss",3,"mu"]]')
            with self.assertRaises(ValueError):
                load(p)

    def test_trace_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = (Path(tmp) / s for s in ("a", "b"))
            points = [[i, i] for i in range(8)] + [[0, 0]]
            for file, result in [
                (a, [1, {}, [], 5]),
                (b, [1, {"x.lower": -1}, points, 7]),
            ]:
                file.write_text(
                    "".join(
                        json.dumps([k, 0, *result]) + "\n"
                        for k in ("gauss", "expdecay", "poisson")
                    )
                )
            stats = compare(a, b, 1)
            self.assertEqual(stats["added_sides"], 3)
            self.assertEqual(stats["added_contours"], 3)
            self.assertEqual(stats["extra_calls"], 6)
            self.assertRaises(ValueError, compare, a, b, 2)
            self.assertRaises(ValueError, complete, [[0, 0]] * 9)
            self.assertRaises(ValueError, complete, points[:-1] + [[1, 1]])

    def test_empty_wells(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "input.txt"
            p.touch()
            with self.assertRaises(ValueError):
                score(p, p, p, 1)


if __name__ == "__main__":
    unittest.main()
