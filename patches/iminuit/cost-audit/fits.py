"""Replay likelihood and regression fits and compare the results from two builds."""

import json
import sys
import warnings

import numpy as np
from iminuit import Minuit
from iminuit.cost import (
    BinnedNLL,
    ExtendedBinnedNLL,
    ExtendedUnbinnedNLL,
    LeastSquares,
    NormalConstraint,
    Template,
    UnbinnedNLL,
)


def binned(rng, index):
    edges = np.linspace(0, 1, 16)

    def cdf(x, a):
        return x + a * x * (1 - x)

    def grad(x, a):
        return np.array([x * (1 - x)])

    a = rng.uniform(-0.75, 0.75)
    d = rng.poisson(rng.integers(250, 1500) * np.diff(cdf(edges, a)))
    if index % 3:
        if index % 3 == 2:
            d[index % len(d)] = -2
        d = np.column_stack((d, np.maximum(1, np.abs(d)) * rng.uniform(0.7, 2, len(d))))

    if index % 2:
        c = ExtendedBinnedNLL(
            d,
            edges,
            lambda x, a, n: n * cdf(x, a),
            grad=lambda x, a, n: np.vstack((n * grad(x, a), cdf(x, a))),
        )
        m = Minuit(c, a=0, n=np.abs(d.sum()) / 2)
        m.limits["n"] = (1, None)
    else:
        c = BinnedNLL(d, edges, cdf, grad=grad)
        m = Minuit(c, a=0)
    if index % 5 == 0:
        c.mask = np.arange(len(d)) % 3 != 0
    m.limits["a"] = (-0.99, 0.99)
    return m


def regression(rng, index):
    x = np.linspace(0, 1, 40)
    offset, slope = rng.uniform(-2, 2, 2)
    err = 0.1 + 0.3 * x
    y = offset + slope * x + err * rng.normal(size=len(x))
    units = (1e-150, 1, 1e150)[index % 3]
    c = LeastSquares(
        x,
        y * units,
        err * units,
        lambda x, a, b: units * (a + b * x),
        grad=lambda x, a, b: units * np.vstack((np.ones_like(x), x)),
        loss="soft_l1",
    )
    if index % 5 == 0:
        c.mask = np.arange(len(x)) % 3 != 0
    return Minuit(c + NormalConstraint(("a", "b"), [0, 0], [1, 3]), a=0, b=0)


def unbinned(rng, index):
    mu = rng.normal()
    sigma = rng.uniform(0.5, 2)
    x = rng.normal(mu, sigma, size=rng.integers(30, 200))
    log = index % 2 == 0

    def model(x, mu, sigma):
        z = (x - mu) / sigma
        v = -0.5 * z**2 - np.log(np.sqrt(2 * np.pi) * sigma)
        return v if log else np.exp(v)

    def grad(x, mu, sigma):
        z = (x - mu) / sigma
        v = np.vstack((z / sigma, (z**2 - 1) / sigma))
        return v if log else v * model(x, mu, sigma)

    if index % 3:
        c = UnbinnedNLL(x, model, grad=grad, log=log)
        m = Minuit(c, mu=0, sigma=1)
    else:

        def ext(x, n, mu, sigma):
            result = model(x, mu, sigma)
            return n, result + np.log(n) if log else result * n

        def ext_grad(x, n, mu, sigma):
            g = grad(x, mu, sigma)
            if log:
                g = np.vstack((np.full_like(x, 1 / n), g))
            else:
                g = np.vstack((model(x, mu, sigma), n * g))
            return np.array([1.0, 0.0, 0.0]), g

        c = ExtendedUnbinnedNLL(x, ext, grad=ext_grad, log=log)
        m = Minuit(c, n=len(x), mu=0, sigma=1)
        m.limits["n"] = (1, None)
    if index % 5 == 0:
        c.mask = np.arange(len(x)) % 3 != 0
    m.limits["sigma"] = (0.01, None)
    return m


def template(rng, index):
    x = np.linspace(-1, 1, 16)
    sig = rng.poisson(25 * np.exp(-5 * x**2)) + 1
    bg = rng.poisson(10 + 3 * x) + 1
    shapes = np.array([sig, bg], dtype=float)
    yields = rng.uniform(30, 400, 2)
    expected = yields @ (shapes / shapes.sum(axis=1, keepdims=True))
    observed = rng.poisson(expected)
    if index % 2:
        shapes = np.stack(
            (shapes, shapes * rng.uniform(0.5, 1.5, shapes.shape)), axis=-1
        )
        observed = np.column_stack((observed, observed * rng.uniform(1, 2, len(x))))
    c = Template(
        observed, np.arange(len(x) + 1), shapes, method=("jsc", "da", "asy")[index % 3]
    )
    if index % 5 == 0:
        c.mask = np.arange(len(x)) % 3 != 0
    return Minuit(c, 100, 100)


def run():
    rng = np.random.default_rng(20261231)
    for problem in (binned, regression, unbinned, template):
        for index in range(125):
            with warnings.catch_warnings(record=True) as found:
                warnings.simplefilter("always")
                m = problem(rng, index)
                m.migrad().hesse()
                print(
                    json.dumps(
                        {
                            "problem": problem.__name__,
                            "index": index,
                            "valid": m.valid,
                            "accurate": m.accurate,
                            "fval": float(m.fval),
                            "values": list(m.values),
                            "errors": list(m.errors),
                            "nfcn": m.nfcn,
                            "warnings": len(found),
                        }
                    )
                )


def compare(before, after):
    with open(before) as f, open(after) as g:
        pairs = [(json.loads(a), json.loads(b)) for a, b in zip(f, g, strict=True)]
    names = {a["problem"] for a, b in pairs}
    for name in sorted(names):
        subset = [(a, b) for a, b in pairs if a["problem"] == name]
        assert all(
            (a["problem"], a["index"]) == (b["problem"], b["index"]) for a, b in subset
        )
        lost = [(a, b) for a, b in subset if a["valid"] and not b["valid"]]
        gained = [(a, b) for a, b in subset if b["valid"] and not a["valid"]]
        same = sum(a == b for a, b in subset)
        both = [(a, b) for a, b in subset if a["valid"] and b["valid"]]
        bias = max(
            np.max(
                np.abs(np.array(a["values"]) - b["values"])
                / np.maximum(b["errors"], 1e-100)
            )
            for a, b in both
        )
        err = max(
            np.max(
                np.abs(np.array(a["errors"]) - b["errors"])
                / np.maximum(b["errors"], 1e-100)
            )
            for a, b in both
        )
        report = {
            "problem": name,
            "fits": len(subset),
            "exactly_equal": same,
            "valid_before": sum(a["valid"] for a, _ in subset),
            "valid_after": sum(b["valid"] for _, b in subset),
            "lost": [a["index"] for a, _ in lost],
            "gained": [a["index"] for a, _ in gained],
            "max_abs_shift_in_errors": float(bias),
            "max_rel_error_change": float(err),
        }
        print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        run()
    else:
        compare(*sys.argv[1:])
