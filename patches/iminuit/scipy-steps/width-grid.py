"""Measure bounded SciPy/HESSE errors across widths and bound positions."""

from itertools import product
from math import nan, sqrt

from iminuit import Minuit


def evaluate(lo, w, offset, relative, start_frac, grad, fraction, strat):
    hi = lo + w
    center = lo + fraction * w
    if start_frac == 0.4:
        start = center
    else:
        start = lo + start_frac * w
    sigma = w * relative
    m = Minuit(
        lambda x: offset + ((x - center) / sigma) ** 2,
        start,
        grad=(lambda x: [2 * (x - center) / sigma**2]) if grad else None,
    )
    m.errors[0] = sigma
    m.limits[0] = (lo, hi)
    m.strategy = strat
    try:
        m.scipy()
        error = (
            abs(sqrt(m.covariance[0, 0]) / sigma - 1)
            if m.covariance is not None
            else nan
        )
        drift = abs(m.values[0] - center) / sigma
        return (
            "pass"
            if m.valid and m.accurate and error < 0.02 and drift < 1e-3
            else "miss",
            m.valid,
            m.accurate,
            error,
            drift,
            m.nfcn,
        )
    except (ValueError, RuntimeError) as err:
        return type(err).__name__, False, False, nan, nan, m.nfcn


def main():
    print("outcome valid accurate relative_error drift calls index")
    cases = product(
        (0.0, 1.0, -1.0, 10.0),
        (1.0, 0.1, 0.01, 0.001, 0.0001),
        (0.0, 1.0, 1e6),
        (0.02, 0.1),
        (0.2, 0.4),
        (False, True),
        (0.001, 0.4, 0.5, 0.75, 0.999),
        (1, 2),
    )
    for k, case in enumerate(cases):
        print(*evaluate(*case), k)


if __name__ == "__main__":
    main()
