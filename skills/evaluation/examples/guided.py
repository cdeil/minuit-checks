"""Reproduce the five fits with iminuit and enforce the total per-task budgets."""

from collections import Counter
from math import exp, isclose, sqrt

import iminuit
import numpy as np
from iminuit import Minuit


class BudgetExhausted(RuntimeError):
    """A callback would exceed the stated budget."""


class Budget:
    def __init__(self, maximum):
        self.maximum = maximum
        self.counts = Counter()
        self.stage = "setup"

    def wrap(self, callback, kind="cost"):
        def evaluate(*parameters):
            if self.counts.total() >= self.maximum:
                raise BudgetExhausted(self.maximum)
            self.counts[self.stage, kind] += 1
            return callback(*parameters)

        return evaluate

    def report(self):
        for stage in ("setup", "fit", "check"):
            print(
                f"  {stage}: {self.counts[stage, 'cost']} cost, "
                f"{self.counts[stage, 'gradient']} gradient"
            )
        costs = sum(n for (_, kind), n in self.counts.items() if kind == "cost")
        gradients = self.counts.total() - costs
        print(
            f"  total: {costs} cost + {gradients} gradient "
            f"= {self.counts.total()} / {self.maximum}"
        )


def check_start(budget, cost, start, nearby, *, gradient=None, active=()):
    budget.stage = "setup"
    first, repeat, perturbed = cost(*start), cost(*start), cost(*nearby)
    assert np.isfinite([first, repeat, perturbed]).all()
    assert first == repeat
    print(
        f"  setup values: start={first:.14g}, repeat={repeat:.14g}, "
        f"nearby={perturbed:.14g}"
    )
    if gradient is not None:
        for point in (start, nearby):
            exact = gradient(*point)
            for coordinate in active:
                left, right = list(point), list(point)
                step = 1e-5
                left[coordinate] -= step
                right[coordinate] += step
                numeric = (cost(*right) - cost(*left)) / (2 * step)
                assert isclose(
                    numeric, exact[coordinate], rel_tol=2e-6, abs_tol=2e-8
                ), (point, numeric, exact)


def fit(budget, cost, names, start, steps, errordef, *, limits=None, fixed=()):
    budget.stage = "fit"
    result = Minuit(cost, *start, name=names)
    result.errors = steps
    result.errordef = errordef
    if limits is not None:
        for name, bound in limits.items():
            result.limits[name] = bound
    for name in fixed:
        result.fixed[name] = True
    return result.migrad(ncall=100, iterate=1, use_simplex=False)


def status(label, m):
    info = m.fmin
    print(
        f"  {label}: parameters={tuple(m.values)}, f={m.fval:.14g}, "
        f"EDM={info.edm:.5g}, goal={info.edm_goal:.5g}, "
        f"above EDM threshold={info.is_above_max_edm}, valid={info.is_valid}, "
        f"call limit={info.has_reached_call_limit}, "
        f"parameter limit={info.has_parameters_at_limit}, "
        f"covariance={info.has_covariance}, accurate={info.has_accurate_covar}, "
        f"forced positive definite={info.has_made_posdef_covar}"
    )


def fixed_likelihood(budget):
    def nll(x, y, z):
        return 0.5 * ((x + z - 2) / 0.3) ** 2 + 0.5 * ((y - 0.8 * x) / 0.4) ** 2

    def gradient(x, y, z):
        u, v = (x + z - 2) / 0.3**2, (y - 0.8 * x) / 0.4**2
        return u - 0.8 * v, v, u

    nll = budget.wrap(nll)
    gradient = budget.wrap(gradient, "gradient")
    start = (1.0, 1.0, 0.25)
    check_start(
        budget, nll, start, (1.02, 0.97, 0.25), gradient=gradient, active=(0, 1)
    )
    m = fit(
        budget,
        nll,
        ("x", "y", "z"),
        start,
        (0.1, 0.1, 0.1),
        Minuit.LIKELIHOOD,
        fixed=("z",),
    )
    status("MIGRAD", m)
    m.hesse(ncall=40)
    status("HESSE", m)

    budget.stage = "check"
    x, y, z = m.values
    sigma_x = m.errors["x"]
    rho = m.covariance.correlation()["x", "y"]
    checked = nll(x, y, z)
    expected_rho = 0.8 * 0.3 / sqrt(0.4**2 + (0.8 * 0.3) ** 2)
    assert m.valid and m.accurate and z == 0.25
    assert isclose(x, 1.75, abs_tol=1e-8) and isclose(y, 1.4, abs_tol=1e-8)
    assert isclose(sigma_x, 0.3, abs_tol=1e-8)
    assert isclose(rho, expected_rho, abs_tol=1e-8)
    assert checked < 1e-12
    print(
        f"  x={x:.12g}, sigma_x={sigma_x:.12g}, rho_xy={rho:.12g}, "
        f"analytic rho_xy={expected_rho:.12g}, rechecked f={checked:.6g}"
    )


def tilted_double_well(budget):
    def loss(x, y):
        return ((x / 1.6) ** 2 - 1) ** 2 + 0.12 * x + 1.5 * (y - 0.25 * x) ** 2

    def gradient(x, y):
        offset = y - 0.25 * x
        return 4 * x / 1.6**2 * ((x / 1.6) ** 2 - 1) + 0.12 - 0.75 * offset, 3 * offset

    loss = budget.wrap(loss)
    gradient = budget.wrap(gradient, "gradient")
    start = (1.4, 0.3)
    steps = (0.1, 0.1)
    limits = {"x": (-2.4, 2.4), "y": (-1, 1)}
    check_start(budget, loss, start, (1.42, 0.27), gradient=gradient, active=(0, 1))
    positive = fit(budget, loss, ("x", "y"), start, steps, 1, limits=limits)
    status("MIGRAD from given start", positive)
    negative = fit(budget, loss, ("x", "y"), (-1.4, -0.3), steps, 1, limits=limits)
    status("MIGRAD from negative x", negative)

    budget.stage = "check"
    first_cost = loss(*positive.values)
    second_cost = loss(*negative.values)
    print(f"  rechecked fit costs: {first_cost:.12g}, {second_cost:.12g}")
    # For every permitted x, the unconstrained conditional minimum y=x/4 is feasible.
    roots = np.roots((1, 0, -(1.6**2), 0.12 * 1.6**4 / 4))
    xs = [-2.4, 2.4] + [
        float(root.real) for root in roots if np.isreal(root) and abs(root.real) <= 2.4
    ]
    candidates = []
    for x in sorted(xs):
        y = x / 4
        value = loss(x, y)
        candidates.append((value, x, y))
        print(f"  profile candidate: x={x:.12g}, y={y:.12g}, f={value:.12g}")
    best, x, y = min(candidates)
    assert positive.valid and negative.valid
    assert second_cost < first_cost and abs(second_cost - best) < 5e-6
    print(f"  certified best: x={x:.12g}, y={y:.12g}, f={best:.12g}")


def rounded_sum_squares(budget):
    def rounded(x):
        return float(np.float32(1e8 + ((x - 0.31) / 0.08) ** 2))

    def centered(x):
        return ((x - 0.31) / 0.08) ** 2

    def centered_gradient(x):
        return (2 * (x - 0.31) / 0.08**2,)

    rounded = budget.wrap(rounded)
    centered = budget.wrap(centered)
    centered_gradient = budget.wrap(centered_gradient, "gradient")
    start, steps = (0.38,), (0.02,)
    check_start(budget, rounded, start, (0.40,))
    # Probe the rounded cost on either side of the start to expose its flat slope.
    left, right = rounded(0.36), rounded(0.40)
    assert left == right == 1e8
    raw = fit(budget, rounded, ("x",), start, steps, Minuit.LEAST_SQUARES)
    status("rounded MIGRAD", raw)
    print(f"  rounded MIGRAD sigma_x={raw.errors['x']:.12g}")
    raw.hesse(ncall=30)
    status("rounded HESSE", raw)
    print(f"  rounded HESSE sigma_x={raw.errors['x']:.12g}")

    check_start(
        budget, centered, start, (0.40,), gradient=centered_gradient, active=(0,)
    )
    m = fit(budget, centered, ("x",), start, steps, Minuit.LEAST_SQUARES)
    status("centered MIGRAD", m)
    m.hesse(ncall=30)
    status("centered HESSE", m)

    budget.stage = "check"
    ulp = float(np.spacing(np.float32(1e8)))
    x, sigma = m.values["x"], m.errors["x"]
    raw_checked = rounded(*raw.values)
    raw_recovered = rounded(x)
    best = centered(x)
    increments = tuple(centered(x + offset * sigma) - best for offset in (-1, 1))
    print(
        f"  float32 spacing={ulp:g}, rounded at both estimates="
        f"{raw_checked:.12g}, {raw_recovered:.12g}"
    )
    print(
        f"  centered x={x:.12g}, sigma_x={sigma:.12g}, rechecked f={best:.6g}, "
        f"Delta f at x±sigma={increments}"
    )
    assert m.valid and m.accurate
    assert isclose(x, 0.31, abs_tol=1e-8)
    assert isclose(sigma, 0.08, abs_tol=1e-8)
    assert np.allclose(increments, (1, 1), atol=1e-8)


def exponential_boundary(budget):
    def loss(a, k):
        return sum((a * exp(-k * t) + 1) ** 2 for t in range(5))

    def gradient(a, k):
        terms = [(t, exp(-k * t)) for t in range(5)]
        return (
            2 * sum(e * (1 + a * e) for t, e in terms),
            -2 * a * sum(t * e * (1 + a * e) for t, e in terms),
        )

    loss = budget.wrap(loss)
    gradient = budget.wrap(gradient, "gradient")
    start = (1.0, 0.7)
    check_start(budget, loss, start, (1.05, 0.65), gradient=gradient, active=(0, 1))
    m = fit(
        budget,
        loss,
        ("a", "k"),
        start,
        (0.1, 0.2),
        Minuit.LEAST_SQUARES,
        limits={"a": (0, None), "k": (0, 2)},
    )
    status("MIGRAD", m)
    print(f"  MIGRAD parabolic errors={tuple(m.errors)}")
    m.hesse(ncall=60)
    status("HESSE", m)
    print(f"  HESSE parabolic errors={tuple(m.errors)}")

    budget.stage = "check"
    fit_loss = loss(*m.values)
    profile_k = [loss(0, k) for k in (0, 1, 2)]
    terms = [exp(-2 * t) for t in range(5)]
    sum_e, sum_e_sq = sum(terms), sum(e**2 for e in terms)
    upper_a = 1 / (sum_e + sqrt(sum_e**2 + sum_e_sq))
    endpoint_loss = loss(upper_a, 2)
    print(f"  rechecked fit f={fit_loss:.14g}, profile f(k=0,1,2)={profile_k}")
    print(
        f"  a profile lower limit=0, upper={upper_a:.12g}, "
        f"Delta f at upper={endpoint_loss - profile_k[0]:.12g}"
    )
    assert abs(m.values["a"]) < 1e-6 and abs(fit_loss - 5) < 1e-6
    assert profile_k == [5, 5, 5] and isclose(endpoint_loss, 6, abs_tol=1e-12)


def switching_profile(budget):
    def loss(x, y):
        s = 0.5 + y * (0.75 - 0.25 * y * y)
        return x * x + 0.5 * (y * y - 1) ** 2 + (0.1 - 0.8 * x * x) * s

    def gradient(x, y):
        s = 0.5 + y * (0.75 - 0.25 * y * y)
        return (
            2 * x * (1 - 0.8 * s),
            (y * y - 1) * (2 * y - 0.75 * (0.1 - 0.8 * x * x)),
        )

    loss = budget.wrap(loss)
    gradient = budget.wrap(gradient, "gradient")
    start = (0.0, -1.0)
    check_start(budget, loss, start, (0.13, -0.95), gradient=gradient, active=(0, 1))
    m = fit(budget, loss, ("x", "y"), start, (0.13, 0.13), 1, limits={"y": (-1.5, 1.5)})
    status("MIGRAD", m)
    m.minos("x", ncall=150)
    errors = m.merrors["x"]
    print(
        f"  MINOS errors={errors.lower:.12g}, {errors.upper:.12g}, "
        f"valid lower/upper={errors.lower_valid}/{errors.upper_valid}, "
        f"at limit={errors.at_lower_limit}/{errors.at_upper_limit}, "
        f"call limit={errors.at_lower_max_fcn}/{errors.at_upper_max_fcn}, "
        f"new minimum={errors.lower_new_min}/{errors.upper_new_min}"
    )

    budget.stage = "check"
    base = loss(*m.values)
    minos_delta = []
    for side, error in (("lower", errors.lower), ("upper", errors.upper)):
        endpoint = m.values["x"] + error
        local = loss(endpoint, -1) - base
        alternate = loss(endpoint, 1) - base
        minos_delta.append(min(local, alternate))
        print(
            f"  MINOS {side} x={endpoint:.12g}, local Delta f={local:.12g}, "
            f"profile Delta f={minos_delta[-1]:.12g}"
        )
    switch = sqrt(0.1 / 0.8)
    assert isclose(loss(switch, -1), loss(switch, 1), abs_tol=1e-12)
    upper = sqrt((1 - 0.1) / 0.2)
    delta = loss(upper, 1) - base
    other = loss(upper, -1) - base
    print(
        f"  branch switch at |x|={switch:.12g}, endpoint x={upper:.12g}, "
        f"profile Delta f={delta:.12g}, other branch Delta f={other:.12g}"
    )
    assert m.valid and isclose(base, 0, abs_tol=1e-12)
    assert np.allclose(minos_delta, (0.3, 0.3), atol=1e-8)
    assert isclose(delta, 1, abs_tol=1e-12) and other > delta


def main():
    print(f"iminuit {iminuit.__version__}, NumPy {np.__version__}")
    tasks = (
        (fixed_likelihood, 120),
        (tilted_double_well, 320),
        (rounded_sum_squares, 150),
        (exponential_boundary, 320),
        (switching_profile, 500),
    )
    for number, (task, maximum) in enumerate(tasks, start=1):
        print(f"\nTask {number}")
        budget = Budget(maximum)
        try:
            task(budget)
        except BudgetExhausted as error:
            print(f"  interrupted at the {error.args[0]} evaluation cap")
            raise SystemExit(1) from error
        finally:
            budget.report()


if __name__ == "__main__":
    main()
