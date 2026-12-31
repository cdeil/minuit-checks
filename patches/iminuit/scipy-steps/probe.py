"""Reproduce the SciPy-to-HESSE step problem and test an explicit reseed."""

from argparse import ArgumentParser

from iminuit import Minuit


def evaluate(bounds, center, sigma, reseed):
    def objective(x):
        return ((x - center) / sigma) ** 2

    def gradient(x):
        return [2 * (x - center) / sigma**2]

    fit = Minuit(objective, center, grad=gradient)
    fit.limits["x"] = bounds
    fit.errors["x"] = sigma
    if reseed:
        fit.strategy = 0
    fit.scipy(method="L-BFGS-B")
    if reseed:
        fit.errors["x"] = sigma
        fit.strategy = 1
        fit.hesse()
    sd = fit.covariance["x", "x"] ** 0.5
    print(
        bounds,
        fit.valid,
        fit.accurate,
        sd / sigma,
        fit.errors["x"] / sigma,
        fit.nfcn,
    )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--reseed", action="store_true")
    args = parser.parse_args()
    print("bounds valid accurate covariance_sd/sigma error/sigma calls")
    for bounds, center, sigma in (
        ((0.0, 0.01), 0.004, 0.0002),
        ((1e-12, 5e-12), 2.5e-12, 1e-13),
        ((1.0, 1.01), 1.00001, 1e-6),
    ):
        evaluate(bounds, center, sigma, args.reseed)


if __name__ == "__main__":
    main()
