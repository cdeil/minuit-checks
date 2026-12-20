"""Check the transfer from L-BFGS-B into Minuit, with optional post-fit HESSE."""

from itertools import product
from math import floor, log10, nan, sqrt
from sys import argv

from iminuit import Minuit


def run(
    shape: str,
    unit: float,
    position: float,
    step: float,
    strategy: int,
    fixed: bool,
    search: bool,
) -> tuple[str, bool, float, int, float, float, float]:
    # Report in common units. The optimizer sees the corresponding factor.
    if "--step" in argv:
        unit /= step * unit
    elif "--power" in argv:
        initial = (1e8 if shape == "shift" else 0.0) + (0.3 if search else position)
        unit /= 10.0 ** floor(log10(initial * unit))
    offset = 1e8 * unit if shape == "shift" else 0.0
    lower, upper = offset, offset + 4 * unit
    target = offset + position * unit
    start = offset + 0.3 * unit if search else target
    if shape == "lower":
        upper = None
    elif shape == "upper":
        lower, upper, target, start = None, 0.0, -target, -start
    elif shape == "free":
        lower = upper = None
    elif shape == "wide":
        upper = 1e9 * unit

    sigma = 0.1 * unit
    first = []

    def cost(y: float, x: float) -> float:
        if not first:
            first.append(x)
        return ((x - target) / sigma) ** 2 + y**2

    def gradient(y: float, x: float) -> list[float]:
        return [2 * y, (2 * (x - target) / sigma) / sigma]

    m = Minuit(cost, 0.0, start, grad=gradient)
    m.fixed[0] = fixed
    m.limits[1] = (lower, upper)
    m.errors[1] = step * unit
    m.strategy = strategy
    try:
        m.scipy()
    except ValueError as exc:
        if "upper bound is less than" not in str(exc) and "too few interior" not in str(
            exc
        ):
            raise
        return "error", False, nan, 0, nan, nan, nan

    ratio = sqrt(m.covariance[1, 1]) / sigma if m.covariance is not None else nan
    bias = (m.values[1] - target) / unit
    good = m.valid and abs(bias) < 0.001 and abs(m.values[0]) < 0.01
    if strategy:
        good = good and m.accurate and abs(ratio - 1) < 0.02
    return (
        ("pass" if good else "miss"),
        m.valid,
        ratio,
        m.nfcn,
        (first[0] - start) / unit,
        bias,
        m.fval,
    )


def main() -> None:
    print(
        "sample shape unit target step strategy fixed outcome valid sigma calls first_shift bias fval"
    )
    for sample, shape, unit, position, step, strategy, fixed in product(
        ("stationary", "search"),
        ("box", "shift", "lower", "upper", "wide", "free"),
        (1e-15, 1e-12, 1e-9, 1e-6, 1.0, 1e6, 1e12),
        (0.05, 1.5),
        (0.001, 0.1, 1.0),
        (0, 1),
        (True, False),
    ):
        result = run(
            shape,
            1.0 if "--normalized" in argv else unit,
            position,
            step,
            strategy,
            fixed,
            sample == "search",
        )
        print(sample, shape, unit, position, step, strategy, int(fixed), *result)


if __name__ == "__main__":
    main()
