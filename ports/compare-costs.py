"""Compare NativeMinuit CSV costs with iminuit gradients and fixed fixtures."""

import argparse
import csv
import warnings

import numpy as np
from iminuit import Minuit, cost

X = np.array([0.08, 0.21, 0.52, 0.93])
Y = np.array([0.3, 0.4, 0.15, 0.7])
ERROR = np.array([0.3, 0.2, 0.5, 0.4])
EDGES = np.array([0.0, 0.1, 0.4, 0.7, 1.0])
COUNTS = np.array([7.0, 0.0, 10.0, 3.0])


def family(mask, counts=COUNTS, scale=1.0):
    def model(x, theta, slope):
        return theta + slope * x

    def model_grad(x, theta, slope):
        return np.array([np.ones_like(x), x])

    def pdf(x, theta):
        return 1 + theta * (2 * x - 1)

    def pdf_grad(x, theta):
        return np.array([2 * x - 1])

    def logpdf(x, theta):
        return np.log(pdf(x, theta))

    def logpdf_grad(x, theta):
        return np.asarray(pdf_grad(x, theta)) / pdf(x, theta)

    def cdf(x, theta):
        return x + theta * (x**2 - x)

    def cdf_grad(x, theta):
        return np.array([x**2 - x])

    def scaled_pdf(x, theta, log_yield):
        n = np.exp(log_yield)
        return n, n * pdf(x, theta)

    def scaled_pdf_grad(x, theta, log_yield):
        n = np.exp(log_yield)
        return np.array([0, n]), np.array(
            [n * pdf_grad(x, theta)[0], n * pdf(x, theta)]
        )

    def scaled_cdf(x, theta, log_yield):
        return np.exp(log_yield) * cdf(x, theta)

    def scaled_cdf_grad(x, theta, log_yield):
        n = np.exp(log_yield)
        return np.array([n * cdf_grad(x, theta)[0], n * cdf(x, theta)])

    lsq = cost.LeastSquares(X, Y, ERROR, model, grad=model_grad)
    unbinned = cost.UnbinnedNLL(X, pdf, grad=pdf_grad)
    unbinned_log = cost.UnbinnedNLL(X, logpdf, log=True, grad=logpdf_grad)
    ext_unbinned = cost.ExtendedUnbinnedNLL(X, scaled_pdf, grad=scaled_pdf_grad)
    binned = cost.BinnedNLL(counts, EDGES, cdf, grad=cdf_grad)
    ext_binned = cost.ExtendedBinnedNLL(counts, EDGES, scaled_cdf, grad=scaled_cdf_grad)
    if scale != 1.0:

        def scaled_data_pdf(x, theta):
            return pdf(x / scale, theta) / scale

        def scaled_data_grad(x, theta):
            return np.asarray(pdf_grad(x / scale, theta)) / scale

        unbinned = cost.UnbinnedNLL(scale * X, scaled_data_pdf, grad=scaled_data_grad)
    for component in lsq, unbinned, unbinned_log, ext_unbinned, binned, ext_binned:
        component.mask = mask
    return {
        "least_squares": (lsq, [0.14, 0.23]),
        "unbinned": (unbinned, [0.14]),
        "unbinned_log": (unbinned_log, [0.14]),
        "extended_unbinned": (ext_unbinned, [0.14, np.log(4)]),
        "binned": (binned, [0.14]),
        "extended_binned": (ext_binned, [0.14, np.log(20)]),
        "mixed": (lsq + unbinned, [0.14, 0.23]),
    }


def finite_diff(f, x):
    x = np.asarray(x)
    h = 2e-5
    return np.array(
        [
            (f(*(x - 2 * d)) - 8 * f(*(x - d)) + 8 * f(*(x + d)) - f(*(x + 2 * d)))
            / (12 * h)
            for d in np.eye(len(x)) * h
        ]
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("julia_csv")
    args = parser.parse_args()
    configs = {
        "all": family(None),
        "subset": family([True, False, True, False]),
        "one": family([False, False, True, False]),
        "empty": family([False] * 4),
        "zero_counts": family(None, np.zeros(4)),
        "units_1.0": family(None),
        "units_10.0": family(None, scale=10.0),
    }
    with open(args.julia_csv, newline="") as records:
        for row in csv.DictReader(records):
            case, label = row["cost"], row["mask"]
            if label.startswith("rate_"):

                def linear_cdf(x, rate):
                    return x * rate

                def linear_grad(x, rate):
                    return np.array([x])

                component = cost.ExtendedBinnedNLL(
                    [7.0], [0.0, 1.0], linear_cdf, grad=linear_grad
                )
                p = [float(label[5:])]
            else:
                component, p = configs[label][case]
            with warnings.catch_warnings(record=True) as expected_warnings:
                warnings.simplefilter("always", RuntimeWarning)
                py_value, py_grad = component(*p), component.grad(*p)
            julia_value = float(row["normalized_value"])
            julia_grad = np.array([float(row[f"g{i + 1}"]) for i in range(len(p))])
            detail = (
                f"value=({julia_value:.10g},{py_value:.10g}), "
                f"grad=({julia_grad},{py_grad}), ndata=({row['ndata']},{component.ndata}), "
                f"warnings={len(expected_warnings)}"
            )
            if label in {"all", "subset", "one"} or label.startswith("units_"):
                assert np.isclose(julia_value, py_value, rtol=1e-12, atol=1e-12), (
                    case,
                    label,
                    detail,
                )
                assert np.allclose(julia_grad, py_grad, rtol=1e-12, atol=1e-12), (
                    case,
                    label,
                    detail,
                )
                assert np.allclose(
                    finite_diff(component, p), py_grad, rtol=2e-8, atol=1e-8
                ), (case, label, detail)
            if row["valid"]:
                m = Minuit(component, *p, grad=True)
                m.limits[0] = (-0.95, 0.95)
                m.strategy = 2
                m.migrad().hesse()
                detail += (
                    f", fit_valid=({row['valid']},{m.valid}), "
                    f"fmin=({row['normalized_fmin']},{m.fval:.12g}), "
                    f"theta=({row['x1']},{m.values[0]:.10g}), "
                    f"error=({row['error1']},{m.errors[0]:.10g})"
                )
            print(case, label, detail)


if __name__ == "__main__":
    main()
