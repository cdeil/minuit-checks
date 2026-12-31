"""Confirm the two focused bundled-versus-updated Minuit2 differences."""

from math import expm1, sqrt

import numpy as np
from iminuit import Minuit


def wide_limit():
    calls = []

    def objective(x):
        calls.append(x)
        return (x - 2) ** 2

    fit = Minuit(objective, x=1.25)
    fit.limits["x"] = 0, 1e9
    fit.hesse()
    print("wide limits, first evaluation and final value", calls[0], fit.values["x"])


def float32_minos():
    for seed in (51, 72, 388):
        data = np.random.default_rng(seed).normal(-0.2, 1.7, 180).astype(np.float32)
        n = len(data)
        sigma_fit = np.std(data.astype(float))
        expected = sigma_fit * sqrt(expm1(1 / n))

        def objective(mean, sigma):
            sd = np.float32(sigma)
            z = (data - np.float32(mean)) / sd
            return np.float32(0.5) * np.sum(z * z) + np.float32(n) * np.log(sd)

        fit = Minuit(objective, mean=0.1, sigma=1.3)
        fit.errordef = Minuit.LIKELIHOOD
        fit.limits["sigma"] = 0.1, None
        fit.precision = 1e-7
        fit.migrad().minos()
        interval = fit.merrors["mean"]
        endpoint_error = max(abs(-interval.lower / expected - 1), abs(interval.upper / expected - 1))
        print(
            "float32 mean profile",
            seed,
            fit.valid,
            interval.lower_valid,
            interval.upper_valid,
            endpoint_error,
        )


if __name__ == "__main__":
    wide_limit()
    float32_minos()
