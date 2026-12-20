"""Check the profile interval under changes of units for the same bounded fit."""

from itertools import product
from math import expm1, log1p

from iminuit import Minuit


def fit(unit: float, left: float, right: float, skew: float, slope: float) -> None:
    def cost(x: float, y: float) -> float:
        z = x / unit
        residual = expm1(skew * z) / skew if skew else z
        return residual**2 + (y - slope * z) ** 2

    # Minimizing over y leaves only the first term. Invert it at cost = 1.
    lo = max(-left, log1p(-skew) / skew if skew else -1.0)
    hi = min(right, log1p(skew) / skew if skew else 1.0)
    m = Minuit(cost, x=0, y=0)
    m.errors = (unit, 1)
    m.limits["x"] = (-left * unit, right * unit)
    m.migrad()
    assert m.valid and m.fval < 1e-8
    calls = m.nfcn
    m.minos("x")
    e = m.merrors["x"]
    lower = (m.values["x"] + e.lower) / unit
    upper = (m.values["x"] + e.upper) / unit
    accurate = max(abs(lower - lo), abs(upper - hi)) < 0.01
    print(
        unit,
        left,
        right,
        skew,
        slope,
        lo,
        hi,
        lower,
        upper,
        m.nfcn - calls,
        int(e.is_valid),
        int(e.is_valid and accurate),
    )


def main() -> None:
    print("unit left right skew slope lo hi lower upper calls valid pass")
    distances = (0.25, 0.75, 1.01, 1.25, 2, 10)
    for args in product(
        (1.0, 1e-12, 1e-15, 1e-16, 1e-18, 1e-24),
        distances,
        distances,
        (-0.5, 0, 0.5),
        (0, 1.5),
    ):
        fit(*args)


if __name__ == "__main__":
    main()
