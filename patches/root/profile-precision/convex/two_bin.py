"""Reproduce the two-bin MINOS failure with an exact conditional solution."""

import argparse
import math
from decimal import Decimal as D
from decimal import localcontext
from pathlib import Path

import numpy as np


def exact_cost(x, y):
    z = x / 2 + y
    return 2 * (40 * (1 + x.exp()).ln() - 23 * x + 32 * (1 + z.exp()).ln() - 19 * z)


def reference(bounded):
    x0 = (D(23) / 17).ln()
    z0 = (D(19) / 13).ln()
    minimum = exact_cost(x0, z0 - x0 / 2)

    def profile(x):
        y = z0 - x / 2
        return exact_cost(x, max(y, 0) if bounded else y) - minimum

    def endpoint(sign):
        inside, outside = x0, x0 + sign
        assert profile(inside) < 1 < profile(outside)
        for _ in range(180):
            midpoint = (inside + outside) / 2
            if profile(midpoint) < 1:
                inside = midpoint
            else:
                outside = midpoint
        return (inside + outside) / 2

    return minimum, profile, (endpoint(-1), endpoint(1))


def run(variant, bounded=True, single=True, debug=False):
    import iminuit
    from iminuit import _core

    expected = Path.cwd() / variant / "iminuit"
    for module in (iminuit, _core):
        if Path(module.__file__).resolve().parent != expected:
            raise RuntimeError(f"Unexpected origin for {module.__name__}")
    cast = np.float32 if single else np.float64
    n, k, m, l, a = map(cast, (40, 23, 32, 19, 0.5))
    calls = [0, 0, 0, 0]  # FCN, gradient, and their nonfinite-input subsets.

    def cost(x, y):
        calls[0] += 1
        if not (math.isfinite(x) and math.isfinite(y)):
            calls[2] += 1
            return cast(np.nan)
        x, y = cast(x), cast(y)
        z = a * x + y
        return 2 * (
            k * np.logaddexp(0, -x)
            + (n - k) * np.logaddexp(0, x)
            + l * np.logaddexp(0, -z)
            + (m - l) * np.logaddexp(0, z)
        )

    def grad(x, y):
        calls[1] += 1
        if not (math.isfinite(x) and math.isfinite(y)):
            calls[3] += 1
            return cast(np.nan), cast(np.nan)
        x, y = cast(x), cast(y)
        z = a * x + y
        dz = 2 * (m / (1 + np.exp(-z)) - l)
        dx = 2 * (n / (1 + np.exp(-x)) - k)
        return dx + a * dz, dz

    fit = iminuit.Minuit(cost, x=0, y=0.2, grad=grad)
    if bounded:
        fit.limits["y"] = (0, None)
    fit.errors = 0.2
    fit.precision = 1e-7 if single else None
    fit.print_level = 3 if debug else 0

    def measure(action):
        before = calls.copy()
        result = action()
        assert calls[:2] == [fit.nfcn, fit.ngrad]
        return result, [now - old for now, old in zip(calls, before)]

    _, parent_calls = measure(fit.migrad)
    assert fit.valid and fit.accurate and np.isfinite(fit.covariance).all()
    _, minos_calls = measure(lambda: fit.minos("x"))
    pts, contour_calls = measure(lambda: fit.mncontour("x", "y", cl=0.68, size=8))
    interval = fit.merrors["x"]
    ends = [fit.values["x"] + dx for dx in (interval.lower, interval.upper)]
    with localcontext() as ctx:
        ctx.prec = 60
        minimum, profile, expected = reference(bounded)
        levels = [profile(D(x)) for x in ends]
        assert all(abs(profile(x) - 1) < D("1e-50") for x in expected)
        target = -2 * D("0.32").ln()
        max_contour_error = max(
            (abs((exact_cost(D(x), D(y)) - minimum) / target - 1) for x, y in pts[:-1]),
            default=None,
        )
    print(variant, "exact endpoints", *(f"{v:.12f}" for v in expected))
    print("MIGRAD calls", parent_calls)
    print(
        "MINOS valid", interval.lower_valid, interval.upper_valid, "calls", minos_calls
    )
    print("MINOS reported endpoints", *(f"{v:.12f}" for v in ends))
    print("MINOS reported-coordinate levels", *(f"{v:.12f}" for v in levels))
    vertices = max(0, len(pts) - 1)
    print("Contour vertices", vertices, "calls", contour_calls)
    if vertices:
        print("Maximum contour level error", f"{max_contour_error:.8g}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("variant")
    parser.add_argument("--free", action="store_true")
    parser.add_argument("--double", action="store_true")
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()
    run(args.variant, not args.free, not args.double, args.debug)
