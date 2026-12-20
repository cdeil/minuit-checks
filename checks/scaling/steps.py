# /// script
# requires-python = ">=3.12"
# dependencies = ["gammapy==2.2", "iminuit==2.33.0", "numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Measure the effect of nonlinear starting steps on a synthetic flux fit."""

import math
from collections import Counter
from itertools import product

import numpy as np
from gammapy.modeling import Parameter, Parameters
from gammapy.modeling.iminuit import setup_iminuit


def fit(
    transform: str,
    unit: float,
    start: float,
    step: float,
    upper: float,
    method: str,
) -> tuple[bool, bool, int, float, float]:
    flux = Parameter(
        "flux",
        start * unit,
        error=step * unit,
        min=1e-6 * unit,
        max=upper * unit,
        scale_transform=transform,
    )
    pars = Parameters([flux])
    pars.autoscale()

    def cost() -> float:
        z = (flux.value / unit - 1.5) / 0.1
        return z * z

    m, _ = setup_iminuit(pars, cost)
    if method == "derivative":
        m.errors[0] = flux.error / abs(flux._inverse_transform_derivative(flux.factor))
    elif method == "forward":
        distance = abs(flux.transform(flux.value + flux.error) - flux.factor)
        if distance <= np.sqrt(np.finfo(float).eps) * abs(flux.factor):
            slope = abs(flux._inverse_transform_derivative(flux.factor))
            distance = flux.error / slope if slope > 0 else 1
        m.errors[0] = distance
    initial = m.errors[0]
    m.migrad()
    pars.set_parameter_factors(m.values)
    return (
        bool(m.valid and cost() <= 0.01),
        bool(m.valid),
        m.nfcn,
        initial,
        flux.value / unit,
    )


def main() -> None:
    methods = ("adapter", "derivative", "forward")
    print("example   method   passed valid calls step fit")
    for method in methods:
        print("log", method, *fit("log", 1e-12, 0.001, 0.1, 6.0, method))
    grids = {
        "finite": (
            (1e-24, 1e-12, 1e-6, 1.0, 1e6, 1e12, 1e24),
            (0.001, 0.3, 1.0, 1.5, 3.0, 5.0),
            (1e-6, 0.001, 0.1, 1.0, 10.0),
            (6.0, 1e9),
        ),
        "stress": (
            (1e-15, 1e-3, 1.0, 1e2, 1e18),
            (1e-6, 1e-5, 0.002, 0.23, 1.3, 11.0),
            (1e-7, 0.07, 0.2, 2.0, 17.0),
            (11.0, 1e4, 1e18, math.nan),
        ),
    }
    print("grid transform method total pass false_valid lost calls")
    for name, grid in grids.items():
        for transform in ("log", "sqrt"):
            results = {key: Counter() for key in methods}
            for unit, start, step, upper in product(*grid):
                before = False
                for method in methods:
                    passed, valid, calls, _, _ = fit(
                        transform, unit, start, step, upper, method
                    )
                    if method == "adapter":
                        before = passed
                    results[method].update(
                        total=1,
                        good=int(passed),
                        false_valid=int(valid and not passed),
                        lost=int(before and not passed),
                        calls=calls,
                    )
            for method, row in results.items():
                print(name, transform, method, *row.values())


if __name__ == "__main__":
    main()
