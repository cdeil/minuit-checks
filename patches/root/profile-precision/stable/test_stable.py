"""Check constant-offset equivalence and reproduce a wrong zero-offset profile."""

import math
import unittest

import numpy as np
from iminuit import Minuit
from objectives import MODELS, VARIANTS, objective
from oracle import Profile


class EquivalentObjectives(unittest.TestCase):
    def test_equal_differences(self):
        steps = {
            "gauss": (0.25, 0.4),
            "expdecay": (0.1, 0.1, 0.2),
            "poisson": (1.0, 3.0, 0.25, 0.3),
        }
        for kind in MODELS:
            for seed in (0, 24, 243):
                reference, start, _, _ = objective(kind, seed, "raw", np.float64)
                anchor = tuple(start.values())
                x = np.asarray(anchor) + steps[kind]
                y = np.asarray(anchor) - steps[kind]
                expected = reference(*x) - reference(*y)
                for variant in VARIANTS:
                    with self.subTest(kind=kind, seed=seed, variant=variant):
                        cost, _, _, _ = objective(kind, seed, variant, np.float64)
                        self.assertAlmostEqual(
                            cost(*x) - cost(*y), expected, delta=1e-6
                        )
                        cost, _, _, _ = objective(kind, seed, variant)
                        self.assertAlmostEqual(
                            cost(*x) - cost(*y), expected, delta=3e-3
                        )

    def test_gaussian_reference_profiles(self):
        oracle = Profile("gauss", 0)
        mu, sig = oracle.center
        self.assertAlmostEqual(oracle.delta((0,), (mu + sig,)), 200 * math.log(2))
        self.assertAlmostEqual(
            oracle.delta((1,), (2 * sig,)), 200 * (math.log(4) - 0.75)
        )


def well(dtype, offset):
    def cost(x, y):
        x, y = dtype(x), dtype(y)
        u = y - x / (dtype(2) + dtype(2) * x * x)
        w = dtype(0.5) + u / (dtype(1) + u * u)
        return float(
            dtype(offset)
            + x * x
            + dtype(32) * (u * u - dtype(1)) ** 2
            + (dtype(0.1) - dtype(0.875) * x * x) * w
        )

    return cost


def wrong_well():
    for dtype in (np.float32, np.float64):
        for offset in (1024, 0):
            m = Minuit(well(dtype, offset), x=0.0, y=-1.0)
            if dtype is np.float32:
                m.precision = 1e-7
            m.migrad().minos("x")
            error = m.merrors["x"]
            x = m.values["x"] + error.upper
            level = min(x * x, 0.1 + x * x / 8)
            print(dtype.__name__, offset, error.upper_valid, x, level, m.nfcn)
    print("Exact upper endpoint", math.sqrt(7.2))


if __name__ == "__main__":
    wrong_well()
