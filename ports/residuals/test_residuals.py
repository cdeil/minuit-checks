"""Check the derivative and error conventions against the shared NIST fixture."""

import json
import unittest

import numpy as np
from run import Calls, gn_errors, migrad, nist, nist_cases, nist_jacobian, trf


class ResidualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = json.loads(nist.FIXTURE.read_text())
        cls.cases = list(nist_cases())

    def test_derivatives_and_certified_standard_errors(self):
        for name, entry in self.entries.items():
            r = nist.residual(name, entry)
            jacobian = nist_jacobian(name, entry)
            for point in [*entry["starts"], entry["solution"]]:
                with self.subTest(model=name, point=point):
                    x = np.asarray(point)
                    h = 2e-5 * np.maximum(np.abs(x), 1e-8)
                    offsets = np.diag(h)
                    fd = np.column_stack(
                        [
                            (r(x - 2 * d) - 8 * r(x - d) + 8 * r(x + d) - r(x + 2 * d))
                            / (12 * size)
                            for d, size in zip(offsets, h, strict=True)
                        ]
                    )
                    exact = jacobian(x)
                    scale = np.linalg.norm(exact, axis=0)
                    self.assertLess(
                        np.max(np.linalg.norm(fd - exact, axis=0) / scale), 1e-3
                    )
            with self.subTest(model=name, error="NIST reference"):
                variance = entry["rss"] / (len(entry["rows"]) - len(entry["solution"]))
                got = gn_errors(jacobian(entry["solution"]), variance)
                np.testing.assert_allclose(got, entry["sd"], rtol=2e-5, atol=0)

    def test_unidentifiable_errors(self):
        self.assertIsNone(gn_errors(np.ones((4, 2)), 1.0))

    def test_external_counts(self):
        case = next(case for case in self.cases if case.name == "nist/DanWood/1")
        jacobian = nist_jacobian("DanWood", self.entries["DanWood"])
        numeric = Calls(case.residual, jacobian)
        result = trf(case, numeric, False)
        self.assertTrue(result["valid"])
        self.assertGreater(numeric.nres, result["nfev"])
        self.assertEqual(numeric.njac, 0)
        analytic = Calls(case.residual, jacobian)
        result = migrad(case, analytic, True)
        self.assertTrue(result["valid"])
        self.assertEqual(analytic.njac, result["njev"])
        self.assertEqual(analytic.nres, result["nfev"] + result["njev"])


if __name__ == "__main__":
    unittest.main()
