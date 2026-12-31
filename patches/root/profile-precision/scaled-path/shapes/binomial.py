"""A three-parameter fit to 15 Bernoulli observations. Run with NumPy and iminuit."""

import math

import iminuit
import numpy as np


def exact():
    # The first two groups have complementary counts. At fixed beta their
    # fitted logits are -u and +u. The third group always fits exactly.
    center = math.asinh(2 * math.log(3 / 2))

    def profile(beta):
        u = 0.5 * math.sinh(beta)
        return 2 * (5 * math.log1p(math.exp(u)) - 3 * u)

    lo, hi = center, 2.0
    target = profile(center) + 0.5
    assert profile(lo) < target < profile(hi)
    for _ in range(60):
        b = (lo + hi) / 2
        if profile(b) < target:
            lo = b
        else:
            hi = b
    return center, (lo + hi) / 2


def run(dtype):
    k = np.array([2, 3, 1], dtype=dtype)

    def cost(a, beta, g):
        a, b, g = dtype(a), np.sinh(dtype(beta)), dtype(g)
        z = np.array([a, a + b, a - b + g], dtype=dtype)
        return float(np.sum(5 * np.logaddexp(dtype(0), z) - k * z))

    m = iminuit.Minuit(cost, -0.70, 0.45, -0.60)
    m.errors = 0.25
    m.errordef = 0.5
    if dtype == np.float32:
        m.precision = 1e-7
    m.migrad(iterate=1, use_simplex=False)
    print(iminuit.__version__, dtype.__name__, m.valid, m.nfcn, m.ngrad)
    if not m.valid:
        return
    m.minos("beta")
    c, r = exact()
    e = m.merrors["beta"]
    x = m.values["beta"]
    print(
        "upper valid, total calls, center, endpoint",
        e.upper_valid,
        m.nfcn,
        x,
        x + e.upper,
    )
    if e.upper_valid:
        print(
            "relative errors in coordinate and displacement",
            (x + e.upper - r) / (r - c),
            e.upper / (r - c) - 1,
        )


if __name__ == "__main__":
    print("reference", *exact())
    run(np.float64)
    run(np.float32)
