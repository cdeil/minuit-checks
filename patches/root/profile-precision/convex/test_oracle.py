import unittest
from decimal import Decimal as D
from decimal import localcontext

import numpy as np
from models import model
from oracle import Oracle
from two_bin import reference


class Quadratic:
    design = np.eye(2)
    ridge = np.ones(2)
    center = np.array([0.25, -0.25])
    hessian = np.array([[4.0, 2.0], [2.0, 3.0]])

    def __init__(self, lower=None):
        self.lower = lower

    def evaluate(self, p, order=0):
        delta = p - self.center
        if order == 2:
            return self.hessian
        gradient = self.hessian @ delta
        return gradient if order == 1 else 0.5 * (delta @ gradient)


class OracleTests(unittest.TestCase):
    def test_quadratic_profile_and_roots(self):
        d = Quadratic()
        oracle = Oracle(d)
        np.testing.assert_allclose(oracle.minimum.point, d.center, atol=1e-14)
        nuisance = oracle.fit({0: 1.0})
        np.testing.assert_allclose(nuisance.point, [1.0, -0.75], atol=1e-14)
        self.assertAlmostEqual(nuisance.value, 0.75, places=14)
        for sign in (-1, 1):
            root, clipped = oracle.endpoint(0, sign)
            self.assertAlmostEqual(root, 0.25 + sign * np.sqrt(0.75), places=11)
            self.assertFalse(clipped)

    def test_quadratic_active_bound(self):
        d = Quadratic((1, 0.0))
        oracle = Oracle(d)
        np.testing.assert_allclose(oracle.minimum.point, [0.125, 0], atol=1e-14)
        self.assertAlmostEqual(oracle.minimum.value, 0.0625, places=14)
        for x in (-1.25, 0.125, 0.625):
            y = max(-0.25 - (2 / 3) * (x - 0.25), 0)
            fit = oracle.fit({0: x})
            self.assertAlmostEqual(fit.point[1], y, places=14)
            self.assertAlmostEqual(fit.value, d.evaluate(np.array([x, y])), places=14)
            self.assertLessEqual(fit.gap, 2e-14)
        self.assertEqual(oracle.endpoint(1, -1), (0.0, True))
        with self.assertRaises(ValueError):
            oracle.fit({1: -0.1})

    def test_model_derivatives_and_precision(self):
        p = np.array([-0.5, 0.7, 0.1, 0.2, -0.1])
        h = 2e-5
        for name in ("binomial", "calibration"):
            with self.subTest(name=name):
                d = model(name, 0, True)
                for order in (0, 1, 2):
                    self.assertEqual(
                        d.evaluate(p.astype("float32"), order).dtype, "float32"
                    )
                for order in (0, 1):
                    finite_difference = np.stack(
                        [
                            (
                                d.evaluate(p + h * axis, order)
                                - d.evaluate(p - h * axis, order)
                            )
                            / (2 * h)
                            for axis in np.eye(len(p))
                        ]
                    )
                    np.testing.assert_allclose(
                        d.evaluate(p, order + 1),
                        finite_difference,
                        rtol=2e-8,
                        atol=2e-8,
                    )

    def test_two_bin_exact_profile(self):
        with localcontext() as ctx:
            ctx.prec = 60
            minimum, profile, ends = reference(True)
            _, free_profile, free_ends = reference(False)
            self.assertGreater(minimum, 0)
            self.assertEqual(ends, free_ends)
            self.assertGreater(profile(D(1)), free_profile(D(1)))
            for endpoint in ends:
                self.assertLess(abs(profile(endpoint) - 1), D("1e-50"))


if __name__ == "__main__":
    unittest.main()
