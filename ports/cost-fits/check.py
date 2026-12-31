"""Generate shared fixtures, fit them with iminuit and check both engines."""

import csv
import math
import sys
from argparse import ArgumentParser
from collections.abc import Callable
from dataclasses import dataclass
from functools import wraps
from pathlib import Path

import iminuit
import numpy as np
import scipy
from iminuit import Minuit, cost
from numpy.testing import assert_allclose
from scipy.optimize import brentq, minimize_scalar
from scipy.special import xlogy

TOL = 0.001
FIELDS = (
    "nfcn",
    "ngrad",
    "fcn",
    "grad",
    "model",
    "model_grad",
    "dual",
    "integral",
    "same_point",
)


@dataclass
class Case:
    name: str
    kind: str
    start: tuple
    step: tuple
    low: tuple
    high: tuple
    x: np.ndarray
    y: tuple | np.ndarray = ()
    sigma: tuple | np.ndarray = ()
    mask: tuple = ()
    profile: int = 0


def cases():
    x = np.arange(25) / 8
    sigma = 0.015 * (1 + (np.arange(25) % 5) ** 2)
    y = 2.1 * np.exp(-np.exp(-0.2) * x) + sigma * (
        0.22 * np.sin(7 * x) + 0.08 * np.cos(11 * x)
    )
    yield Case(
        "decay",
        "least_squares",
        (1.3, 0.1),
        (0.25, 0.15),
        (0.01, -3),
        (5, 2),
        x,
        y,
        sigma,
        profile=1,
    )

    i = np.arange(1, 38)
    x = 1 + 1e-4 * (np.sin(i) + 0.35 * np.cos(3 * i) + 0.02 * i)
    yield Case(
        "narrow",
        "unbinned",
        (1.00013, math.log(1.7e-4)),
        (4e-5, 0.2),
        (0.9996, math.log(1e-6)),
        (1.0005, math.log(1e-3)),
        x,
    )

    x = ((np.arange(40) + 0.5) / 40) ** (1 / 11)
    x[0] = 0.13
    yield Case(
        "unbinned-rate",
        "extended_unbinned",
        (1.1, math.log(11)),
        (0.2, 0.3),
        (-3, -1),
        (4, 8),
        x,
        profile=1,
    )

    yield Case(
        "binned-empty",
        "binned_empty",
        (1.2,),
        (0.25,),
        (-2.0,),
        (4.0,),
        np.array([0, 0.1, 0.25, 0.50, 0.80, 0.95, 1.0]),
        (0, 1, 0, 16, 63, 120),
        mask=(1, 1, 0, 1, 1, 1),
    )

    edges = np.array([0.25, 0.50, 0.80, 0.95, 0.985])
    selected = (1, 0, 18, 98)
    for model in ("window", "raw"):
        yield Case(
            "binned-" + model,
            "binned_" + model,
            (1.2,),
            (0.25,),
            (-2.0,),
            (4.5,),
            edges,
            selected,
        )
    for model in ("rate", "accepted"):
        yield Case(
            "binned-" + model,
            "binned_" + model,
            (1.2, math.log(40)),
            (0.25, 0.3),
            (-2.0, -1),
            (4.5, 8),
            edges,
            selected,
        )


def numbers(text):
    return np.array([float(x) for x in text.split(",") if x])


def fixture_rows():
    for c in cases():
        fields = (c.start, c.step, c.low, c.high, c.x, c.y, c.sigma, c.mask)
        yield (c.name, c.kind, *(",".join(map(str, v)) for v in fields), c.profile + 1)


def cdf_terms(edges, log_shape):
    a = np.exp(log_shape)
    power = edges**a
    log_edges = np.log(edges, where=edges > 0, out=np.zeros_like(edges))
    log_factor = a * log_edges
    return power, log_factor * power, (log_factor + log_factor**2) * power


def make_cost(c, model_count, model_grad_count):
    def counted(fun, count):
        @wraps(fun)
        def call(*args):
            count[0] += 1
            return fun(*args)

        return call

    def model(f):
        return counted(f, model_count)

    def gradient(f):
        return counted(f, model_grad_count)

    if c.kind == "least_squares":

        def decay(x, amp, rate):
            return amp * np.exp(-np.exp(rate) * x)

        def decay_grad(x, amp, rate):
            t = np.exp(rate) * x
            e = np.exp(-t)
            return np.array([e, -amp * t * e])

        return cost.LeastSquares(
            c.x, c.y, c.sigma, model(decay), grad=gradient(decay_grad)
        )

    if c.kind == "unbinned":

        def gaussian(x, mu, log_sigma):
            z = (x - mu) * np.exp(-log_sigma)
            return -0.5 * np.log(2 * np.pi) - log_sigma - 0.5 * z**2

        def gaussian_grad(x, mu, log_sigma):
            precision = np.exp(-log_sigma)
            z = (x - mu) * precision
            return np.array([z * precision, z**2 - 1])

        return cost.UnbinnedNLL(
            c.x, model(gaussian), log=True, grad=gradient(gaussian_grad)
        )

    if c.kind == "extended_unbinned":

        def intensity(x, shape, log_yield):
            return np.exp(log_yield), log_yield + shape + (np.exp(shape) - 1) * np.log(
                x
            )

        def intensity_grad(x, shape, log_yield):
            return np.array([0, np.exp(log_yield)]), np.array(
                [1 + np.exp(shape) * np.log(x), np.ones_like(x)]
            )

        return cost.ExtendedUnbinnedNLL(
            c.x, model(intensity), log=True, grad=gradient(intensity_grad)
        )

    def cdf(x, shape):
        y = x ** np.exp(shape)
        if c.kind in ("binned_window", "binned_accepted"):
            return (y - y[0]) / (y[-1] - y[0])
        return y

    def cdf_grad(x, shape):
        y, dy, _ = cdf_terms(x, shape)
        if c.kind in ("binned_window", "binned_accepted"):
            span = y[-1] - y[0]
            slope = dy[-1] - dy[0]
            return ((dy - dy[0]) / span - (y - y[0]) * slope / span**2)[None, :]
        return dy[None, :]

    if c.kind in ("binned_rate", "binned_accepted"):

        def cumulative_count(x, shape, log_yield):
            return np.exp(log_yield) * cdf(x, shape)

        def cumulative_count_grad(x, shape, log_yield):
            return np.exp(log_yield) * np.vstack((cdf_grad(x, shape), cdf(x, shape)))

        return cost.ExtendedBinnedNLL(
            c.y, c.x, model(cumulative_count), grad=gradient(cumulative_count_grad)
        )
    result = cost.BinnedNLL(c.y, c.x, model(cdf), grad=gradient(cdf_grad))
    if c.mask:
        result.mask = np.array(c.mask, dtype=bool)
    return result


@dataclass
class Oracle:
    x: np.ndarray
    value: Callable[[np.ndarray], float]
    profile: Callable[[float], float]
    covariance: np.ndarray


def oracle(c, *, truncated_conditional=True):
    """Use direct objectives, exact profiling or scalar stationarity equations."""
    if c.kind == "least_squares":
        x, y, w = c.x, c.y, 1 / c.sigma**2

        def value(p):
            amp, q = p
            return np.dot(w, (y - amp * np.exp(-np.exp(q) * x)) ** 2)

        def best_amp(q):
            shape = np.exp(-np.exp(q) * x)
            return np.dot(w * shape, y) / np.dot(w * shape, shape)

        def profile(q):
            return value((best_amp(q), q))

        amp_rate = minimize_scalar(
            profile,
            bounds=(c.low[1], c.high[1]),
            method="bounded",
            options={"xatol": 1e-13},
        ).x
        amp = best_amp(amp_rate)
        t = np.exp(amp_rate) * x
        e = np.exp(-t)
        residual = y - amp * e
        jac = np.array([e, -amp * t * e])
        hessian = 2 * (jac * w) @ jac.T
        cross = 2 * np.dot(w * residual, t * e)
        hessian += np.array(
            [[0, cross], [cross, -2 * np.dot(w * residual, amp * (t**2 - t) * e)]]
        )
        return Oracle(
            np.array([amp, amp_rate]), value, profile, 2 * np.linalg.inv(hessian)
        )

    if c.kind == "unbinned":
        n = len(c.x)
        center = math.fsum(c.x) / n
        var = math.fsum((c.x - center) ** 2) / n
        p = np.array([center, 0.5 * np.log(var)])

        def value(p):
            mu, q = p
            return n * (np.log(2 * np.pi) + 2 * q) + np.dot(
                c.x - mu, c.x - mu
            ) * np.exp(-2 * q)

        def profile(mu):
            return value(p) + n * np.log1p((mu - center) ** 2 / var)

        return Oracle(p, value, profile, np.diag([var / n, 0.5 / n]))

    if c.kind == "extended_unbinned":
        n = len(c.x)
        sum_log = math.fsum(np.log(c.x))
        p = np.array([np.log(-n / sum_log), np.log(n)])

        def value(p):
            r, q = p
            return 2 * (np.exp(q) - n * (q + r) - np.expm1(r) * sum_log)

        return Oracle(p, value, lambda q: value((p[0], q)), np.diag([1 / n, 1 / n]))

    mask = np.array(c.mask if c.mask else [True] * len(c.y), dtype=bool)
    n = np.asarray(c.y)[mask]
    total = sum(n)
    conditional = c.kind != "binned_raw" or truncated_conditional

    def bins(q):
        return [np.diff(e)[mask] for e in cdf_terms(c.x, q)]

    def shape(q):
        b, *_ = bins(q)
        probs = b / sum(b) if conditional else b
        return 2 * np.sum(xlogy(n, n / (total * probs)))

    def slope(q):
        b, db, _ = bins(q)
        gradient = np.dot(n, db / b)
        if conditional:
            gradient -= total * sum(db) / sum(b)
        return -2 * gradient

    q = brentq(slope, c.low[0], c.high[0], xtol=1e-14)
    b, db, ddb = bins(q)
    dlog = sum(db) / sum(b)
    local_curvature = -2 * np.dot(n, ddb / b - (db / b) ** 2)
    if conditional:
        local_curvature += 2 * total * (sum(ddb) / sum(b) - dlog**2)
    if c.kind not in ("binned_rate", "binned_accepted"):
        return Oracle(
            np.array([q]),
            lambda p: shape(p[0]),
            shape,
            np.array([[2 / local_curvature]]),
        )

    def acceptance(q):
        return sum(bins(q)[0]) if c.kind == "binned_rate" else 1

    def value(p):
        q, log_yield = p
        eta = log_yield + np.log(acceptance(q)) - np.log(total)
        return shape(q) + 2 * total * (np.expm1(eta) - eta)

    p = np.array([q, np.log(total / acceptance(q))])
    mixing = np.array([dlog if c.kind == "binned_rate" else 0.0, 1.0])
    hessian = np.diag([local_curvature, 0.0]) + 2 * total * np.outer(mixing, mixing)
    return Oracle(p, value, shape, 2 * np.linalg.inv(hessian))


def fit(c, mode):
    counts = dict.fromkeys(FIELDS, 0)
    model_count, model_grad_count = [0], [0]
    fit_cost = make_cost(c, model_count, model_grad_count)
    start_f = fit_cost(*c.start) / fit_cost.errordef
    start_g = fit_cost.grad(*c.start) / fit_cost.errordef
    model_count[0] = model_grad_count[0] = 0

    last_fcn = None

    def f(*p):
        nonlocal last_fcn
        last_fcn = p
        counts["fcn"] += 1
        return fit_cost(*p) / fit_cost.errordef

    def g(*p):
        nonlocal last_fcn
        counts["same_point"] += p == last_fcn
        last_fcn = None
        counts["grad"] += 1
        return fit_cost.grad(*p) / fit_cost.errordef

    m = Minuit(
        f,
        *c.start,
        grad=g if mode == "gradient" else None,
        name=tuple(f"p{i}" for i in range(len(c.start))),
    )
    m.errordef = 1
    m.limits = list(zip(c.low, c.high))
    m.errors = c.step
    m.strategy = 1
    m.tol = TOL

    previous = counts.copy()

    def stage(name, merror=None):
        nonlocal previous
        counts.update(
            nfcn=m.nfcn,
            ngrad=m.ngrad,
            model=model_count[0],
            model_grad=model_grad_count[0],
        )
        delta = {k: counts[k] - previous[k] for k in FIELDS}
        previous = counts.copy()
        p = np.array(m.values)
        return dict(
            case=c.name,
            mode=mode,
            stage=name,
            valid=m.valid,
            **delta,
            fval=m.fval,
            start_f=start_f,
            start_g=start_g,
            x=p,
            errors=np.array(m.errors),
            cov=np.asarray(m.covariance),
            endpoints=p[c.profile] + np.array([merror.lower, merror.upper])
            if merror
            else [],
            bound_valid=merror.lower_valid and merror.upper_valid if merror else False,
        )

    m.migrad(iterate=1, use_simplex=False, ncall=4000)
    yield stage("migrad")
    m.hesse()
    yield stage("hesse")
    if c.kind != "binned_raw":
        name = m.parameters[c.profile]
        m.minos(name, ncall=4000)
        yield stage("minos", m.merrors[name])


def read_julia(path):
    with path.open(newline="") as stream:
        for row in csv.DictReader(stream, delimiter="\t"):
            for key in FIELDS:
                row[key] = int(row[key])
            for key in ("fval", "start_f"):
                row[key] = float(row[key])
            for key in ("start_g", "x", "errors", "cov", "endpoints"):
                row[key] = numbers(row[key])
            row["cov"] = row["cov"].reshape(len(row["x"]), -1)
            row["valid"] = row["valid"] == "true"
            row["bound_valid"] = row["bound_valid"] == "true,true"
            yield row


def verify_counts(c, engine, row):
    label = c.name, engine, row["mode"], row["stage"]
    assert row["nfcn"] == row["fcn"], (label, row["nfcn"], row["fcn"])
    assert row["ngrad"] == row["grad"], (label, row["ngrad"], row["grad"])
    assert 0 <= row["same_point"] <= row["grad"], label
    if engine == "julia":
        samples = len(c.x)
        assert row["dual"] == row["grad"], label
        assert row["model"] == samples * (row["fcn"] + row["dual"]), label
        if c.kind == "extended_unbinned":
            assert row["integral"] == row["fcn"] + row["dual"], label
    else:
        extra = 0 if c.kind in ("unbinned", "extended_unbinned") else row["grad"]
        assert row["model"] == row["fcn"] + extra, label
        assert row["model_grad"] == row["grad"], label


def verify(c, row, ref):
    label = (c.name, row["mode"], row["stage"])
    assert row["valid"], label
    fmin = ref.value(ref.x)
    errors = np.sqrt(np.diag(ref.covariance))
    gap = ref.value(row["x"]) - fmin
    assert -1e-10 <= gap < 1e-4, (label, gap)
    assert_allclose(
        row["fval"], ref.value(row["x"]), rtol=2e-11, atol=1e-10, err_msg=str(label)
    )
    assert_allclose(
        row["start_f"], ref.value(c.start), rtol=2e-12, atol=1e-11, err_msg=str(label)
    )
    exact_gradient = []
    for i, step in enumerate(c.step):
        d = np.eye(len(c.start))[i] * step * 0.001
        x = np.array(c.start)
        numerator = (
            ref.value(x - 2 * d)
            - 8 * ref.value(x - d)
            + 8 * ref.value(x + d)
            - ref.value(x + 2 * d)
        )
        exact_gradient.append(numerator / (12 * d[i]))
    assert_allclose(
        row["start_g"], exact_gradient, rtol=3e-7, atol=5e-7, err_msg=str(label)
    )
    cov_error = np.max(np.abs(row["cov"] - ref.covariance) / np.outer(errors, errors))
    level_error = 0.0
    if row["stage"] == "hesse":
        assert cov_error < 0.05, (label, cov_error)
        assert np.max(np.abs(row["errors"] / errors - 1)) < 0.025, label
    elif row["stage"] == "minos":
        assert row["bound_valid"], label
        theta = ref.x[c.profile]
        endpoints = row["endpoints"]
        assert endpoints[0] < theta < endpoints[1], (label, endpoints)
        level_error = max(abs(ref.profile(x) - fmin - 1) for x in endpoints)
        assert level_error < 0.005, (label, level_error)
    return gap, cov_error, level_error


def table(julia_csv):
    lookup = {c.name: c for c in cases()}
    refs = {c.name: oracle(c) for c in lookup.values()}
    raw_binned = oracle(lookup["binned-raw"], truncated_conditional=False)
    print(
        "case,engine,mode,stage,nfcn,ngrad,fcn,grad,model,model_grad,dual,integral,same_point,"
        "fval_gap,cov_error,level_error,fval,x,errors,endpoints"
    )
    runs = [
        ("julia", read_julia(julia_csv)),
        (
            "iminuit",
            (
                r
                for c in lookup.values()
                for mode in ("numeric", "gradient")
                for r in fit(c, mode)
            ),
        ),
    ]
    for engine, rows in runs:
        for row in rows:
            c = lookup[row["case"]]
            ref = (
                raw_binned
                if engine == "iminuit" and c.kind == "binned_raw"
                else refs[c.name]
            )
            verify_counts(c, engine, row)
            gap, cov_error, level_error = verify(c, row, ref)
            scalar_fields = [
                c.name,
                engine,
                row["mode"],
                row["stage"],
                *(row[k] for k in FIELDS),
            ]
            stats = [gap, cov_error, level_error, row["fval"]]
            vectors = [row[k] for k in ("x", "errors", "endpoints")]
            print(
                *scalar_fields,
                *(f"{v:.12g}" for v in stats),
                *(" ".join(f"{e:.12g}" for e in v) for v in vectors),
                sep=",",
            )


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("fixtures", "check"))
    parser.add_argument("julia_csv", nargs="?", type=Path)
    args = parser.parse_args()
    measured = (
        sys.version_info[:3],
        iminuit.__version__,
        np.__version__,
        scipy.__version__,
    )
    expected = ((3, 14, 10), "2.34.0", "2.5.5", "1.18.1")
    if measured != expected:
        raise RuntimeError(f"Replay versions {measured} differ from {expected}")
    if args.command == "fixtures":
        csv.writer(sys.stdout, delimiter="\t", lineterminator="\n").writerows(
            fixture_rows()
        )
    else:
        table(args.julia_csv)


if __name__ == "__main__":
    main()
