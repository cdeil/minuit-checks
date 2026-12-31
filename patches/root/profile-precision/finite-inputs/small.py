"""Two tiny profiles. The input monitor counts calls made by the model itself."""

from math import isfinite, log, log1p
from struct import Struct

import iminuit

single = Struct("f")


def wells(x, y):
    t = y * y
    return 16 + x * x + t * (1 - 5 * t + 3 * t * t)


def counts(x, y, centered=False):
    value = 0.0
    for i, n in enumerate((667, 743, 713, 741, 780, 832)):
        rate = x + (i - 2.5) * y
        residual = rate - n
        if centered:
            value += 2 * (residual - n * log1p(residual / n))
        else:
            value += 2 * (rate - n * log(rate))
    return value


def run(model, start, step, budget, rounded):
    calls = nonfinite = 0

    def objective(x, y):
        nonlocal calls, nonfinite
        calls += 1
        nonfinite += not (isfinite(x) and isfinite(y))
        f = model(x, y)
        return single.unpack(single.pack(f))[0] if rounded else f

    fit = iminuit.Minuit(objective, *start)
    fit.errors = step
    fit.strategy = 0
    fit.migrad(ncall=budget, iterate=1)
    print(
        "float" if rounded else "double",
        "MIGRAD",
        fit.valid,
        calls,
        nonfinite,
        fit.errors,
    )
    calls = nonfinite = 0
    fit.minos("y", ncall=budget)
    e = fit.merrors["y"]
    print(
        "  MINOS calls",
        calls,
        "reported",
        e.nfcn,
        "nonfinite",
        nonfinite,
        "valid sides",
        (e.lower_valid, e.upper_valid),
        "lower minimum",
        (e.lower_new_min, e.upper_new_min),
        "returned y",
        (fit.values["y"] + e.lower, fit.values["y"] + e.upper),
    )


if __name__ == "__main__":
    print("iminuit", iminuit.__version__)
    for rounded in (True, False):
        run(wells, (0.00323, 0), (0.03125, 0.5), 120, rounded)
    for rounded in (True, False):
        run(counts, (744, 29), (8, 4), 180, rounded)
    run(lambda x, y: counts(x, y, centered=True), (744, 29), (8, 4), 180, True)
