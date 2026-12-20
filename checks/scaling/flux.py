# /// script
# requires-python = ">=3.12"
# dependencies = ["gammapy==2.2", "iminuit==2.33.0", "numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Measure the Gammapy to iminuit handoff on a synthetic, exactly soluble flux fit."""

import math

import numpy as np
from gammapy.modeling import Covariance, Parameter, Parameters
from gammapy.modeling.iminuit import setup_iminuit

# Display all results in this flux unit, including for the raw, unscaled fit.
UNIT = 1e-12


def fit(upper: float, method: str | None) -> tuple[float, ...]:
    flux = Parameter(
        "flux",
        value=1.5 * UNIT,
        error=0.1 * UNIT,
        min=0,
        max=upper * UNIT,
        scale_method=method,
        unit="erg cm-2 s-1",
    )
    parameters = Parameters([flux])
    parameters.autoscale()
    calls = []

    def cost():
        x = flux.value / UNIT
        calls.append(x)
        return ((x - 1.5) / 0.1) ** 2

    m, _ = setup_iminuit(parameters, cost)
    start, step = m.values[0], m.errors[0]
    lo, hi = m.limits[0]
    assert math.isclose(start * flux.scale, 1.5 * UNIT, abs_tol=0)
    assert math.isclose(step * flux.scale, 0.1 * UNIT, abs_tol=0)
    assert math.isclose((start - lo) / (hi - lo), 1.5 / upper)
    m.migrad()
    assert m.valid and m.covariance is not None
    parameters.set_parameter_factors(m.values)
    cov = Covariance.from_factor_matrix(parameters, np.asarray(m.covariance))
    return (
        start,
        step,
        calls[0],
        flux.value / UNIT,
        math.sqrt(cov.data[0, 0]) / UNIT,
        m.nfcn,
    )


def main() -> None:
    print("upper\tmethod\tinput\tstep\tfirst\tfitted\tsigma_cov\tcalls")
    for upper in (math.inf, 4.0, 1e9):
        for method in (None, "scale10"):
            row = fit(upper, method)
            print(f"{upper:g}", method or "raw", *(f"{v:.9g}" for v in row), sep="\t")
            if upper == 1e9:
                # A guard in this release displaces the start in both unit systems.
                assert math.isclose(row[2], 953.674, rel_tol=1e-5)
            elif method:
                assert math.isclose(row[2], 1.5, rel_tol=1e-8)
                assert math.isclose(row[4], 0.1, rel_tol=1e-4)


if __name__ == "__main__":
    main()
