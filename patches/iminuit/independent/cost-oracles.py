"""Small analytical cross-checks for the cost branches."""

from decimal import Decimal, localcontext

import numpy as np
from iminuit import Minuit, cost


def check(label, actual, expected, **kwargs):
    try:
        np.testing.assert_allclose(actual, expected, **kwargs)
    except AssertionError:
        print(f"miss: {label}: {actual!r}, expected {expected!r}")
    else:
        print(f"pass: {label}")


def run(label, evaluate):
    try:
        evaluate()
    except Exception as err:
        detail = str(err).partition("\n")[0]
        print(f"error: {label}: {type(err).__name__}: {detail}")


def deviances():
    n = np.array([1e16, 1e16])
    mu = n + [2.0, -2.0]
    with localcontext() as ctx:
        ctx.prec = 70
        n0 = Decimal.from_float(n[0])
        m1, m2 = map(Decimal.from_float, mu)
        expected = float(2 * n0 * ((n0 / m1).ln() + (n0 / m2).ln()))
    for func in cost.poisson_chi2, cost.multinomial_chi2:
        check(func.__name__, func(n, mu), expected, atol=0)
        run(
            f"{func.__name__}, 2D NumPy route",
            lambda func=func: check(
                f"{func.__name__}, 2D NumPy route",
                func(n[None, :], mu[None, :]),
                expected,
                atol=0,
            ),
        )
        run(
            f"{func.__name__}, mixed float16/float64",
            lambda func=func: check(
                f"{func.__name__}, mixed float16/float64",
                func(np.array([1, 2], dtype=np.float16), [1.1, 1.9]),
                2 * (np.log(1 / 1.1) + 2 * np.log(2 / 1.9)),
            ),
        )


def binned():
    tail = 1e-180

    def cdf(x, a):
        return np.array([0.0, tail * a, tail * (a + 1), 1.0])

    def gradient(x, a):
        return np.array([[0.0, tail, tail, 0.0]])

    c = cost.BinnedNLL([2, 5, 9], np.arange(4), cdf, grad=gradient)
    c.mask = [True, True, False]
    a = 0.6
    expected_gradient = -2 * (2 / a - 7 / (a + 1))
    check("shape-only tiny selected probability, gradient", c.grad(a), [expected_gradient])
    c.mask = np.array([], dtype=int)
    check("empty index mask, value", c(a), 0.0)
    check("empty index mask, gradient", c.grad(a), [0.0])
    check("empty index mask, prediction", c.prediction((a,)), np.zeros(3))

    def fixed_cdf(x):
        return x[0] * x[1] / 6

    def fixed_gradient(x):
        return np.empty((0, x.shape[-1]))

    for cls in cost.BinnedNLL, cost.ExtendedBinnedNLL:

        def parameterless(cls=cls):
            obj = cls(
                np.arange(6).reshape(2, 3),
                (np.arange(3), np.arange(4)),
                fixed_cdf,
                grad=fixed_gradient,
            )
            obj.mask = np.array([1])
            check(f"{cls.__name__} 2D parameterless gradient", obj.grad(), np.empty(0))
        run(cls.__name__, parameterless)


def unbinned():
    tiny = np.finfo(float).tiny
    x = tiny * np.array([0.5, 2.0])
    a = 1.5
    score = (x / tiny) / (1 + a * (x / tiny))
    info = np.sum(score**2)

    def density(x, a):
        return x * a

    def gradient(x, a):
        return x[None, :]

    for cls in cost.UnbinnedNLL, cost.ExtendedUnbinnedNLL:
        if cls is cost.UnbinnedNLL:
            c = cls(x, density, grad=gradient)
            shift = 0.0
        else:
            c = cls(
                x,
                lambda x, a: (a, density(x, a)),
                grad=lambda x, a: (np.ones(1), gradient(x, a)),
            )
            shift = 2.0
        check(f"{cls.__name__} score at the PDF floor", c.grad(a), [shift - 2 * np.sum(score)])
        check(f"{cls.__name__} information at the PDF floor", c.fisher_information(a), [[info]])
        check(f"{cls.__name__} covariance at the PDF floor", c.covariance(a), [[1 / info]])


def constraint():
    scale = 4e-310
    covariance = np.array([[2.0, 0.25], [0.25, 1.0]])
    delta = np.array([0.5, -2.0])
    standardized = np.linalg.solve(covariance, delta)
    c = cost.NormalConstraint(("x", "y"), (0.0, 0.0), scale * covariance)
    units = np.sqrt(scale)
    check("dense constraint value", c(*(units * delta)), delta @ standardized)
    check("dense constraint scaled gradient", units * c.grad(*(units * delta)), 2 * standardized)


def other():
    run("empty CostSum", lambda: check("empty CostSum", cost.CostSum(0)(), 0.0))
    c = cost.BinnedNLL([2, 5, 9], np.arange(4), lambda x, a: x / (3 + a))
    selected = np.array([True, False, True])
    c.mask = selected
    expected = c(1)
    selected[1] = True
    check("input mask copied on assignment", c.mask, [True, False, True])
    run(
        "cost after caller updates input mask",
        lambda: check("cost after caller updates input mask", c(1), expected),
    )
    for method in ("asy", "da", "jsc"):
        obj = cost.Template([1, 2], [0, 1, 2], [[2, 3]], method=method)
        check(f"{method} impossible zero yield", obj(0), np.inf)
        m = Minuit(obj, 0).migrad().hesse()
        check(f"{method} fit starting at zero yield", m.valid and m.values[0] > 0, True)


if __name__ == "__main__":
    with np.errstate(all="ignore"):
        for probe in (deviances, binned, unbinned, constraint, other):
            run(probe.__name__, probe)
