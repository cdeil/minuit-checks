"""Does a NaN count help to understand an invalid fit?

Fits without parameter limits, whose cost is NaN for negative widths or rates. An invalid fit is
repeated from the same start with the limit that the model needs. Quartic fits that never see NaN
serve as control.
"""

import warnings

import numpy as np
from iminuit import Minuit

warnings.simplefilter("ignore")
np.seterr(all="ignore")


def problems(rng):
    x = rng.normal(1, 0.5, 200)
    yield "normal width", (lambda m, s: 2 * np.sum(0.5 * ((x - m) / s) ** 2 + np.log(s))), (rng.uniform(-2, 4), rng.uniform(0.05, 5)), {"s": (1e-9, None)}
    t = rng.exponential(2, 200)
    yield "exponential decay", (lambda tau: 2 * np.sum(t / tau + np.log(tau))), (rng.uniform(0.05, 20),), {"tau": (1e-9, None)}
    b = np.linspace(0, 1, 20)
    n = rng.poisson(20 * np.exp(-3 * b) + 2)
    yield "Poisson counts", (lambda a, k, c: 2 * np.sum((mu := a * np.exp(-k * b) + c) - n * np.log(mu))), (rng.uniform(1, 60), rng.uniform(0.1, 8), rng.uniform(0.1, 10)), {"a": (0, None), "c": (1e-9, None)}
    y = 3 * np.sqrt(b + 0.2) + rng.normal(0, 0.1, 20)
    yield "square root", (lambda a, x0: np.sum(((y - a * np.sqrt(b + x0)) / 0.1) ** 2)), (rng.uniform(0.5, 9), rng.uniform(0.01, 2)), {"x0": (0, None)}
    yield "control", (lambda u, v: (u - 1) ** 4 + 100 * (v - u * u) ** 2), (rng.uniform(-3, 3), rng.uniform(-3, 3)), {}


def fit(f, start, limits, iterate):
    n = 0

    def counted(*args):
        nonlocal n
        r = f(*args)
        n += bool(np.isnan(r))
        return r

    import inspect

    m = Minuit(counted, *start, name=list(inspect.signature(f).parameters))
    m.errordef = 1
    for k, v in limits.items():
        m.limits[k] = v
    m.migrad(iterate=iterate)
    return m.valid, n


print("| Model | iterate | fits | valid | valid with NaN | invalid | invalid with NaN | of these valid with the limit |")
print("|---|---:|---:|---:|---:|---:|---:|---:|")
for iterate in (1, 5):
    table = {}
    for seed in range(500):
        for name, f, start, limits in problems(np.random.default_rng(seed)):
            row = table.setdefault(name, np.zeros(6, int))
            valid, nnan = fit(f, start, {}, iterate)
            row += [1, valid, valid and nnan > 0, not valid, not valid and nnan > 0, 0]
            if not valid and nnan:
                row[5] += fit(f, start, limits, iterate)[0]
    for name, row in table.items():
        print(f"| {name} | {iterate} | " + " | ".join(map(str, row)) + " |")
