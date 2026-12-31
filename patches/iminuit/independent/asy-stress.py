"""Measure ASY cost and derivatives against a 115-digit reference."""

import mpmath as mp
import numpy as np
from iminuit.cost import _template_nll_asy_grad, template_nll_asy


def reference(n, mu, variance):
    shape = 1 + mu**2 / variance
    rate = mu / variance
    return (
        mp.loggamma(n + 1)
        + mp.loggamma(shape)
        - mp.loggamma(shape + n)
        + shape * mp.log1p(1 / rate)
        + n * mp.log1p(rate)
    )


def main():
    mp.mp.dps = 115
    rng = np.random.default_rng(814169)
    failures = np.zeros(3, dtype=int)
    max_error = np.zeros(3)
    for index in range(350):
        mean = float(10.0 ** rng.uniform(-5, 12))
        variance = float(mean**2 * 10.0 ** rng.uniform(-40, 5))
        match index % 4:
            case 0:
                observed = float(mean * 10.0 ** rng.uniform(-10, 12))
            case 1:
                observed = float(mean * (1 + rng.uniform(-1e-10, 1e-10)))
            case 2:
                observed = float(rng.poisson(mean))
            case _:
                observed = 0.0
        n_mp, mu_mp, var_mp = map(mp.mpf, (observed, mean, variance))
        expected = np.array(
            [
                reference(n_mp, mu_mp, var_mp),
                mp.diff(lambda x: reference(n_mp, x, var_mp), mu_mp),
                mp.diff(lambda x: reference(n_mp, mu_mp, x), var_mp),
            ],
            dtype=float,
        )
        n, mu, var = np.array([[observed], [mean], [variance]])
        dmu, dvar = _template_nll_asy_grad(n, mu, var)
        actual = np.array([template_nll_asy(n, mu, var), dmu[0], dvar[0]])
        err = np.abs(actual - expected) / (1 + np.abs(expected))
        err = np.where(np.isfinite(err), err, np.inf)
        failures += err >= 1e-7
        max_error = np.maximum(max_error, err)
    for k, label in enumerate(("value", "mean derivative", "variance derivative")):
        print(f"{label}: {failures[k]} failures at 1e-7, largest normalized error {max_error[k]:.6g}")


if __name__ == "__main__":
    main()
