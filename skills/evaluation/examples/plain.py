"""Reproduce the five fits and count every objective and gradient evaluation."""

from functools import wraps
from math import exp, isclose, sqrt

import numpy as np
from iminuit import Minuit


class Evaluations:
    def __init__(self, budget):
        self.budget = budget
        self.cost_calls = 0
        self.gradient_calls = 0

    def track(self, function, *, gradient=False):
        @wraps(function)
        def counted(*args):
            if self.cost_calls + self.gradient_calls >= self.budget:
                raise RuntimeError(f"Budget of {self.budget} evaluations exhausted")
            if gradient:
                self.gradient_calls += 1
            else:
                self.cost_calls += 1
            return function(*args)

        return counted

    def show(self):
        print(
            f"cost={self.cost_calls}, gradient={self.gradient_calls}, "
            f"total={self.cost_calls + self.gradient_calls}/{self.budget}"
        )


def fit_setup(cost, start, steps, errordef, *, gradient=None):
    fit = Minuit(cost, *start, grad=gradient)
    fit.errors = steps
    fit.errordef = errordef
    return fit


def problem_1():
    calls = Evaluations(120)

    def cost(x, y, z):
        return 0.5 * ((x + z - 2) / 0.3) ** 2 + 0.5 * ((y - 0.8 * x) / 0.4) ** 2

    def gradient(x, y, z):
        u = (x + z - 2) / 0.3**2
        v = (y - 0.8 * x) / 0.4**2
        return u - 0.8 * v, v, u

    fit = fit_setup(
        calls.track(cost),
        (1, 1, 0.25),
        (0.1, 0.1, 0.1),
        Minuit.LIKELIHOOD,
        gradient=calls.track(gradient, gradient=True),
    )
    fit.fixed["z"] = True
    fit.migrad().hesse()
    correlation = fit.covariance.correlation()["x", "y"]
    exact_correlation = 0.8 * 0.3 / sqrt((0.8 * 0.3) ** 2 + 0.4**2)
    assert fit.valid and fit.values["z"] == 0.25
    assert isclose(fit.values["x"], 1.75, abs_tol=1e-8)
    assert isclose(fit.errors["x"], 0.3, abs_tol=1e-8)
    assert isclose(correlation, exact_correlation, abs_tol=1e-8)
    print(
        f"1: x={fit.values['x']:.12g}, y={fit.values['y']:.12g}, "
        f"sigma_x={fit.errors['x']:.12g}, correlation={correlation:.12g}, "
        f"analytic correlation={exact_correlation:.12g}, cost at fit={fit.fval:.12g}"
    )
    calls.show()


def problem_2():
    calls = Evaluations(320)
    scale = 1.6

    def cost(x, y):
        return ((x / scale) ** 2 - 1) ** 2 + 0.12 * x + 1.5 * (y - 0.25 * x) ** 2

    def gradient(x, y):
        residual = y - 0.25 * x
        return 4 * x / scale**2 * (
            (x / scale) ** 2 - 1
        ) + 0.12 - 0.75 * residual, 3 * residual

    counted_cost = calls.track(cost)
    counted_gradient = calls.track(gradient, gradient=True)

    def run(start):
        fit = fit_setup(counted_cost, start, (0.1, 0.1), 1, gradient=counted_gradient)
        fit.limits = ((-2.4, 2.4), (-1, 1))
        fit.tol = 1e-6
        return fit.migrad()

    first = run((1.4, 0.3))
    second = run((-1.4, -0.3))

    # y=x/4 is feasible over the entire x interval and minimizes the y term.
    stationary = np.roots([1, 0, -(scale**2), 0.12 * scale**4 / 4])
    candidates = [-2.4, 2.4]
    candidates.extend(
        float(root.real)
        for root in stationary
        if np.isreal(root) and abs(root.real) <= 2.4
    )
    scored = [(x, counted_cost(x, x / 4)) for x in sorted(candidates)]
    best_x, best_cost = min(scored, key=lambda pair: pair[1])
    assert first.valid and second.valid and second.fval < first.fval
    assert isclose(second.values["x"], best_x, abs_tol=1e-5)
    assert isclose(second.fval, best_cost, abs_tol=1e-8)
    for label, fit in (("initial", first), ("restart", second)):
        print(
            f"2 {label}: x={fit.values['x']:.12g}, y={fit.values['y']:.12g}, "
            f"cost={fit.fval:.12g}, EDM={fit.fmin.edm:.6g}, valid={fit.valid}"
        )
    print(f"2 candidates (x, cost): {scored}")
    print(f"2 global: x={best_x:.12g}, y={best_x / 4:.12g}, cost={best_cost:.12g}")
    calls.show()


def problem_3():
    calls = Evaluations(150)

    def rounded(x):
        return float(np.float32(1e8 + ((x - 0.31) / 0.08) ** 2))

    def centered(x):
        return ((x - 0.31) / 0.08) ** 2

    def gradient(x):
        return (2 * (x - 0.31) / 0.08**2,)

    rounded_cost = calls.track(rounded)
    raw = fit_setup(rounded_cost, (0.38,), (0.02,), Minuit.LEAST_SQUARES)
    raw.migrad(ncall=60, iterate=1, use_simplex=False)
    raw.hesse(ncall=20)
    stable = fit_setup(
        calls.track(centered),
        (0.38,),
        (0.02,),
        Minuit.LEAST_SQUARES,
        gradient=calls.track(gradient, gradient=True),
    )
    stable.migrad().hesse()
    spacing = float(np.spacing(np.float32(1e8)))
    plateau = 0.08 * sqrt(spacing / 2)
    plateau_samples = [
        (x, rounded_cost(x)) for x in (0.14, 0.15, 0.31, 0.38, 0.47, 0.48)
    ]
    assert stable.valid
    assert isclose(stable.values["x"], 0.31, abs_tol=1e-9)
    assert isclose(stable.errors["x"], 0.08, abs_tol=1e-9)
    print(
        f"3 rounded: x={raw.values['x']:.12g}, error={raw.errors['x']:.12g}, "
        f"cost={raw.fval:.12g}, EDM={raw.fmin.edm:.6g}, valid={raw.valid}, "
        f"accurate covariance={raw.accurate}, HESSE failed={raw.fmin.hesse_failed}"
    )
    print(
        f"3 float32 spacing={spacing:g}, plateau half-width={plateau:g}, samples={plateau_samples}"
    )
    print(
        f"3 centered: x={stable.values['x']:.12g}, sigma_x={stable.errors['x']:.12g}, "
        f"cost={stable.fval:.12g}"
    )
    calls.show()


def problem_4():
    calls = Evaluations(320)

    def cost(a, k):
        return sum((a * exp(-k * t) + 1) ** 2 for t in range(5))

    def gradient(a, k):
        terms = [(t, exp(-k * t)) for t in range(5)]
        return (
            sum(2 * (a * b + 1) * b for t, b in terms),
            sum(-2 * (a * b + 1) * a * t * b for t, b in terms),
        )

    counted_cost = calls.track(cost)
    counted_gradient = calls.track(gradient, gradient=True)
    fit = fit_setup(
        counted_cost,
        (1, 0.7),
        (0.1, 0.2),
        Minuit.LEAST_SQUARES,
        gradient=counted_gradient,
    )
    fit.limits = ((0, None), (0, 2))
    fit.migrad(ncall=140, iterate=1, use_simplex=False).hesse(ncall=60)
    ridge = [(k, counted_cost(0, k), counted_gradient(0, k)) for k in (0, 0.7, 2)]
    assert all(value == 5 and da > 0 and dk == 0 for k, value, (da, dk) in ridge)
    print(
        f"4 fit diagnostic: a={fit.values['a']:.12g}, k={fit.values['k']:.12g}, "
        f"cost={fit.fval:.12g}, errors={tuple(fit.errors)}, valid={fit.valid}, "
        f"accurate covariance={fit.accurate}, forced positive-definite={fit.fmin.has_made_posdef_covar}"
    )
    print(f"4 ridge (k, cost, gradient): {ridge}")
    calls.show()


def problem_5():
    calls = Evaluations(500)

    def cost(x, y):
        s = 0.5 + y * (0.75 - 0.25 * y * y)
        return x * x + 0.5 * (y * y - 1) ** 2 + (0.1 - 0.8 * x * x) * s

    def gradient(x, y):
        s = 0.5 + y * (0.75 - 0.25 * y * y)
        return (
            2 * x * (1 - 0.8 * s),
            (y * y - 1) * (2 * y - 0.75 * (0.1 - 0.8 * x * x)),
        )

    counted_cost = calls.track(cost)
    fit = fit_setup(
        counted_cost,
        (0, -1),
        (0.13, 0.13),
        1,
        gradient=calls.track(gradient, gradient=True),
    )
    fit.limits["y"] = (-1.5, 1.5)
    fit.migrad().minos("x", ncall=150)
    minos = fit.merrors["x"]
    minos_endpoint = fit.values["x"] + minos.upper
    # The quartic penalty vanishes at both y=±1, where s attains 0 and 1.
    # Since s stays in [0,1], the better of these branches is globally optimal.
    endpoint = sqrt((1 - 0.1) / (1 - 0.8))
    branch_checks = [
        (x, counted_cost(x, -1), counted_cost(x, 1))
        for x in (0, sqrt(0.1 / 0.8), minos_endpoint, endpoint)
    ]
    assert fit.valid and minos.upper_valid
    assert isclose(minos_endpoint, 1, abs_tol=1e-4)
    assert isclose(min(branch_checks[-1][1:]) - fit.fval, 1, abs_tol=1e-12)
    print(
        f"5 fit: x={fit.values['x']:.12g}, y={fit.values['y']:.12g}, cost={fit.fval:.12g}, "
        f"MINOS upper endpoint={minos_endpoint:.12g}, upper valid={minos.upper_valid}"
    )
    print(f"5 analytic profiled upper endpoint={endpoint:.12g}")
    print(f"5 branch checks (x, cost at y=-1, cost at y=1): {branch_checks}")
    calls.show()


if __name__ == "__main__":
    for problem in (problem_1, problem_2, problem_3, problem_4, problem_5):
        problem()
