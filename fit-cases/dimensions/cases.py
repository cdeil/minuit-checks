"""Fits in 1 to 100 parameters with an independent reference. NumPy only.

Each family is one function of the dimension. `f` is what the minimizer sees.
`exact` is the same objective without the added rounding or noise, and `grad` is
its derivative. All take one vector in external coordinates. The start is given,
the step is iminuit's default of 1% of the start or 0.1 for a start at zero.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np


def _lift(name):
    """Use NumPy for floats and mpmath for object arrays, so tests can add digits."""

    def fun(x):
        x = np.asarray(x)
        if x.dtype == object:
            import mpmath

            return np.frompyfunc(getattr(mpmath, name), 1, 1)(x)
        return getattr(np, name)(x)

    return fun


exp, log, sin, cos = map(_lift, ("exp", "log", "sin", "cos"))


def softplus(x):
    """log(1 + exp(x)) without overflow."""
    if np.asarray(x).dtype == object:
        return log(1 + exp(x))
    return np.logaddexp(0, x)


@dataclass
class Case:
    family: str
    n: int
    exact: Callable
    grad: Callable
    start: list
    up: float = 1.0
    f: Callable | None = None
    limits: list | None = None
    # regular: positive definite Hessian at the solution
    # singular: unique minimum with a vanishing Hessian
    # none: the infimum lies at infinity, so no result is right
    kind: str = "regular"
    solution: list | None = None  # closed form, where there is one
    hints: list = field(default_factory=list)  # extra starts for the reference
    variant: str = ""
    domain: list | None = None  # limits a user could add to keep f finite

    def __post_init__(self):
        self.f = self.f or self.exact
        self.start = [float(v) for v in self.start]
        self.limits = self.limits or [(None, None)] * self.n
        self.name = f"{self.family}{self.variant and '-' + self.variant}/{self.n}"

    @property
    def interest(self):
        return list(range(min(self.n, 2)))


def rng(family, n):
    return np.random.default_rng([2026, n, *family.encode()])


def quadratic(family, n, precision, mu, start, **kw):
    """Chi-square with a known inverse covariance."""
    return Case(
        family,
        n,
        lambda x: (x - mu) @ precision @ (x - mu),
        lambda x: 2 * precision @ (x - mu),
        start,
        solution=list(mu),
        **kw,
    )


def equicorrelated(n, rho, sigma):
    """Inverse of sigma_i sigma_j (rho + (1-rho) delta_ij), in closed form."""
    p = np.eye(n) - rho / (1 + (n - 1) * rho)
    return p / (1 - rho) / np.outer(sigma, sigma)


# Smooth, well-scaled controls


def control(n):
    mu = np.linspace(1, 2, n)
    return quadratic("control", n, equicorrelated(n, 0.3, np.ones(n)), mu, np.zeros(n))


def lifetime(n):
    """Mean of an exponential from 12 decays. The interval is asymmetric."""
    t = rng("lifetime", n).exponential(3.0, 12)
    return Case(
        "lifetime",
        1,
        lambda x: t.sum() / x[0] + len(t) * log(x[0]),
        lambda x: np.array([(len(t) - t.sum() / x[0]) / x[0]]),
        [1.0],
        0.5,
        limits=[(1e-3, None)],
        solution=[t.mean()],
    )


# Correlation, conditioning and units


def correlated(n):
    """All pairs correlated at 0.999999."""
    mu = np.linspace(1, 2, n)
    p = equicorrelated(n, 1 - 1e-6, np.ones(n))
    return quadratic("correlated", n, p, mu, np.zeros(n))


def weak(n):
    """Each pair is measured through its sum, with a prior 1e5 times wider."""
    p, mu = np.eye(n), np.ones(n)
    for i in range(0, n - 1, 2):
        p[i : i + 2, i : i + 2] = 1e4 + np.eye(2) * 1e-6
    return quadratic("weak", n, p, 3 * mu, np.zeros(n))


def tiny(n):
    """Errors near 1e-9 with a start at zero, so the default step is 0.1."""
    s = 1e-9 * np.geomspace(1, 3, n)
    return quadratic("tiny", n, np.diag(s**-2), 5 * s, np.zeros(n))


def logistic(n):
    """Logistic regression with feature units from 1e-4 to 1e4."""
    r = rng("logistic", n)
    scale = np.geomspace(1e-4, 1e4, n)
    z = r.normal(size=(50 * n, n))
    y = r.random(len(z)) < 1 / (1 + np.exp(-z @ r.normal(0, 1 / np.sqrt(n), n)))
    return _logistic("logistic", n, z * scale, y)


def separable(n):
    """Perfectly separated classes. The likelihood improves without end."""
    r = rng("separable", n)
    z = r.normal(size=(20 * n, n))
    return _logistic("separable", n, z, z @ np.ones(n) > 0, kind="none")


def _logistic(family, n, z, y, **kw):
    sign = np.where(y, 1.0, -1.0)[:, None] * z

    def grad(b):
        return -sign.T @ (1 / (1 + np.exp(np.clip(sign @ b, -700, 700))))

    return Case(
        family, n, lambda b: np.sum(softplus(-(sign @ b))), grad, np.zeros(n), 0.5, **kw
    )


# Curvature that changes on the way


def funnel(n):
    """The width of n-1 coordinates depends on the first."""

    def exact(x):
        return ((x[0] - 1) / 1.5) ** 2 + (x[1:] @ x[1:]) * exp(-x[0])

    def grad(x):
        e = np.exp(-x[0])
        return np.r_[2 * (x[0] - 1) / 2.25 - x[1:] @ x[1:] * e, 2 * x[1:] * e]

    return Case(
        "funnel", n, exact, grad, [-2] + [3] * (n - 1), solution=[1] + [0] * (n - 1)
    )


def twist(n):
    """Pairs on a parabola. MINOS gives +5 where HESSE gives 0.1."""
    odd = n % 2

    def parts(x):
        return x[0 : n - odd : 2], x[1 : n - odd : 2]

    def exact(x):
        a, b = parts(x)
        d = (b - 5 * a * a) * 10
        return a @ a + d @ d + (x[-1] ** 2 if odd else 0)

    def grad(x):
        a, b = parts(x)
        d = b - 5 * a * a
        g = np.zeros(n)
        g[0 : n - odd : 2] = 2 * a - 2000 * a * d
        g[1 : n - odd : 2] = 200 * d
        if odd:
            g[-1] = 2 * x[-1]
        return g

    return Case(
        "twist", n, exact, grad, [3, 1] * (n // 2) + [1] * odd, solution=[0] * n
    )


def quartic(n):
    """A fourth power in every direction. The Hessian vanishes at the minimum."""
    a = np.eye(n) + 0.5 * np.eye(n, k=1)
    sol = np.linalg.solve(a, np.ones(n))

    def exact(x):
        return np.sum((a @ x - 1) ** 4)

    def grad(x):
        return 4 * a.T @ (a @ x - 1) ** 3

    return Case("quartic", n, exact, grad, [3] * n, kind="singular", solution=list(sol))


# Limits


def wide(n):
    """The control with limits a million errors away."""
    c = control(n)
    c.family, c.limits = "wide", [(-1e6, 1e6)] * n
    c.__post_init__()
    return c


def edge(n):
    """Lower limits at zero. Coordinates sit 0.01 errors inside, outside or far off."""
    mu = np.resize([0.01, 4.0, -1.0], n)
    c = quadratic(
        "edge",
        n,
        equicorrelated(n, 0.5, np.ones(n)),
        mu,
        np.ones(n),
        limits=[(0, None)] * n,
    )
    c.solution = None if n > 2 else c.solution
    return c


def onoff(n):
    """One signal strength and n-1 backgrounds, each measured with few counts."""
    r = rng("onoff", n)
    b = r.uniform(0.3, 4, n - 1)
    w = r.uniform(0.5, 1.5, n - 1)
    on, off = r.poisson(2 * w + b), r.poisson(2 * b)

    def exact(x):
        mu, nu = x[0] * w + x[1:], 2 * x[1:]
        v = np.sum(mu) + np.sum(nu)
        return v - on[on > 0] @ log(mu[on > 0]) - off[off > 0] @ log(nu[off > 0])

    def grad(x):
        mu, nu = x[0] * w + x[1:], x[1:]
        a = 1 - np.divide(on, mu, out=np.zeros(n - 1), where=on > 0)
        c = 2 - np.divide(off, nu, out=np.zeros(n - 1), where=off > 0)
        return np.r_[a @ w, a + c]

    return Case("onoff", n, exact, grad, [1] * n, 0.5, limits=[(0, None)] * n)


def templates(n):
    """Non-negative amplitudes of overlapping bumps, some of them absent."""
    r = rng("templates", n)
    t = np.linspace(0, n + 1, 4 * n + 8)
    a = np.exp(-0.5 * ((t[:, None] - np.arange(1, n + 1)) / 0.9) ** 2)
    truth = np.where(np.arange(n) % 3 == 1, 0.0, r.uniform(20, 100, n))
    y = r.poisson(a @ truth + 2)

    def exact(x):
        mu = a @ x + 2
        return np.sum(mu) - y @ log(mu)

    return Case(
        "templates",
        n,
        exact,
        lambda x: a.T @ (1 - y / (a @ x + 2)),
        [10] * n,
        0.5,
        limits=[(0, None)] * n,
    )


def nonfinite(n):
    """Linear rates without limits. A step from 100 overshoots to a negative rate, NaN."""
    r = rng("nonfinite", n)
    t = np.linspace(0, max(n - 1, 1), 5 * n)
    a = np.maximum(0, 1 - np.abs(t[:, None] - np.arange(n)))
    y = r.poisson(a @ r.uniform(3, 30, n)) + 1

    def exact(x):
        with np.errstate(invalid="ignore", divide="ignore"):
            mu = a @ x
            return np.sum(mu) - y @ log(mu)

    def grad(x):
        with np.errstate(invalid="ignore", divide="ignore"):
            return a.T @ (1 - y / (a @ x))

    if n == 1:
        a = np.ones((5, 1))
    return Case("nonfinite", n, exact, grad, [100] * n, 0.5, domain=[(0, None)] * n)


# Finite precision


def offset(n):
    """The control plus 1e11, so the value resolves about 1.5e-5."""
    c = control(n)
    c.family, c.f = "offset", lambda x: 1e11 + c.exact(x)
    c.__post_init__()
    return c


def noisy(n):
    """The control with reproducible noise of about 0.001 from the last bits."""
    c = control(n)
    k = np.random.default_rng(1).uniform(1e6, 1e7, n)
    c.family, c.f = "noisy", lambda x: c.exact(x) + 1e-3 * np.sin(k @ x * 1e3)
    c.__post_init__()
    return c


def single(n):
    """Linear regression accumulated in float32 from thousands of terms."""
    r = rng("single", n)
    m = 2000 + 20 * n
    a = r.normal(size=(m, n)) / np.sqrt(m)
    a[:, 0] = 1 / np.sqrt(m)
    s = np.sqrt(m) * a
    y = s @ np.linspace(1, 2, n) + r.normal(size=m)
    sf, yf = s.astype(np.float32), y.astype(np.float32)

    def f(x):
        d = yf - sf @ np.asarray(x).astype(np.float32)
        return np.dot(d, d)

    return Case(
        "single",
        n,
        lambda x: np.sum((y - s @ x) ** 2),
        lambda x: -2 * s.T @ (y - s @ x),
        [0] * n,
        f=f,
        solution=np.linalg.lstsq(s, y)[0].tolist(),
    )


def chain(n):
    """Poisson counts with a log-rate that follows a random walk of width 0.05."""
    r = rng("chain", n)
    y = r.poisson(np.exp(2.5 + np.cumsum(r.normal(0, 0.05, n))))

    def exact(x):
        d = np.diff(x) / 0.05
        return np.sum(exp(x)) - y @ x + 0.5 * d @ d

    def grad(x):
        d = np.diff(x) / 0.05**2
        return np.exp(x) - y + np.r_[0, d] - np.r_[d, 0]

    return Case("chain", n, exact, grad, [0] * n, 0.5)


# Heavy tails and competing minima


def student(n):
    """Linear regression with Student t errors of 2 degrees of freedom."""
    r = rng("student", n)
    m = 12 * n
    a = r.normal(size=(m, n))
    y = a @ np.linspace(1, 2, n) + r.standard_t(2, m)

    def exact(x):
        return 1.5 * np.sum(log(1 + (y - a @ x) ** 2 / 2))

    def grad(x):
        d = y - a @ x
        return -3 * a.T @ (d / (2 + d * d))

    return Case("student", n, exact, grad, [0] * n, 0.5)


def cauchy(n):
    """Location (and log scale) of a Cauchy sample with two clusters."""
    y = np.array([-5.2, -4.9, -4.7, -5.4, 4.6, 5.0, 5.1, 5.3, 4.8, 5.5])

    def exact(x):
        s = x[1] if n > 1 else x[0] * 0
        return np.sum(log(1 + ((y - x[0]) * exp(-s)) ** 2)) + len(y) * s

    def grad(x):
        s = x[1] if n > 1 else 0.0
        z = (y - x[0]) * np.exp(-s)
        w = 2 * z / (1 + z * z)
        return np.array([-w.sum() * np.exp(-s), len(y) - w @ z])[:n]

    return Case("cauchy", n, exact, grad, [-4, 0][:n], 0.5, hints=[[5, 0][:n]])


def wells(n):
    """Independent tilted double wells. The start is in the higher one."""

    def exact(x):
        return np.sum(5 * (x * x - 1) ** 2 + x)

    roots = np.roots([20, 0, -20, 1])
    best = min(roots.real, key=lambda v: 5 * (v * v - 1) ** 2 + v)
    return Case(
        "wells",
        n,
        exact,
        lambda x: 20 * x * (x * x - 1) + 1,
        [1.2] * n,
        solution=[best] * n,
        hints=[[-1] * n],
    )


def frequency(n):
    """A sinusoid with a start about two and a half cycles off."""
    t = np.linspace(0, 10, 60)
    y = 2 * np.sin(1.3 * 2 * np.pi * t) + rng("frequency", n).normal(0, 0.5, 60)
    amp = [2, 0]

    def exact(x):
        w = x[0] * 2 * np.pi * t
        a = x[1:2] if n > 1 else amp[:1]
        b = x[2:3] if n > 2 else amp[1:]
        return np.sum(((y - a[0] * sin(w) - b[0] * cos(w)) / 0.5) ** 2)

    def grad(x):
        w = x[0] * 2 * np.pi * t
        a = x[1] if n > 1 else 2.0
        b = x[2] if n > 2 else 0.0
        d = -8 * (y - a * np.sin(w) - b * np.cos(w))
        dw = (a * np.cos(w) - b * np.sin(w)) * 2 * np.pi * t
        return np.array([d @ dw, d @ np.sin(w), d @ np.cos(w)])[:n]

    return Case(
        "frequency", n, exact, grad, [1.05, 1, 0.5][:n], hints=[[1.3, 2, 0][:n]]
    )


def peaks(n, far=False):
    """Gaussian peaks on a constant. Far starts see almost no slope in the position."""
    k = max(1, n // 3)
    t = np.linspace(0, 10 * k, 60 * k)
    mu0 = 10 * np.arange(k) + 5.0
    full = np.r_[1.0, np.column_stack([np.full(k, 5.0), mu0, np.full(k, 0.6)]).ravel()]
    # One parameter keeps only the position, three keep one peak without a constant.
    free = {1: [2], 3: [1, 2, 3]}.get(n, list(range(n)))
    y = rng("peaks", n).normal(0, 1, len(t))
    y = y + 1 + sum(5 * np.exp(-0.5 * ((t - m) / 0.6) ** 2) for m in mu0)

    def expand(x):
        p = full.astype(np.asarray(x).dtype)
        p[free] = x
        return p[0], p[1::3], p[2::3], p[3::3]

    def exact(x):
        c, a, m, s = expand(x)
        r = y - c - exp(-(((t[:, None] - m) / s) ** 2) / 2) @ a
        return r @ r

    def grad(x):
        c, a, m, s = expand(x)
        z = (t[:, None] - m) / s
        e = np.exp(-0.5 * z * z)
        d = -2 * (y - c - e @ a)
        g = np.zeros(len(full))
        g[0] = d.sum()
        g[1::3], g[2::3], g[3::3] = d @ e, d @ (e * z) * a / s, d @ (e * z * z) * a / s
        return g[free]

    shift = 4.0 if far else 0.7
    begin = np.r_[
        0.5, np.column_stack([np.full(k, 3.0), mu0 + shift, np.ones(k)]).ravel()
    ]
    limits = [(None, None)] + [(None, None), (None, None), (0.05, 20)] * k
    return Case(
        "peaks",
        n,
        exact,
        grad,
        begin[free],
        limits=[limits[i] for i in free],
        hints=[full[free]],
        variant="far" if far else "near",
    )


PLAN = {
    control: (1, 2, 3, 10, 20, 100),
    lifetime: (1,),
    correlated: (2, 3, 10, 20, 100),
    weak: (2, 3, 10, 20, 100),
    tiny: (1, 2, 3, 10, 20, 100),
    logistic: (2, 3, 10, 20, 100),
    separable: (1, 2, 3, 10, 20),
    funnel: (2, 3, 10, 20, 100),
    twist: (2, 3, 10, 20, 100),
    quartic: (1, 2, 3, 10, 20, 100),
    wide: (1, 2, 3, 10, 20, 100),
    edge: (1, 2, 3, 10, 20, 100),
    onoff: (2, 3, 10, 20, 100),
    templates: (1, 2, 3, 10, 20, 100),
    nonfinite: (1, 2, 3, 10, 20, 100),
    offset: (1, 2, 3, 10, 20, 100),
    noisy: (1, 2, 3, 10, 20, 100),
    single: (1, 2, 3, 10, 20, 100),
    chain: (2, 3, 10, 20, 100),
    student: (1, 2, 3, 10, 20, 100),
    cauchy: (1, 2),
    wells: (1, 2, 3, 10),
    frequency: (1, 2, 3),
    peaks: (1, 3, 10),
}


def suite():
    for family, dims in PLAN.items():
        for n in dims:
            yield family(n)
            if family is peaks:
                yield peaks(n, far=True)
