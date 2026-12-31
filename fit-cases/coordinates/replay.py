"""Compare four coordinate systems for two exact nonlinear least-squares models."""

import argparse
import json
import platform
import warnings
from dataclasses import dataclass
from pathlib import Path

import iminuit
import numpy as np

DIMENSIONS = (1, 2, 3, 10, 20, 100)
METHODS = ("physical", "diagonal", "rotate", "whiten")
PANELS = ("main", "holdout", "sensitivity")
FCN_TARGET = 1e-8
PARAMETER_TARGET = 1e-3
COVARIANCE_TARGET = 0.02


def helmert(size):
    """Orthonormal basis with the mean first and successively larger contrasts."""
    basis = np.zeros((size, size))
    basis[:, 0] = 1 / np.sqrt(size)
    for k in range(1, size):
        norm = np.sqrt(k * (k + 1))
        basis[:k, k] = 1 / norm
        basis[k, k] = -k / norm
    return basis


@dataclass(frozen=True)
class Case:
    size: int
    model: str
    seed: int
    variant: str
    weak: float = 0.02
    strategy: int = 0
    gradient: bool = True

    @property
    def budget(self):
        if self.variant == "expanded":
            return 300 + 50 * self.size
        return 100 + 12 * self.size


class Regression:
    def __init__(self, case):
        self.case = case
        self.basis = helmert(case.size)
        self.weights = np.full(case.size, case.weak)
        self.weights[0] = 1
        rng = np.random.Generator(np.random.PCG64(case.seed))
        self.truth = rng.uniform(-0.75, 0.75, case.size)
        self.start = self.truth + rng.uniform(-1, 1, case.size)
        self.data = self.response(self.truth)

    @staticmethod
    def link(x):
        return x + 0.03 * x**3

    @staticmethod
    def slope(x):
        return 1 + 0.09 * x**2

    def response(self, x):
        if self.case.model == "modes":
            return self.link(self.basis.T @ x)
        return self.basis.T @ self.link(x)

    def residual(self, x):
        return self.weights * (self.response(x) - self.data)

    def jacobian(self, x):
        if self.case.model == "modes":
            return (self.weights * self.slope(self.basis.T @ x))[:, None] * self.basis.T
        return self.weights[:, None] * self.basis.T * self.slope(x)

    def inverse_jacobian(self, x):
        if self.case.model == "modes":
            return self.basis / (self.weights * self.slope(self.basis.T @ x))
        return self.basis / self.weights / self.slope(x)[:, None]

    def information(self, x, residual):
        jacobian = self.jacobian(x)
        if self.case.model == "modes":
            curvature = self.weights * residual * (0.18 * (self.basis.T @ x))
            correction = (self.basis * curvature) @ self.basis.T
        else:
            curvature = (self.basis @ (self.weights * residual)) * (0.18 * x)
            correction = np.diag(curvature)
        return jacobian.T @ jacobian + correction

    def transform(self, method):
        if method == "physical":
            return np.eye(self.case.size), 0
        if method == "rotate":
            return self.basis, 0
        if method == "diagonal":
            sizes = np.linalg.norm(self.jacobian(self.start), axis=0)
            return np.diag(1 / sizes), 1
        if method == "whiten":
            return self.inverse_jacobian(self.start), 1
        raise ValueError(f"Unknown method {method}")

    def check_reference(self):
        identity = np.eye(self.case.size)
        np.testing.assert_allclose(self.basis.T @ self.basis, identity, atol=1e-14)
        np.testing.assert_array_equal(
            self.residual(self.truth), np.zeros(self.case.size)
        )
        for point in (self.truth, self.start):
            jacobian = self.jacobian(point)
            np.testing.assert_allclose(
                jacobian @ self.inverse_jacobian(point), identity, atol=2e-11
            )
            direction = np.cos(np.arange(self.case.size))
            step = 1e-5
            difference = (
                self.residual(point + step * direction)
                - self.residual(point - step * direction)
            ) / (2 * step)
            np.testing.assert_allclose(difference, jacobian @ direction, atol=1e-9)
            left = point - step * direction
            right = point + step * direction
            difference = (
                self.jacobian(right).T @ self.residual(right)
                - self.jacobian(left).T @ self.residual(left)
            ) / (2 * step)
            analytic = self.information(point, self.residual(point)) @ direction
            np.testing.assert_allclose(difference, analytic, atol=1e-9)
        inverse = self.inverse_jacobian(self.truth)
        return inverse @ inverse.T


class BudgetExhausted(Exception):
    pass


class Evaluations:
    def __init__(self, regression, transform, limit, setup=0):
        self.regression = regression
        self.transform = transform
        self.reset(limit, setup)

    def reset(self, limit, setup=0):
        self.limit = limit
        self.setup = setup
        self.fcn = 0
        self.gradient = 0
        self.first_point = None

    @property
    def used(self):
        return self.setup + self.fcn + self.gradient

    def point(self, coordinates):
        return self.regression.start + self.transform @ coordinates

    def objective(self, coordinates):
        if self.used >= self.limit:
            raise BudgetExhausted
        self.fcn += 1
        point = self.point(coordinates)
        if self.first_point is None:
            self.first_point = point
        residual = self.regression.residual(point)
        return residual @ residual

    def grad(self, coordinates):
        if self.used >= self.limit:
            raise BudgetExhausted
        self.gradient += 1
        point = self.point(coordinates)
        residual = self.regression.residual(point)
        return 2 * residual @ self.regression.jacobian(point) @ self.transform

    def counts(self):
        assert self.used <= self.limit
        return {
            "fcn": self.fcn,
            "gradient": self.gradient,
            "setup": self.setup,
            "work": self.used,
        }


def finite(value):
    return float(value) if np.isfinite(value) else None


def relative_operator_error(matrix):
    symmetric = (matrix + matrix.T) / 2
    eigenvalues = np.linalg.eigvalsh(symmetric - np.eye(len(matrix)))
    return float(np.max(np.abs(eigenvalues)))


def stage(minuit, counts, action, covariance_error):
    fcn_before = minuit.nfcn
    gradient_before = minuit.ngrad
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            action()
        except BudgetExhausted:
            assert counts.used == counts.limit
            return dict(
                counts.counts(),
                outcome="budget",
                warnings=[str(item.message) for item in caught],
            )
    assert minuit.nfcn - fcn_before == counts.fcn
    assert minuit.ngrad - gradient_before == counts.gradient
    fmin = minuit.fmin
    return dict(
        counts.counts(),
        outcome="returned",
        valid=fmin.is_valid,
        reached_native_limit=fmin.has_reached_call_limit,
        above_max_edm=fmin.is_above_max_edm,
        edm=finite(fmin.edm),
        edm_goal=finite(fmin.edm_goal),
        fval=finite(minuit.fval),
        accurate_covariance=fmin.has_accurate_covar,
        posdef_covariance=fmin.has_posdef_covar,
        made_posdef_covariance=fmin.has_made_posdef_covar,
        hesse_failed=fmin.hesse_failed,
        covariance_error=covariance_error(minuit.covariance),
        warnings=[str(item.message) for item in caught],
    )


def fit(regression, truth_cov, method):
    case = regression.case
    transform, setup = regression.transform(method)
    # Match the Euclidean length of every nominal physical step at the start.
    steps = 0.1 / np.linalg.norm(transform, axis=0)
    np.testing.assert_allclose(np.linalg.norm(transform * steps, axis=0), 0.1)
    counts = Evaluations(regression, transform, case.budget, setup)
    minuit = iminuit.Minuit(
        counts.objective,
        np.zeros(case.size),
        grad=counts.grad if case.gradient else None,
    )
    minuit.errordef = 1
    minuit.tol = 1e-8
    minuit.strategy = case.strategy
    minuit.errors = steps
    true_jac = regression.jacobian(regression.truth)

    def covariance_error(covariance):
        if covariance is None or not np.all(np.isfinite(covariance)):
            return None
        physical_cov = transform @ np.asarray(covariance) @ transform.T
        relative_cov = true_jac @ physical_cov @ true_jac.T
        relative_variances = np.diag(physical_cov) / np.diag(truth_cov)
        return {
            "relative_operator_error": relative_operator_error(relative_cov),
            "max_relative_variance_error": float(
                np.max(np.abs(relative_variances - 1))
            ),
        }

    migrad = stage(
        minuit,
        counts,
        lambda: minuit.migrad(ncall=case.budget, iterate=1, use_simplex=False),
        covariance_error,
    )
    np.testing.assert_array_equal(counts.first_point, regression.start)
    endpoint = None
    fcn_error = None
    parameter_error = None
    observed_information_error = None
    target = False
    hesse = None
    covariance_pass = False
    hesse_budget = 600 + 6 * case.size**2
    if migrad["outcome"] == "returned":
        endpoint = counts.point(np.asarray(minuit.values))
        residual = regression.residual(endpoint)
        fcn_error = finite(residual @ residual)
        parameter_error = finite(np.max(np.abs(endpoint - regression.truth)))
        if fcn_error is not None:
            inverse_jac = regression.inverse_jacobian(regression.truth)
            information = regression.information(endpoint, residual)
            observed_information_error = relative_operator_error(
                inverse_jac.T @ information @ inverse_jac
            )
        target = (
            migrad["valid"]
            and fcn_error is not None
            and fcn_error <= FCN_TARGET
            and parameter_error is not None
            and parameter_error <= PARAMETER_TARGET
        )
        if migrad["valid"]:
            counts.reset(hesse_budget)
            minuit.strategy = 1
            hesse = stage(
                minuit,
                counts,
                lambda: minuit.hesse(ncall=hesse_budget),
                covariance_error,
            )
            np.testing.assert_array_equal(
                counts.point(np.asarray(minuit.values)), endpoint
            )
            covariance = hesse.get("covariance_error")
            covariance_pass = (
                target
                and hesse.get("valid", False)
                and hesse["accurate_covariance"]
                and hesse["posdef_covariance"]
                and not hesse["made_posdef_covariance"]
                and covariance is not None
                and covariance["relative_operator_error"] <= COVARIANCE_TARGET
            )
    return {
        "dimension": case.size,
        "model": case.model,
        "seed": case.seed,
        "variant": case.variant,
        "weight_ratio": case.weak,
        "method": method,
        "gradient_supplied": case.gradient,
        "migrad_strategy": case.strategy,
        "budget": case.budget,
        "hesse_budget": hesse_budget,
        "start": regression.start.tolist(),
        "truth": regression.truth.tolist(),
        "endpoint": None if endpoint is None else [finite(value) for value in endpoint],
        "fcn_error": fcn_error,
        "parameter_error": parameter_error,
        "observed_information_error": observed_information_error,
        "target": target,
        "covariance_pass": covariance_pass,
        "migrad": migrad,
        "hesse": hesse,
    }


def cases(panel):
    if panel in ("main", "holdout"):
        seed = 12 if panel == "main" else 317
        for size in DIMENSIONS:
            for model in ("modes", "channels") if size > 1 else ("modes",):
                yield Case(size, model, seed, panel)
        return

    for size in (2, 10):
        for model in ("modes", "channels"):
            yield Case(size, model, 12, "near-singular", weak=0.001)
    for size in (3, 20):
        for model in ("modes", "channels"):
            yield Case(size, model, 12, "numerical", gradient=False)
    for size in (3, 20, 100):
        for model in ("modes", "channels"):
            yield Case(size, model, 12, "strategy-1", strategy=1)
    for size in (3, 10, 100):
        for model in ("modes", "channels"):
            yield Case(size, model, 12, "expanded")
    for model in ("modes", "channels"):
        yield Case(10, model, 12, "equal-weights", weak=1)


def report(rows):
    print(
        "variant model method target covariance cap runs fcn grad setup hesse_fcn hesse_grad"
    )
    groups = sorted({(row["variant"], row["model"]) for row in rows})
    for variant, model in groups:
        for method in METHODS:
            matching = [
                row
                for row in rows
                if (row["variant"], row["model"], row["method"])
                == (variant, model, method)
            ]
            if not matching:
                continue
            migrad = [row["migrad"] for row in matching]
            hesse = [row["hesse"] for row in matching if row["hesse"] is not None]
            print(
                variant,
                model,
                method,
                sum(row["target"] for row in matching),
                sum(row["covariance_pass"] for row in matching),
                sum(stage["outcome"] == "budget" for stage in migrad),
                len(matching),
                sum(stage["fcn"] for stage in migrad),
                sum(stage["gradient"] for stage in migrad),
                sum(stage["setup"] for stage in migrad),
                sum(stage["fcn"] for stage in hesse),
                sum(stage["gradient"] for stage in hesse),
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel", nargs="+", choices=PANELS, default=PANELS)
    parser.add_argument(
        "--dimensions", nargs="+", type=int, choices=DIMENSIONS, default=DIMENSIONS
    )
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=METHODS)
    parser.add_argument("--output", type=Path, help="write per-fit JSON Lines")
    args = parser.parse_args()
    version = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "iminuit": iminuit.__version__,
        "system": platform.system(),
        "machine": platform.machine(),
    }

    rows = []
    for panel in args.panel:
        for case in cases(panel):
            if case.size not in args.dimensions:
                continue
            regression = Regression(case)
            truth_cov = regression.check_reference()
            for method in args.methods:
                row = fit(regression, truth_cov, method)
                rows.append(dict(row, platform=version))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("w") as stream:
            for row in rows:
                stream.write(json.dumps(row, allow_nan=False) + "\n")
    report(rows)


if __name__ == "__main__":
    main()
