"""Problems with an exact gradient and Hessian, for any number of parameters.

Each problem has the value of a cost function with errordef 1 (like chi-square), and if it
is a sum of squares also the residuals. A parameter p is used as p / scale, so that badly
scaled versions of the same problem can be made.
"""

from dataclasses import dataclass

import numpy as np

TINY = 1e-300


@dataclass
class Fit:
    f: object  # value
    x0: np.ndarray
    g: object = None
    h: object = None
    r: object = None  # residuals
    j: object = None  # derivatives of the residuals, shape (points, parameters)
    lo: np.ndarray | None = None
    hi: np.ndarray | None = None
    value: object = None  # like f, but infinite where the problem is not defined
    ref: float = np.inf
    xref: np.ndarray | None = None
    err: np.ndarray | None = None  # standard errors at the minimum
    truth: np.ndarray | None = None
    goal: float = 0.01  # solved if the value is this close to the minimum. 0.01 is 0.1 standard errors


def quad(n, rng):
    """Correlated normal distribution: the covariance is known."""
    q = np.linalg.qr(rng.normal(size=(n, n)))[0]
    corr = q * np.geomspace(1, 100, n) @ q.T
    d = 1 / np.sqrt(np.diag(corr))
    sigma = 10 ** rng.uniform(-1, 1, n)
    cov = corr * np.outer(d * sigma, d * sigma)
    a = np.linalg.inv(np.linalg.cholesky(cov))
    t = rng.normal(0, 10 * sigma)
    offset = np.full(10 * n, 1.0)
    jac = np.vstack((a, np.zeros((10 * n, n))))
    r = lambda p: np.append(a @ (p - t), offset)  # noqa: E731
    hess = 2 * a.T @ a
    return Fit(
        lambda p: float(np.sum((a @ (p - t)) ** 2) + 10 * n), None, lambda p: hess @ (p - t), lambda p: hess,
        r, lambda p: jac, truth=t, err=sigma,
    )  # fmt: skip


def counts(n, rng):
    """Histogram: signal, background and n - 2 nuisance parameters with a penalty."""
    x = (np.arange(60) + 0.5) / 60
    s = np.exp(-0.5 * ((x - 0.5) / 0.08) ** 2)
    s, b = 300 * s / s.sum(), np.exp(-x)
    b *= 3000 / b.sum()
    k = n - 2
    a = np.array([0.05 * np.cos(np.pi * (i + 1) * x + rng.uniform(0, 6)) for i in range(k)]).reshape(k, 60).T
    truth = np.append(rng.normal(0, 0.1, 2), rng.normal(0, 1, k))

    def parts(p):
        with np.errstate(all="ignore"):
            e = np.exp(np.minimum(a @ p[2:], 500))
            ms, mb = s * np.exp(min(p[0], 500)) * e, b * np.exp(min(p[1], 500)) * e
        return ms, mb, np.maximum(ms + mb, TINY)

    data = rng.poisson(parts(truth)[2]).astype(float)
    logn = np.log(np.maximum(data, 1))

    def dev(mu):
        return 2 * (mu - data + data * (logn - np.log(mu)))

    def f(p):
        return float(np.sum(dev(parts(p)[2])) + p[2:] @ p[2:])

    def jmu(p):
        ms, mb, mu = parts(p)
        return np.column_stack((ms, mb, mu[:, None] * a)), ms, mb, mu

    def g(p):
        j, _, _, mu = jmu(p)
        r = 2 * (1 - data / mu) @ j
        r[2:] += 2 * p[2:]
        return r

    def h(p):
        j, ms, mb, mu = jmu(p)
        w = 1 - data / mu
        r = 2 * (j.T * (data / mu**2)) @ j
        # second derivatives of mu
        r[0, 0] += 2 * w @ ms
        r[1, 1] += 2 * w @ mb
        for i, m in enumerate((ms, mb)):
            v = 2 * (w * m) @ a
            r[i, 2:] += v
            r[2:, i] += v
        r[2:, 2:] += 2 * (a.T * (w * mu)) @ a + 2 * np.eye(k)
        return r

    def res(p):
        mu = parts(p)[2]
        return np.append(np.copysign(np.sqrt(np.maximum(dev(mu), 0)), mu - data), p[2:])

    def jres(p):
        j, _, _, mu = jmu(p)
        r = res(p)[:60]
        small = np.abs(r) < 1e-5
        d = np.where(small, 1 / np.sqrt(mu), (1 - data / mu) / np.where(small, 1, r))
        return np.vstack((d[:, None] * j, np.eye(k, n, 2)))

    return Fit(f, None, g, h, res, jres, truth=truth)


def logistic(n, rng):
    """Unbinned likelihood of a classification, 50 n events. Not a sum of squares."""
    x = rng.normal(size=(50 * n, n))
    x[:, 0] = 1
    truth = rng.normal(0, 1.5 / np.sqrt(n), n)
    y = (rng.random(50 * n) < 1 / (1 + np.exp(-x @ truth))).astype(float)
    sig = lambda t: 1 / (1 + np.exp(-np.clip(t, -500, 500)))  # noqa: E731

    def f(p):
        t = x @ p
        return float(2 * np.sum(np.logaddexp(0, t) - y * t))

    def h(p):
        q = sig(x @ p)
        return 2 * (x.T * (q * (1 - q))) @ x

    return Fit(f, None, lambda p: 2 * (sig(x @ p) - y) @ x, h, truth=truth)


def peaks(n, rng):
    """Chi-square fit of (n - 1) / 3 peaks on a constant."""
    k = (n - 1) // 3
    x = np.linspace(0, 10 * k, 50 * k)
    truth = np.append(3.0, np.ravel([(rng.uniform(5, 10), 10 * i + 5, rng.uniform(1, 2)) for i in range(k)]))

    def parts(p):
        a, m, s = p[1::3], p[2::3], p[3::3]
        with np.errstate(all="ignore"):
            z = (x[:, None] - m) / s
            e = np.exp(-0.5 * z * z)
        return a, s, z, e

    def mu(p):
        a, _, _, e = parts(p)
        return p[0] + e @ a

    sig = 0.5
    y = mu(truth) + rng.normal(0, sig, x.size)

    def res(p):
        return (mu(p) - y) / sig

    def jac(p):
        a, s, z, e = parts(p)
        j = np.empty((x.size, n))
        j[:, 0] = 1
        j[:, 1::3], j[:, 2::3], j[:, 3::3] = e, a * e * z / s, a * e * z * z / s
        return j / sig

    def h(p):
        a, s, z, e = parts(p)
        j, w = jac(p), 2 * res(p) / sig
        r = 2 * j.T @ j
        blocks = {
            (0, 1): w @ (e * z / s), (0, 2): w @ (e * z * z / s), (1, 1): w @ (a * e * (z * z - 1) / s**2),
            (1, 2): w @ (a * e * (z**3 - 2 * z) / s**2), (2, 2): w @ (a * e * (z**4 - 3 * z * z) / s**2),
        }  # fmt: skip
        for (u, v), d in blocks.items():
            i = np.arange(k) * 3 + 1
            r[i + u, i + v] += d
            if u != v:
                r[i + v, i + u] += d
        return r

    return Fit(lambda p: float(np.sum(res(p) ** 2)), None, lambda p: 2 * res(p) @ jac(p), h, res, jac, truth=truth)


def valley(n, rng):
    """Chained Rosenbrock function: a curved narrow valley. Not a fit, but a hard test."""

    def res(p):
        return np.append(10 * (p[1:] - p[:-1] ** 2), 1 - p[:-1])

    def jac(p):
        j = np.zeros((2 * n - 2, n))
        i = np.arange(n - 1)
        j[i, i], j[i, i + 1], j[i + n - 1, i] = -20 * p[:-1], 10, -1
        return j

    def g(p):
        d = np.zeros(n)
        u = 200 * (p[1:] - p[:-1] ** 2)
        d[1:] += u
        d[:-1] += -2 * u * p[:-1] - 2 * (1 - p[:-1])
        return d

    def h(p):
        d = np.zeros(n)
        d[1:] += 200
        d[:-1] += 2 - 400 * (p[1:] - 3 * p[:-1] ** 2)
        o = -400 * p[:-1]
        return np.diag(d) + np.diag(o, 1) + np.diag(o, -1)

    return Fit(lambda p: float(np.sum(res(p) ** 2)), None, g, h, res, jac, truth=np.ones(n))


FAMILIES = {"normal": quad, "histogram": counts, "logistic": logistic, "peaks": peaks, "valley": valley}


def make(family, n, seed):
    if family == "peaks":
        n = max(4, 3 * round((n - 1) / 3) + 1)
    return FAMILIES[family](n, np.random.default_rng([seed, n, 77]))


def rescale(fit, s):
    """Use q = p * s as the parameters."""
    out = Fit(lambda q: fit.f(q / s), fit.x0 * s)
    out.g = lambda q: fit.g(q / s) / s
    out.h = lambda q: fit.h(q / s) / np.outer(s, s)
    if fit.r:
        out.r, out.j = lambda q: fit.r(q / s), lambda q: fit.j(q / s) / s
    out.truth = fit.truth * s
    out.ref, out.xref, out.err = fit.ref, fit.xref * s, fit.err * s
    return out
