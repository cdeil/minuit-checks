"""How often does a common uncertainty stop MIGRAD far from the minimum?

A quadratic with unit errors and equal correlations. Centres are uniform in [1, 2],
the start is zero. The exact minimum is zero and every exact error is one.
"""

import numpy as np
from iminuit import Minuit

from cases import equicorrelated


def fit(n, rho, center, grad, strategy, calls=1):
    p = equicorrelated(n, rho, np.ones(n))
    f = lambda x: (x - center) @ p @ (x - center)
    g = (lambda x: 2 * p @ (x - center)) if grad else None
    m = Minuit(f, np.zeros(n), grad=g)
    m.errordef, m.strategy = 1, strategy
    for _ in range(calls):
        m.migrad()
    return m


METHODS = {
    "default": (False, 1),
    "strategy 2": (False, 2),
    "gradient": (True, 1),
    "default twice": (False, 1, 2),
}

if __name__ == "__main__":
    print(
        "| Parameters | 1 − ρ | Method | Valid and wrong | Also accurate | Median rise | Median error |"
    )
    print("|---:|---:|---|---:|---:|---:|---:|")
    for n in (2, 5, 10, 20, 50):
        for gap in (1e-3, 1e-4, 1e-5, 1e-6):
            r = np.random.default_rng([n, round(-np.log10(gap))])
            centers = r.uniform(1, 2, (50, n))
            for name, method in METHODS.items():
                ms = [fit(n, 1 - gap, c, *method) for c in centers]
                bad = [m for m in ms if m.valid and m.fval > 0.01]
                if name == "default" and not bad:  # nothing to compare
                    print(f"| {n} | {gap:.0e} | {name} | 0 / 50 | 0 | | |")
                    break
                rise = f"{np.median([m.fval for m in bad]):.2g}" if bad else ""
                err = f"{np.median([max(m.errors) for m in bad]):.2g}" if bad else ""
                print(
                    f"| {n} | {gap:.0e} | {name} | {len(bad)} / 50 |"
                    f" {sum(m.accurate for m in bad)} | {rise} | {err} |"
                )
