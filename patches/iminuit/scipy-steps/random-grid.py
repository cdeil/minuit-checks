"""Cross-check bounded SciPy/HESSE covariance on smooth toy functions."""

import math
import warnings
from argparse import ArgumentParser

import numpy as np
from iminuit import Minuit


def make_fit(rng, index, mixed=False, search=False, correlated=False):
    n = 1 + index % 3
    strategy = 1 + index % 2
    sigma = 10 ** rng.uniform(-12, 8, n)
    auxiliary = rng.normal(0, 0.2, (n, n))
    if correlated:
        correlation = auxiliary.T @ auxiliary + 1e-4 * np.eye(n)
        std = np.sqrt(np.diag(correlation))
        correlation = correlation / std[:, None] / std[None, :]
    else:
        correlation = auxiliary.T @ auxiliary + np.eye(n)
    left = 10 ** rng.uniform(-5, 1, n)
    right = 10 ** rng.uniform(-5, 1, n)
    shift = rng.choice([0, 0.1, 1, -1, 1e3], n)
    center = sigma * shift
    fixed = index % 5 == 0
    errordef = 10 ** rng.uniform(-1, 1)
    offset = rng.choice([0, 1, 1e3, 1e6]) * errordef
    bounded = rng.choice([0, 1, 2, 3], n, p=[0.6, 0.15, 0.15, 0.1])
    quartic = (index % 2) * rng.uniform(0, 0.3, n) / (left + right) ** 2

    def parts(x):
        z = (x[fixed:] - center) / sigma
        p = correlation @ z
        return z, p

    def objective(x):
        z, p = parts(x)
        return offset + errordef * (z @ p + quartic @ z**4)

    def gradient(x):
        z, p = parts(x)
        g = errordef * (2 * p + 4 * quartic * z**3) / sigma
        return np.r_[0.0, g] if fixed else g

    start = center if not search else center + 0.1 * (right - left) * sigma
    grad = None if mixed and index % 4 == 0 else gradient
    m = Minuit(objective, np.r_[0.0, start] if fixed else start, grad=grad)
    m.errordef = errordef
    m.strategy = strategy
    if fixed:
        m.fixed[0] = True
    pairs = zip(center - left * sigma, center + right * sigma, bounded)
    bounds = [
        (low if mode in (0, 1) else None, high if mode in (0, 2) else None)
        for low, high, mode in pairs
    ]
    m.limits[fixed:] = bounds
    m.errors[fixed:] = sigma * (10 ** rng.uniform(-6, 2, n))
    target = np.linalg.inv(correlation)
    scale = np.sqrt(np.diag(target))
    return m, target, center, sigma, scale, fixed


def assess(m, target, center, sigma, scale, fixed, explicit):
    try:
        if explicit:
            strategy = m.strategy.strategy
            m.strategy = 0
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m.scipy(method="L-BFGS-B")
            if explicit:
                m.strategy = strategy
                m.hesse()
    except (ValueError, RuntimeError) as err:
        return type(err).__name__, False, False, math.nan, math.nan, m.nfcn
    drift = np.max(abs(np.asarray(m.values[fixed:]) - center) / sigma)
    if m.covariance is None:
        return "miss", m.valid, m.accurate, math.nan, drift, m.nfcn
    cov = np.asarray(m.covariance)[fixed:, fixed:]
    cov = cov / sigma[:, None] / sigma[None, :]
    sd = np.sqrt(np.diag(cov))
    relative = max(
        np.max(abs(sd / scale - 1)),
        np.max(abs(cov - target) / (scale[:, None] * scale[None, :])) / 2,
    )
    good = m.valid and m.accurate and drift < 1e-6 and relative < 0.02
    return "pass" if good else "miss", m.valid, m.accurate, relative, drift, m.nfcn


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=3000)
    parser.add_argument("--seed", type=int, default=728273)
    parser.add_argument("--explicit", action="store_true")
    parser.add_argument("--mixed", action="store_true")
    parser.add_argument("--search", action="store_true")
    parser.add_argument("--correlated", action="store_true")
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)
    print("outcome valid accurate relative_error drift calls index")
    for index in range(args.count):
        m, target, center, sigma, scale, fixed = make_fit(
            rng, index, args.mixed, args.search, args.correlated
        )
        print(*assess(m, target, center, sigma, scale, fixed, args.explicit), index)


if __name__ == "__main__":
    main()
