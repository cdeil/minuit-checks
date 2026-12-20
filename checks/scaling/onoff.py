# /// script
# requires-python = ">=3.13"
# dependencies = ["gammapy==2.2", "iminuit==2.33.0", "numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Fit two Poisson counts with the Gammapy adapter and check MINOS independently."""

from functools import lru_cache
from itertools import product
from math import hypot, inf, isclose, isfinite, log, log1p, nan

from gammapy.modeling import Parameter, Parameters
from gammapy.modeling.iminuit import setup_iminuit
from gammapy.stats import wstat
from scipy.optimize import brentq

OFF = 50
TAU = 5
RATE = 10


def deviance(n: int, mu: float) -> float:
    if mu <= 0:
        return inf
    z = (mu - n) / n
    return 2 * n * (z - (log1p(z) if abs(z) < 0.5 else log(mu / n)))


def cost(on: int, x: float, b: float) -> float:
    return deviance(on, RATE * x + b) + deviance(OFF, TAU * b)


def profile(on: int, x: float) -> float:
    """Solve the quadratic for the conditional background in the source region."""
    s = RATE * x
    v = on + OFF - (1 + TAU) * s
    disc = hypot(v, 2 * ((1 + TAU) * OFF * s) ** 0.5)
    b = (v + disc) / (2 * (1 + TAU)) if v >= 0 else 2 * OFF * s / (disc - v)
    return cost(on, x, b)


@lru_cache
def reference(on: int, upper: float) -> tuple[float, float, float, float]:
    best = min(max((on - OFF / TAU) / RATE, 0.0), upper)
    value = profile(on, best)

    def residual(x: float) -> float:
        return profile(on, x) - value - 1

    lo = 0 if residual(0) <= 0 else brentq(residual, 0, best)
    end = min(upper, best + 1.0)
    while residual(end) < 0 and end < upper:
        end = min(end * 2, upper)
    hi = end if residual(end) <= 0 else brentq(residual, best, end)
    # Independent reference, also checked against Gammapy at all three points.
    for x in (best, lo, hi):
        assert isclose(
            profile(on, x), float(wstat(on, OFF, 1 / TAU, RATE * x)), abs_tol=1e-9
        )
    return best, value, lo, hi


def fit(
    on: int, upper: float, unit: float, start: float, step: float, mode: str
) -> list[float]:
    best, value, lo, hi = reference(on, upper)
    # Only the flux units change. The nuisance parameter always uses the same scale.
    flux = Parameter(
        "flux",
        value=start * unit,
        min=0,
        max=upper * unit if isfinite(upper) else nan,
        error=step * unit,
        scale_method="scale10" if mode == "power" else None,
        scale=step * unit if mode == "step" else 1.0,
    )
    background = Parameter("background", value=10, min=0, error=1, scale_method=None)
    pars = Parameters([flux, background])
    pars.autoscale()
    first = []

    def fcn() -> float:
        x = flux.value / unit
        if not first:
            first.append(x)
        return cost(on, x, background.value)

    m, _ = setup_iminuit(pars, fcn)
    m.migrad(ncall=1000)
    x = m.values[0] * flux.scale / unit
    excess = cost(on, x, m.values[1]) - value
    valid = m.valid
    good = valid and -1e-8 <= excess <= 0.01
    calls = m.nfcn
    lower = upper_fit = nan
    reported = accurate = False
    # An interval around a failed fit cannot count as a pass.
    if good:
        m.minos(m.parameters[0], ncall=1000)
        e = m.merrors[0]
        reported = e.is_valid
        lower = x + e.lower * flux.scale / unit
        upper_fit = x + e.upper * flux.scale / unit
        accurate = (
            reported and max(abs(lower - lo), abs(upper_fit - hi)) < (hi - lo) * 0.01
        )
    return [
        best,
        lo,
        hi,
        first[0],
        x,
        excess,
        int(valid),
        int(good),
        calls,
        lower,
        upper_fit,
        int(reported),
        int(accurate),
        m.nfcn - calls,
    ]


def main() -> None:
    print(
        "on upper unit start step mode best low high first x excess valid good calls lower upper_fit reported accurate minos_calls"
    )
    for args in product(
        (3, 10, 11, 25, 40, 55),
        (inf, 4.0, 1e9),
        (1e-12, 1.0, 1e12),
        (0.0, 1e-9, 0.3, 1.5, 3.8),
        (0.1, 1.0, 1e-4),
        ("raw", "power", "step"),
    ):
        result = fit(*args)
        print(*args, *result)


if __name__ == "__main__":
    main()
