"""Check variable-projection uncertainty in two small Gaussian decay fits."""

from dataclasses import dataclass

import numpy as np
from iminuit import Minuit
from numpy.polynomial import Polynomial
from numpy.testing import assert_allclose

LIMITS = (0.20, 0.96)


@dataclass(frozen=True)
class Decay:
    y: np.ndarray
    sigma: float
    baseline: bool = False

    @property
    def powers(self):
        return np.arange(self.y.size)

    def design(self, q):
        column = q**self.powers
        if self.baseline:
            return np.column_stack((column, np.ones_like(column)))
        return column[:, None]

    def curvatures(self, point):
        q = point[-1]
        amplitude = point[0]
        j = self.powers
        design = self.design(q)
        first = j * q ** (j - 1)
        second = j * (j - 1) * q ** (j - 2)
        residual = design @ point[:-1] - self.y
        jacobian = np.column_stack((design, amplitude * first))
        gauss_newton = (2 / self.sigma**2) * (jacobian.T @ jacobian)
        hessian = gauss_newton.copy()
        hessian[0, -1] += (2 / self.sigma**2) * (residual @ first)
        hessian[-1, 0] = hessian[0, -1]
        hessian[-1, -1] += (2 / self.sigma**2) * amplitude * (residual @ second)
        return hessian, gauss_newton


class Objective:
    def __init__(self, case, projected):
        self.case = case
        self.projected = projected
        self.fcn = self.grad = self.solves = 0

    def residual(self, point):
        design = self.case.design(point[-1])
        if self.projected:
            self.solves += 1
            linear = np.linalg.lstsq(design, self.case.y, rcond=None)[0]
        else:
            linear = point[:-1]
        return design, linear, design @ linear - self.case.y

    def __call__(self, point):
        self.fcn += 1
        _, _, residual = self.residual(point)
        return residual @ residual / self.case.sigma**2

    def gradient(self, point):
        self.grad += 1
        design, linear, residual = self.residual(point)
        j = self.case.powers
        last = residual @ (linear[0] * j * point[-1] ** (j - 1))
        gradient = (
            np.array([last]) if self.projected else np.r_[design.T @ residual, last]
        )
        return (2 / self.case.sigma**2) * gradient


def real_roots(poly):
    return sorted(
        root.real
        for root in poly.roots()
        if abs(root.imag) < 1e-8 and LIMITS[0] < root.real < LIMITS[1]
    )


def reference(case):
    """Use a rational profile and polynomial roots, without Minuit or lstsq."""
    y = case.y
    columns = [Polynomial.basis(j) for j in case.powers]
    if case.baseline:
        # With an intercept, use (q**j - 1)/(q - 1) to remove a common factor.
        columns = [
            Polynomial(np.ones(j)) if j else Polynomial([0]) for j in case.powers
        ]
        mean = sum(columns) / len(columns)
        columns = [column - mean for column in columns]
        y = y - y.mean()

    denominator = sum(column**2 for column in columns)
    dot = sum(value * column for value, column in zip(y, columns, strict=True))
    numerator = ((y @ y) * denominator - dot**2) / case.sigma**2

    def profile(q):
        return numerator(q) / denominator(q)

    stationary = numerator.deriv() * denominator - numerator * denominator.deriv()
    q = min((*LIMITS, *real_roots(stationary)), key=profile)
    score = profile(q)
    assert LIMITS[0] < q < LIMITS[1]
    hessian = (numerator.deriv(2)(q) - score * denominator.deriv(2)(q)) / denominator(q)
    crossings = real_roots(numerator - (score + 1) * denominator)
    endpoints = [
        max(value for value in crossings if value < q),
        min(value for value in crossings if value > q),
    ]

    column = q**case.powers
    if case.baseline:
        centered = column - column.mean()
        amplitude = (centered @ y) / (centered @ centered)
        point = np.array([amplitude, case.y.mean() - amplitude * column.mean(), q])
    else:
        point = np.array([(column @ y) / (column @ column), q])
    return point, profile, hessian, endpoints


def signed_interval(fit, name):
    error = fit.merrors[name]
    assert error.is_valid and not error.at_lower_limit and not error.at_upper_limit
    assert not error.lower_new_min and not error.upper_new_min
    return fit.values[name] + np.array([error.lower, error.upper])


def fit_decay(case, projected):
    objective = Objective(case, projected)
    names = ("amplitude", "retention")
    if case.baseline:
        names = ("amplitude", "baseline", "retention")
    start = [1.1, 0.1, 0.62] if case.baseline else [1.1, 0.62]
    if projected:
        names, start = names[-1:], start[-1:]

    # Check the supplied gradient away from the stationary point.
    point = np.array(start)
    steps = 1e-6 * np.eye(len(start))
    centered = [
        (objective(point + step) - objective(point - step)) / 2e-6 for step in steps
    ]
    assert_allclose(objective.gradient(point), centered, rtol=2e-8, atol=1e-7)
    objective.fcn = objective.grad = objective.solves = 0

    fit = Minuit(objective, start, grad=objective.gradient, name=names)
    fit.errordef = Minuit.LEAST_SQUARES
    fit.tol = 1e-8
    fit.limits["retention"] = LIMITS
    minos_names = ("retention",) if projected or case.baseline else names
    minos_label = "MINOS(q)" if len(minos_names) == 1 else "MINOS(a,q)"
    operations = (
        ("MIGRAD", fit.migrad),
        ("HESSE", fit.hesse),
        (minos_label, lambda: fit.minos(*minos_names)),
    )
    previous = np.zeros(3, dtype=int)
    measured = []
    for label, run in operations:
        run()
        assert fit.valid
        counts = np.array([objective.fcn, objective.grad, objective.solves])
        assert tuple(counts[:2]) == (fit.nfcn, fit.ngrad)
        assert counts[2] == (counts[0] + counts[1] if projected else 0)
        fcn, grad, solves = counts - previous
        assert fcn > 0
        if label == "MIGRAD":
            assert grad > 0
        if label == "HESSE":
            covariance = np.asarray(fit.covariance).copy()
            assert fit.accurate and np.linalg.eigvalsh(covariance).min() > 0
        measured.append(f"{label} {fcn}/{grad}/{solves}")
        previous = counts
    assert_allclose(fit.covariance, covariance, rtol=0, atol=0)
    method = "projected" if projected else "full"
    print(f"  {method:9s} FCN/grad/solve   {', '.join(measured)}")
    return fit


def check(label, case):
    point, profile, curvature, endpoints = reference(case)
    score = profile(point[-1])
    print(f"{label}: χ²(min)={score:.8f}, retention={point[-1]:.8f}")
    full = fit_decay(case, projected=False)
    projected = fit_decay(case, projected=True)
    assert_allclose(list(full.values), point, atol=1e-6, rtol=0)
    assert_allclose(projected.values["retention"], point[-1], atol=1e-6, rtol=0)

    endpoint_error = score_error = 0.0
    for fit in (full, projected):
        assert_allclose(fit.fval, score, atol=1e-9, rtol=0)
        interval = signed_interval(fit, "retention")
        assert_allclose(interval, endpoints, atol=2e-5, rtol=0)
        delta = np.array([profile(q) - score for q in interval])
        assert_allclose(delta, 1, atol=5e-4, rtol=0)
        endpoint_error = max(endpoint_error, abs(interval - endpoints).max())
        score_error = max(score_error, abs(delta - 1).max())
    if not case.baseline:
        # Fixing a leaves the first observation's residual and can fit the second exactly.
        amplitude_interval = point[0] + case.sigma * np.array([-1, 1])
        assert_allclose(
            signed_interval(full, "amplitude"), amplitude_interval, atol=2e-5, rtol=0
        )

    hessian, gauss_newton = case.curvatures(point)
    linear = hessian[:-1, :-1]
    cross = hessian[:-1, -1]
    sensitivity = np.linalg.solve(linear, -cross)
    assert_allclose(hessian[-1, -1] + cross @ sensitivity, curvature, rtol=1e-10)
    covariance = 2 * np.linalg.inv(hessian)
    variance = projected.covariance["retention", "retention"]
    vector = np.r_[sensitivity, 1]
    recovered = variance * np.outer(vector, vector)
    recovered[:-1, :-1] += 2 * np.linalg.inv(linear)
    assert_allclose(full.covariance, covariance, rtol=2e-3, atol=1e-7)
    assert_allclose(variance, 2 / curvature, rtol=2e-3)
    assert_allclose(recovered, covariance, rtol=2e-3, atol=1e-7)

    conditional_q = np.sqrt(2 / hessian[-1, -1])
    conditional_a = np.sqrt((2 * np.linalg.inv(linear))[0, 0])
    sigma_a, sigma_q = np.sqrt(covariance.diagonal())[[0, -1]]
    assert conditional_q < sigma_q and conditional_a < sigma_a
    print(f"  retention σ joint/fixed-linear: {sigma_q:.6f}/{conditional_q:.6f}")
    print(f"  amplitude σ joint/fixed-retention: {sigma_a:.6f}/{conditional_a:.6f}")
    if case.baseline:
        gauss_newton_sigma = np.sqrt((2 * np.linalg.inv(gauss_newton))[-1, -1])
        print(f"  retention σ with Gauss–Newton curvature: {gauss_newton_sigma:.6f}")
    print(f"  retention Δχ²=1 endpoints: [{endpoints[0]:.6f}, {endpoints[1]:.6f}]")
    print(
        f"  maximum MINOS endpoint / Δχ² error: {endpoint_error:.2g} / {score_error:.2g}"
    )


def main():
    check("Two observations", Decay(np.array([1.0, 0.78]), 0.10))
    rng = np.random.Generator(np.random.PCG64(401))
    sigma = 0.04
    y = 0.25 + 1.5 * 0.65 ** np.arange(8) + rng.normal(0, sigma, size=8)
    check("Noisy decay with baseline", Decay(y, sigma, baseline=True))


if __name__ == "__main__":
    main()
