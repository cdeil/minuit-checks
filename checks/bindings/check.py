"""Numerical checks of the installed minuit2 wheel against exact answers and iminuit."""

import argparse

import iminuit
import minuit2
import numpy as np


def covariance(package):
    def objective(x, offset, y):
        return offset + x**2 + ((y - 0.8 * x) / 0.6) ** 2

    fit = package.Minuit(objective, x=0.2, offset=1.0, y=0.2)
    fit.fixed["offset"] = True
    fit.migrad().hesse()
    assert fit.valid
    matrix = np.asarray(fit.covariance)
    if package is iminuit:
        matrix = matrix[np.ix_([0, 2], [0, 2])]
    np.testing.assert_allclose(matrix, [[1.0, 0.8], [0.8, 1.0]], rtol=0, atol=1e-6)
    print(package.__name__, "HESSE covariance", matrix.tolist())
    return matrix


def contour(package, offset, axes):
    def objective(x, y):
        return offset + x**2 + 4 * y**2

    fit = package.Minuit(objective, x=0.2, y=0.2)
    level = 0.5
    # The 90% quantile for two degrees of freedom is 2 log(10).
    fit.errordef = level / (2 * np.log(10)) if package is iminuit else level
    fit.migrad()
    assert fit.valid
    kwargs = {"cl": 0.9} if package is iminuit else {}
    points = fit.mncontour(*axes, size=16, **kwargs)
    assert points.shape == (17, 2)
    np.testing.assert_array_equal(points[0], points[-1])
    coordinates = dict(zip(axes, points.T, strict=True))
    delta = objective(**coordinates) - fit.fval
    np.testing.assert_allclose(delta, level, rtol=0, atol=1e-6)
    print(
        f"{package.__name__} CONTOUR {axes} {offset=}, max level error={max(abs(delta - level)):.3g}"
    )


def minos(package, limits, expect_bug):
    trials = []

    def objective(x, y):
        trials.append(x)
        return x**2 + y**2

    fit = package.Minuit(objective, x=0.0, y=0.2)
    fit.limits["x"] = limits
    fit.migrad().hesse()
    assert fit.valid
    trials.clear()
    fit.minos("x")
    err = fit.merrors["x"]
    low = fit.values["x"] + err.lower
    high = fit.values["x"] + err.upper
    print(
        f"{package.__name__} MINOS x sampled in [{min(trials):.8g}, {max(trials):.8g}], "
        f"endpoints [{low:.8g}, {high:.8g}], valid={err.is_valid}"
    )
    left, right = limits
    assert err.at_lower_limit == (left > -1)
    assert err.at_upper_limit == (right < 1)
    crossing = high if err.at_lower_limit else low
    np.testing.assert_allclose(
        crossing, 1 if err.at_lower_limit else -1, rtol=0, atol=1e-5
    )
    if expect_bug:
        assert not err.is_valid
        if err.at_lower_limit:
            assert min(trials) < left and low < left
        else:
            assert max(trials) > right and high > right
        print("Reproduced out-of-range MINOS trials and endpoint")
    else:
        assert left <= min(trials) <= max(trials) <= right
        assert err.is_valid
        np.testing.assert_allclose(
            low if err.at_lower_limit else high,
            left if err.at_lower_limit else right,
            rtol=0,
            atol=1e-12,
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--expect-bug", action="store_true", help="Require the v0.7.1 MINOS failure"
    )
    args = parser.parse_args()
    np.testing.assert_allclose(
        covariance(minuit2), covariance(iminuit), rtol=0, atol=1e-6
    )
    for engine in (iminuit, minuit2):
        for offset in (0.0, 100.0):
            for axes in (("x", "y"), ("y", "x")):
                contour(engine, offset, axes)
        for limits in ((-0.3, 1.5), (-1.5, 0.3)):
            minos(engine, limits, args.expect_bug and engine is minuit2)
