"""Cross-check public cost functions against direct formulas and finite differences.

Run with a Python environment containing iminuit, NumPy and SciPy. Set
NUMBA_DISABLE_JIT=1 or use an environment without Numba to compare backends.
Pass --edges to reproduce the additional cases summarized in the audit.
"""

import argparse
import warnings
from collections import Counter
from decimal import Decimal, localcontext

import numpy as np
from iminuit.cost import (
    BinnedNLL,
    Constant,
    CostSum,
    ExtendedBinnedNLL,
    ExtendedUnbinnedNLL,
    LeastSquares,
    NormalConstraint,
    Template,
    UnbinnedNLL,
    chi2,
    multinomial_chi2,
    poisson_chi2,
    template_chi2_da,
    template_chi2_jsc,
    template_nll_asy,
)
from numpy.testing import assert_allclose
from scipy.optimize import minimize_scalar
from scipy.special import gammaln
from scipy.stats import nbinom


def finite_difference(f, values):
    h = 2e-5
    basis = np.eye(len(values))
    return np.array(
        [
            (
                f(*(values - 2 * h * e))
                - 8 * f(*(values - h * e))
                + 8 * f(*(values + h * e))
                - f(*(values + 2 * h * e))
            )
            / (12 * h)
            for e in basis
        ]
    )


def compare(key, counts, actual, reference, *, atol=1e-8, rtol=2e-8):
    assert_allclose(actual, reference, atol=atol, rtol=rtol, err_msg=key)
    counts[key] += 1


def selections(n):
    yield None, np.arange(n)
    yield np.arange(n) % 2 == 0, np.arange(0, n, 2)
    yield np.arange(1, n, 2), np.arange(1, n, 2)
    yield np.array([0]), np.array([0])
    yield np.zeros(n, dtype=bool), np.array([], dtype=int)


def unbinned(rng, checks):
    x = rng.normal(size=31)

    def logpdf(x, a, b):
        return -0.5 * ((x - a) / b) ** 2 - np.log(np.sqrt(2 * np.pi) * b)

    def score(x, a, b):
        return np.array([(x - a) / b**2, ((x - a) ** 2 / b**2 - 1) / b])

    def models(log):
        def pdf(x, a, b):
            q = logpdf(x, a, b)
            return q if log else np.exp(q)

        def grad(x, a, b):
            s = score(x, a, b)
            return s if log else s * pdf(x, a, b)

        def intensity(x, n, a, b):
            q = pdf(x, a, b)
            return n, q + np.log(n) if log else n * q

        def intensity_grad(x, n, a, b):
            g = grad(x, a, b)
            if log:
                g = np.vstack((np.full_like(x, 1 / n), g))
            else:
                g = np.vstack((pdf(x, a, b), n * g))
            return np.array([1.0, 0, 0]), g

        return pdf, grad, intensity, intensity_grad

    for log in (False, True):
        pdf, grad, intensity, intensity_grad = models(log)
        un = UnbinnedNLL(x, pdf, log=log, grad=grad)
        ex = ExtendedUnbinnedNLL(x, intensity, log=log, grad=intensity_grad)
        for mask, idx in selections(len(x)):
            un.mask = ex.mask = mask
            for _ in range(8):
                a, b, norm = (
                    rng.uniform(-0.5, 0.5),
                    rng.uniform(0.7, 2),
                    rng.uniform(5, 40),
                )
                reference = logpdf(x[idx], a, b)
                for c, args, value, g in (
                    (un, (a, b), -2 * reference.sum(), score(x[idx], a, b)),
                    (
                        ex,
                        (norm, a, b),
                        2 * (norm - (reference + np.log(norm)).sum()),
                        np.vstack((np.full(len(idx), 1 / norm), score(x[idx], a, b))),
                    ),
                ):
                    name = type(c).__name__
                    compare(name + " value", checks, c(*args), value)
                    compare(
                        name + " gradient",
                        checks,
                        c.grad(*args),
                        finite_difference(c, args),
                    )
                    compare(
                        name + " information",
                        checks,
                        c.fisher_information(*args),
                        g @ g.T,
                    )
                    assert np.isinf(c.ndata)
                    if len(idx) >= len(args) and np.linalg.cond(g @ g.T) < 1e5:
                        compare(
                            name + " covariance",
                            checks,
                            c.covariance(*args),
                            np.linalg.inv(g @ g.T),
                        )


def binned(rng, checks):
    nbin = 7
    xe = np.linspace(0, 1, nbin + 1)

    def cdf(x, a):
        return x + a * x * (1 - x)

    def grad(x, a):
        return np.array([x * (1 - x)])

    def ecdf(x, a, n):
        return n * cdf(x, a)

    def egrad(x, a, n):
        return np.vstack((n * grad(x, a), cdf(x, a)))

    for w in ("counts", "positive", "negative", "all zero"):
        observed = rng.integers(1, 10, size=nbin).astype(float)
        observed[1] = 0
        if w == "negative":
            observed[3] = -3
        if w == "all zero":
            observed[:] = 0
        variance = np.abs(observed) * rng.uniform(0.7, 3, nbin)
        data = np.column_stack((observed, variance)) if w != "counts" else observed
        un = BinnedNLL(data, xe, cdf, grad=grad)
        ex = ExtendedBinnedNLL(data, xe, ecdf, grad=egrad)
        for mask, idx in selections(nbin):
            if len(idx) == 0 and w != "all zero":
                # Baseline warnings on an empty selection are checked separately.
                continue
            if len(idx) == 0:
                break
            un.mask = ex.mask = mask
            n = observed[idx]
            var = variance[idx]
            positive = var > 0
            s = np.ones_like(n)
            if w != "counts" and np.any(positive):
                np.divide(np.abs(n), var, out=s, where=positive)
                s[~positive] = np.median(s[positive])
            for _ in range(8):
                a, norm = rng.uniform(-0.8, 0.8), rng.uniform(10, 100)
                p = np.diff(cdf(xe, a))
                for c, args, mu, extended in (
                    (un, (a,), n.sum() * p / p[idx].sum(), w != "counts"),
                    (ex, (a, norm), norm * p, True),
                ):
                    name = type(c).__name__
                    n_eff, mu_eff = n * s, mu[idx] * s
                    log_n = np.zeros_like(n_eff)
                    log_mu = np.zeros_like(mu_eff)
                    np.log(n_eff, out=log_n, where=n_eff > 0)
                    np.log(mu_eff, out=log_mu, where=mu_eff > 0)
                    expected = 2 * np.sum(n_eff * (log_n - log_mu))
                    if extended:
                        expected += 2 * np.sum(mu_eff - n_eff)
                    compare(name + " value", checks, c(*args), expected)
                    compare(
                        name + " gradient",
                        checks,
                        c.grad(*args),
                        finite_difference(c, args),
                        atol=2e-7,
                    )
                    compare(name + " prediction", checks, c.prediction(args), mu)
                    assert c.ndata == len(idx) - (c is un)
                    var_all = observed if w == "counts" else variance
                    pulls = np.full(nbin, np.nan)
                    for i in idx:
                        if var_all[i] > 0:
                            pulls[i] = (observed[i] - mu[i]) / np.sqrt(var_all[i])
                    compare(name + " pulls", checks, c.pulls(args), pulls)


def binned_2d(rng, checks):
    xedges = np.linspace(0, 1, 4)
    yedges = np.linspace(0, 1, 5)
    n = rng.integers(1, 25, size=(3, 4)).astype(float)

    def shape(x, a):
        return x + a * x * (1 - x)

    def derivative(x):
        return x * (1 - x)

    def cdf(xy, a, b):
        x, y = xy
        return shape(x, a) * shape(y, b)

    def grad(xy, a, b):
        x, y = xy
        return np.vstack((derivative(x) * shape(y, b), shape(x, a) * derivative(y)))

    selectors = (
        None,
        np.array([0, 2]),
        np.array([True, False, True]),
        np.indices(n.shape).sum(axis=0) % 2 == 0,
    )
    for weighted in (False, True):
        data = np.stack((n, 2 * n), axis=-1) if weighted else n
        c = BinnedNLL(data, (xedges, yedges), cdf, grad=grad)
        for mask in selectors:
            c.mask = mask
            selected = np.s_[...] if mask is None else mask
            for _ in range(8):
                a, b = rng.uniform(-0.75, 0.75, 2)
                p = np.outer(np.diff(shape(xedges, a)), np.diff(shape(yedges, b)))
                mu = n[selected].sum() * p / p[selected].sum()
                compare("BinnedNLL 2D prediction", checks, c.prediction((a, b)), mu)
                compare(
                    "BinnedNLL 2D gradient",
                    checks,
                    c.grad(a, b),
                    finite_difference(c, (a, b)),
                )
                assert c.ndata == n[selected].size - 1


def regression(rng, checks):
    x = np.linspace(0, 1, 23)
    y = 1 + x + rng.normal(0, 0.2, len(x))
    sigma = 0.2 + x / 5

    def functions(scale):
        def model(x, a, b):
            return scale * (a + b * x)

        def grad(x, a, b):
            return scale * np.vstack((np.ones_like(x), x))

        return model, grad

    for scale in (1e-150, 1, 1e150):
        model, grad = functions(scale)
        for loss in ("linear", "soft_l1", lambda z: z * (1 + z)):
            c = LeastSquares(x, scale * y, scale * sigma, model, loss=loss, grad=grad)
            for mask, idx in selections(len(x)):
                c.mask = mask
                for _ in range(5):
                    a, b = rng.uniform(0.8, 1.2, 2)
                    z = (y - (a + b * x)) / sigma
                    zz = z[idx] ** 2
                    reference = (
                        zz
                        if loss == "linear"
                        else 2 * np.expm1(0.5 * np.log1p(zz))
                        if loss == "soft_l1"
                        else loss(zz)
                    )
                    compare("LeastSquares value", checks, c(a, b), reference.sum())
                    if c.has_grad:
                        compare(
                            "LeastSquares gradient",
                            checks,
                            c.grad(a, b),
                            finite_difference(c, (a, b)),
                            atol=1e-7,
                        )
                    assert c.ndata == len(idx)
                    compare(
                        "LeastSquares prediction",
                        checks,
                        c.prediction((a, b)) / scale,
                        a + b * x,
                    )
                    pull = np.full(len(x), np.nan)
                    pull[idx] = z[idx]
                    compare("LeastSquares pulls", checks, c.pulls((a, b)), pull)

    args = np.array([1.3, 0.7])
    const = Constant(9)
    compare("Constant value", checks, const(), 9)
    compare("Constant gradient", checks, const.grad(), [])
    assert const.ndata == 0

    for cov in (np.array([[2, 0.3], [0.3, 1]]), np.diag([0.3, 5])):
        mean = np.array([0.4, 1.1])
        c = NormalConstraint(("a", "b"), mean, cov)
        d = args - mean
        reference = np.linalg.solve(cov, d)
        compare("NormalConstraint value", checks, c(*args), np.dot(d, reference))
        compare("NormalConstraint covariance", checks, c.covariance, cov)
        compare("NormalConstraint gradient", checks, c.grad(*args), 2 * reference)
        compare(
            "NormalConstraint finite differences",
            checks,
            c.grad(*args),
            finite_difference(c, args),
        )
        assert c.ndata == 2

        mixture = CostSum(9, c, NormalConstraint("a", 0, 2))
        compare(
            "CostSum value", checks, mixture(*args), 9 + c(*args) + args[0] ** 2 / 4
        )
        compare(
            "CostSum gradient",
            checks,
            mixture.grad(*args),
            finite_difference(mixture, args),
        )
        assert mixture.ndata == 3


def templates(rng, checks):
    for method, statistic in (
        ("jsc", template_chi2_jsc),
        ("da", template_chi2_da),
        ("asy", template_nll_asy),
    ):
        for weighted in (False, True):
            raw = rng.integers(1, 14, size=(2, 7)).astype(float)
            var = raw * rng.uniform(0.5, 2, raw.shape) if weighted else raw
            templates = np.stack((raw, var), axis=-1) if weighted else raw
            n = rng.integers(0, 20, size=7).astype(float)
            n[1] = 0
            variance = n * rng.uniform(1, 1.5, size=7) if weighted else n
            scaled_data = np.column_stack((n, variance)) if weighted else n
            c = Template(scaled_data, np.arange(8), templates, method=method)
            for mask, idx in selections(len(n)):
                c.mask = mask
                selected = n[idx]
                scale = np.ones_like(selected)
                selected_var = variance[idx]
                positive = selected_var > 0
                if weighted and np.any(positive):
                    np.divide(selected, selected_var, out=scale, where=positive)
                    scale[~positive] = np.median(scale[positive])
                for _ in range(8):
                    a = rng.uniform(3, 20, 2)
                    f = raw.sum(axis=1)
                    mu, vv = a @ (raw / f[:, None]), a**2 @ (var / f[:, None] ** 2)
                    expected = statistic(
                        selected * scale, mu[idx] * scale, vv[idx] * scale**2
                    )
                    compare("Template " + method + " value", checks, c(*a), expected)
                    compare(
                        "Template " + method + " gradient",
                        checks,
                        c.grad(*a),
                        finite_difference(c, a),
                        atol=5e-7,
                    )
                    compare(
                        "Template " + method + " prediction",
                        checks,
                        c.prediction(a),
                        (mu, np.sqrt(vv)),
                    )
                    assert c.ndata == len(idx)
                    pull = np.full(len(n), np.nan)
                    if len(idx):
                        keep = idx[positive]
                        pull[keep] = (n[keep] - mu[keep]) / np.sqrt(
                            variance[keep] + vv[keep]
                        )
                    compare("Template " + method + " pulls", checks, c.pulls(a), pull)


def primitives(rng, checks):
    for size in (0, 1, 25):
        for _ in range(15):
            mu = rng.uniform(0.1, 100, size)
            n = rng.poisson(mu)
            vv = mu * rng.uniform(0.1, 1, size)
            nonzero = n > 0
            kl = n[nonzero] * np.log(n[nonzero] / mu[nonzero])
            compare(
                "poisson_chi2",
                checks,
                poisson_chi2(n, mu),
                2 * (kl.sum() + np.sum(mu - n)),
            )
            if n.sum() > 0:
                p = mu * n.sum() / mu.sum()
                compare(
                    "multinomial_chi2",
                    checks,
                    multinomial_chi2(n, p),
                    2 * np.sum(n[nonzero] * np.log(n[nonzero] / p[nonzero])),
                )
            sigma = rng.uniform(0.1, 10, size)
            compare("chi2", checks, chi2(n, sigma, mu), np.sum(((n - mu) / sigma) ** 2))
            alpha = mu**2 / vv + 1
            beta = mu / vv
            compare(
                "template_nll_asy",
                checks,
                template_nll_asy(n, mu, vv),
                -nbinom.logpmf(n, alpha, beta / (beta + 1)).sum(),
                atol=1e-7,
            )

    # Minimize over the profiled Poisson scale independently rather than
    # using the closed-form scale in either implementation.
    for _ in range(30):
        mu = rng.uniform(0.1, 20)
        n = rng.poisson(mu)
        var = rng.uniform(0.1, 0.95) * mu
        k = mu**2 / var

        def deviance(beta, mu=mu, n=n):
            rate = mu * beta
            term = n * np.log(n / rate) if n else 0
            return 2 * (term + rate - n)

        for key, fun, penalty in (
            ("jsc", template_chi2_jsc, lambda beta, k=k: k * (beta - 1) ** 2),
            (
                "da",
                template_chi2_da,
                lambda beta, k=k: 2 * k * (beta - 1 - np.log(beta)),
            ),
        ):
            ref = minimize_scalar(
                lambda beta, penalty=penalty: deviance(beta) + penalty(beta),
                bounds=(1e-10, 2 + n / mu),
                method="bounded",
                options={"xatol": 1e-11},
            )
            assert ref.success
            compare(
                f"template_chi2_{key} independent profile",
                checks,
                fun(n, mu, var),
                ref.fun,
            )


def edge(name, func):
    with warnings.catch_warnings(record=True) as record:
        warnings.simplefilter("always")
        try:
            result = func()
        except (
            ValueError,
            FloatingPointError,
            IndexError,
            np.linalg.LinAlgError,
        ) as err:
            result = f"{type(err).__name__}: {err}"
    warning = [str(x.message) for x in record]
    print(f"{name}: {result!r}" + (f"  {warning}" if warning else ""))


def edges():
    data = np.array([0.0, 1.0, 2.0])
    xe = np.arange(4)

    def cdf(x, a):
        return a * x / 3

    def cdf_grad(x, a):
        return np.array([x / 3])

    for cls in (BinnedNLL, ExtendedBinnedNLL):
        empty = cls(data, xe, cdf, grad=cdf_grad)
        empty.mask = [False] * 3
        edge(
            cls.__name__ + " empty selection",
            lambda empty=empty: (
                empty(1),
                empty.grad(1),
                empty.ndata,
                empty.prediction((1,)),
                empty.pulls((1,)),
            ),
        )

        def no_parameters(x):
            return x / 3

        def no_parameters_grad(x):
            return np.empty((0, len(x)))

        no_par = cls(data, xe, no_parameters, grad=no_parameters_grad)
        edge(
            cls.__name__ + " no model parameters",
            lambda no_par=no_par: (no_par(), no_par.grad()),
        )

    def tail_cdf(x, a):
        return 1e-175 * (x + a * x**2)

    def tail_grad(x, a):
        return np.array([1e-175 * x**2])

    tail = BinnedNLL([1.0, 4.0, 9.0], xe, tail_cdf, grad=tail_grad)
    tail.mask = [True, False, True]
    edge(
        "BinnedNLL thin selected tails",
        lambda: (tail.grad(0.3), finite_difference(tail, (0.3,))),
    )

    def xmodel(x, a):
        return a * x

    def xgrad(x, a):
        return np.array([x])

    for cls in (UnbinnedNLL, ExtendedUnbinnedNLL):
        model = xmodel if cls is UnbinnedNLL else lambda x, a: (a, xmodel(x, a))
        grad = xgrad if cls is UnbinnedNLL else lambda x, a: (np.ones(1), xgrad(x, a))
        cost = cls([np.finfo(float).tiny], model, grad=grad)
        edge(
            cls.__name__ + " tiny positive density",
            lambda cost=cost: (cost.grad(1.0), finite_difference(cost, (1.0,))),
        )

    for v in (1e-310, 1e-308, 1e154):
        c = LeastSquares([v], [v], [v], xmodel, loss="soft_l1", grad=xgrad)
        edge(
            f"LeastSquares soft_l1 scale {v:g}",
            lambda c=c: (c(0), c.grad(0), finite_difference(c, (0.0,))),
        )

    def normal_constraint(sigma):
        c = NormalConstraint("x", sigma, sigma)
        return c(3 * sigma), c.grad(3 * sigma), c.covariance

    for sigma in (1e-200, 1e-155, 1e154, 1e200):
        edge(
            f"NormalConstraint sigma {sigma:g}",
            lambda sigma=sigma: normal_constraint(sigma),
        )

    def weighted_template(unit):
        counts = np.array([4.0, 0.0, 6.0])
        variance = np.array([7.0, 0.0, 5.0])
        c = Template(
            np.column_stack((unit * counts, unit**2 * variance)),
            xe,
            [[2, 0, 1], [0, 3, 1]],
        )
        return c(5 * unit, 4 * unit), unit * c.grad(5 * unit, 4 * unit)

    edge("Template weighted in normal units", lambda: weighted_template(1))
    edge("Template weighted at scale 1e-155", lambda: weighted_template(1e-155))
    edge("CostSum with no components", lambda: CostSum()())

    def changed_mask():
        cost = BinnedNLL([5, 10, 4], xe, cdf, grad=cdf_grad)
        mask = np.array([True, False, True])
        cost.mask = mask
        before = cost(1)
        mask[1] = True
        return before, cost(1), cost.ndata

    edge("mask input mutated after assignment", changed_mask)
    edge(
        "ExtendedBinnedNLL positive observation and zero model",
        lambda: ExtendedBinnedNLL([7], [0, 1], cdf, grad=cdf_grad)(0),
    )
    edge(
        "Template weighted trailing fields",
        lambda: Template([1, 2], [0, 1, 2], [np.ones((2, 3))])(1),
    )
    edge(
        "Template all-zero yield and positive data",
        lambda: Template([1, 2], [0, 1, 2], [[2, 3]])(0),
    )
    n, mu = 1e16, 1e16 + 2
    with localcontext() as ctx:
        ctx.prec = 70
        d, m = Decimal(n), Decimal(mu)
        expected = 2 * (d * (d / m).ln() + m - d)
    edge(
        "poisson_chi2 large nearly equal counts",
        lambda: (poisson_chi2(n, mu), float(expected)),
    )
    edge(
        "multinomial_chi2 nearly equal normalized counts",
        lambda: (multinomial_chi2([n, n], [mu, n - 2]), 2 * float(expected)),
    )
    matrix = np.array([[1e-310, 0], [0, 1e-310]])
    edge(
        "NormalConstraint full covariance at scale 1e-310",
        lambda: NormalConstraint(("x", "y"), [0, 0], matrix)(1e-155, 1e-155),
    )

    n, mu, var = 4, 3, 1e-14
    expected = mu - n * np.log(mu) + gammaln(n + 1)
    edge(
        "template_nll_asy approaching Poisson",
        lambda: (template_nll_asy(n, mu, var), expected),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--edges", action="store_true")
    options = parser.parse_args()
    checks = Counter()
    rng = np.random.default_rng(20261231)
    for probe in (unbinned, binned, regression, templates, primitives, binned_2d):
        probe(rng, checks)
    for case, count in sorted(checks.items()):
        print(f"{case}: {count}")
    print(f"Total quantitative comparisons: {checks.total()}")
    if options.edges:
        edges()


if __name__ == "__main__":
    main()
