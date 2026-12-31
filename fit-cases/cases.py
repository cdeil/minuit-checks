"""Small deterministic fits. Each objective takes one vector in external coordinates."""

import json
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

import nist


@dataclass
class Case:
    name: str
    f: Callable
    start: list
    step: list
    target: float = 0.0
    atol: float = 1e-4
    grad: Callable | None = None
    bounds: list | None = None
    fixed: tuple = ()
    residual: Callable | None = None
    precision: float | None = None
    up: float = 1.0
    # An objective near target can still hide a large coordinate error.
    solution: list | None = None
    xtol: float | None = None
    identifiable: bool = True

    def inside(self, x):
        return (
            len(x) == len(self.start)
            and np.all(np.isfinite(x))
            and all(x[i] == self.start[i] for i in self.fixed)
            and all(
                (lo is None or v >= lo) and (hi is None or v <= hi)
                for (lo, hi), v in zip(self.bounds or [], x)
            )
        )

    def reached(self, x, fval):
        if not self.inside(x) or not abs(fval - self.target) <= self.atol:
            return False
        return (
            self.xtol is None
            or np.max(np.abs(np.asarray(x) - self.solution)) <= self.xtol
        )


def nist_cases():
    for name, data in json.loads(nist.FIXTURE.read_text()).items():
        r = nist.residual(name, data)

        def rss(p, r=r):
            v = r(p)
            return float(v @ v)

        for i, start in enumerate(data["starts"], 1):
            step = [0.01 * abs(v) if v else 0.1 for v in start]
            yield Case(
                f"nist/{name}/{i}",
                rss,
                start,
                step,
                data["rss"],
                max(1e-20, data["rss"] * 1e-5),
                residual=r,
                solution=data["solution"],
            )


def basins():
    # Match the four cases in ports/multistart.jl, including a fixed coordinate.
    def well(p):
        x, y, z = p
        return ((x / 2) ** 2 - 1) ** 2 + 0.15 * x + 2.5 * (y - 0.75) ** 2 + (z - 1) ** 2

    def dw(p):
        x, y, z = p
        return np.array([x * ((x / 2) ** 2 - 1) + 0.15, 5 * (y - 0.75), 2 * (z - 1)])

    for label, low in [("well", -2.8), ("blocked_well", 0.2)]:
        roots = np.roots([0.25, 0.0, -1.0, 0.15])
        best = min(
            ([x, 0.75, 0.4] for x in [*roots, low, 2.8] if low <= x <= 2.8), key=well
        )
        yield Case(
            label,
            well,
            [1.9, -0.4, 0.4],
            [0.12, 0.2, 0.1],
            well(best),
            grad=dw,
            bounds=[(low, 2.8), (-1.5, 1.5), (-1.0, 1.0)],
            fixed=(2,),
            solution=best,
        )

    def tilted(p):
        x, y = p
        return (x * x + y - 11) ** 2 + (x + y * y - 7) ** 2 + 0.1 * x + 0.07 * y

    def dt(p):
        x, y = p
        a, b = x * x + y - 11, x + y * y - 7
        return np.array([4 * x * a + 2 * b + 0.1, 2 * a + 4 * y * b + 0.07])

    # The reference is the lowest stationary value on the box. See tests for the polynomial check.
    best = [-3.780451323820528, -3.2843441582266424]
    yield Case(
        "tilted_himmelblau",
        tilted,
        [3.0, 2.0],
        [0.1] * 2,
        tilted(best),
        grad=dt,
        bounds=[(-5.0, 5.0)] * 2,
        solution=best,
    )

    weights = np.array([1.0, 3.0, 0.25, 2.0])

    def rastrigin(p):
        return (
            weights @ (p * p + 10 * (1 - np.cos(2 * np.pi * p)))
            + 0.1 * (p[0] + p[1]) ** 2
        )

    def dr(p):
        g = weights * (2 * p + 20 * np.pi * np.sin(2 * np.pi * p))
        g[:2] += 0.2 * (p[0] + p[1])
        return g

    yield Case(
        "coupled_rastrigin",
        rastrigin,
        [3.1, -3.3, 1.9, -1.7],
        [0.1] * 4,
        grad=dr,
        bounds=[(-5.12, 5.12)] * 4,
        solution=[0.0] * 4,
    )


def families(n, seed):
    rng = np.random.default_rng(seed)
    start = rng.uniform(-2, 2, n).tolist()
    scales = np.geomspace(1e-4, 1e4, n)
    q, _ = np.linalg.qr(rng.standard_normal((n, n)))
    # Condition number 10^6. A zero residual is attainable in exact arithmetic.
    a = np.geomspace(1.0, 1e3, n)[:, None] * q

    def linear(p):
        return a @ p

    yield Case(
        f"rotated/{n}/{seed}",
        lambda p: np.sum(linear(p) ** 2),
        start,
        [0.1] * n,
        grad=lambda p: 2 * a.T @ linear(p),
        residual=linear,
        solution=[0.0] * n,
    )
    yield Case(
        f"units/{n}/{seed}",
        lambda p: np.sum((p / scales - 1) ** 2),
        list(scales * start),
        list(0.1 * scales),
        grad=lambda p: 2 * (p / scales - 1) / scales,
        residual=lambda p: p / scales - 1,
        solution=list(scales),
    )

    def banana(p):
        return np.r_[10 * (p[1:] - p[:-1] ** 2), 1 - p[:-1]]

    def db(p):
        r = p[1:] - p[:-1] ** 2
        g = np.zeros_like(p)
        g[:-1] = -400 * p[:-1] * r + 2 * (p[:-1] - 1)
        g[1:] += 200 * r
        return g

    yield Case(
        f"banana/{n}/{seed}",
        lambda p: np.sum(banana(p) ** 2),
        start,
        [0.1] * n,
        grad=db,
        residual=banana,
        solution=[1.0] * n,
    )
    # Exact constrained MLE for each bin, including at least one empty bin.
    counts = rng.poisson(np.linspace(0, 25, n))
    used = counts > 0

    def poisson(p):
        return np.sum(p) - counts[used] @ np.log(p[used])

    def dp(p):
        g = np.ones_like(p)
        g[used] -= counts[used] / p[used]
        return g

    yield Case(
        f"poisson/{n}/{seed}",
        poisson,
        [5.0] * n,
        [0.5] * n,
        poisson(counts),
        0.002,
        grad=dp,
        bounds=[(0.0, None)] * n,
        up=0.5,
        solution=counts.tolist(),
    )


def small():
    yield Case(
        "control",
        lambda p: (p[0] - 1) ** 2,
        [-1.0],
        [0.1],
        grad=lambda p: 2 * (p - 1),
        solution=[1.0],
    )
    yield Case(
        "lower-bound",
        lambda p: (p[0] + 1) ** 2,
        [1.0],
        [0.1],
        1.0,
        bounds=[(0.0, None)],
        solution=[0.0],
    )
    yield Case(
        "wide-limit",
        lambda p: (p[0] - 1) ** 2,
        [0.0],
        [0.2],
        bounds=[(0.0, 1e9)],
        solution=[1.0],
    )
    yield Case(
        "flat-start",
        lambda p: (p[0] ** 2 - 4) ** 2,
        [0.0],
        [0.01],
        grad=lambda p: 4 * p * (p * p - 4),
    )
    yield Case("cusp", lambda p: abs(p[0] - 0.125), [4.0], [0.5], solution=[0.125])
    yield Case(
        "rounded",
        lambda p: np.float32(1e5 + (p[0] - 1) ** 2),
        [2.0],
        [0.1],
        1e5,
        0.01,
        precision=1e-7,
        solution=[1.0],
        xtol=0.02,
    )
    yield Case(
        "valley",
        lambda p: 100 + p[0] ** 2 + 10 * (p[1] - p[0] ** 2) ** 2,
        [-1.0, -2.0],
        [0.1, 0.1],
        100.0,
        0.002,
        precision=1e-7,
        solution=[0.0, 0.0],
    )
    yield Case(
        "offset",
        lambda p: 1e12 + (p[0] - 1) ** 2 + 5 * (p[1] + 1) ** 2,
        [4.0, -2.0],
        [0.1, 0.1],
        1e12,
        0.002,
        solution=[1.0, -1.0],
        xtol=0.03,
    )
    yield Case(
        "narrow",
        lambda p: ((p[0] - 0.002) / 0.0005) ** 2,
        [0.007],
        [0.002],
        bounds=[(0.0, 0.01)],
        solution=[0.002],
    )
    yield Case(
        "redundant",
        lambda p: (p[0] + p[1] - 1) ** 2,
        [-2.0, 4.0],
        [0.1, 0.1],
        identifiable=False,
    )
    yield Case(
        "zero-amplitude",
        lambda p: np.sum((p[0] * np.exp(-p[1] * np.arange(5)) + 1) ** 2),
        [1.0, 0.5],
        [0.1, 0.1],
        5.0,
        bounds=[(0.0, None), (0.0, 2.0)],
        identifiable=False,
    )
    x = np.arange(20) / 10
    y = 2 * np.exp(-3 * x) + 0.2
    r = lambda p: p[0] * np.exp(-p[1] * x) + p[2] - y
    yield Case(
        "exp-decay",
        lambda p: np.sum(r(p) ** 2),
        [1.0, 0.1, 1.0],
        [0.1] * 3,
        residual=r,
        solution=[2.0, 3.0, 0.2],
    )


def minpack():
    """Zero-residual problems from the double-precision MINPACK test drivers."""

    def least_squares(name, residual, start, solution=None, **kw):
        def objective(x):
            r = residual(x)
            return r @ r

        return Case(
            "minpack/" + name,
            objective,
            start,
            [0.1] * len(start),
            solution=solution,
            residual=residual,
            **kw,
        )

    def singular(x):
        a, b, c, d = x
        return np.array(
            [
                a + 10 * b,
                np.sqrt(5) * (c - d),
                (b - 2 * c) ** 2,
                np.sqrt(10) * (a - d) ** 2,
            ]
        )

    yield least_squares(
        "powell-singular",
        singular,
        [3.0, -1.0, 0.0, 1.0],
        [0.0] * 4,
        identifiable=False,
    )

    def scaled(x):
        return np.array([1e4 * x[0] * x[1] - 1, np.exp(-x).sum() - 1.0001])

    yield least_squares(
        "powell-scaled",
        scaled,
        [0.0, 1.0],
        [1.098159329699817e-5, 9.106146739866525],
        atol=1e-10,
    )

    def double_well(x):
        a, b = x
        return np.array(
            [a - 13 + ((5 - b) * b - 2) * b, a - 29 + ((b + 1) * b - 14) * b]
        )

    yield least_squares("freudenstein-roth", double_well, [0.5, -2.0], [5.0, 4.0])

    def box(x):
        t = np.arange(1, 11) / 10
        return (
            np.exp(-t * x[0])
            - np.exp(-t * x[1])
            + x[2] * (np.exp(-10 * t) - np.exp(-t))
        )

    yield least_squares(
        "box", box, [0.0, 10.0, 20.0], [1.0, 10.0, 1.0], identifiable=False
    )

    def two(x):
        return np.array([1 - x[0], 10 * (x[1] - x[0] ** 2)])

    yield least_squares("rosenbrock", two, [-1.2, 1.0], [1.0, 1.0])

    def almost(x):
        r = x + (x.sum() - len(x) - 1)
        r[-1] = x.prod() - 1
        return r

    def tridiagonal(x):
        r = (3 - 2 * x) * x + 1
        r[1:] -= x[:-1]
        r[:-1] -= 2 * x[1:]
        return r

    def variable(x):
        i = np.arange(1, len(x) + 1)
        t = i @ (x - 1)
        return x - 1 + i * t * (1 + 2 * t * t)

    for n in (3, 10, 20, 100):
        yield least_squares(f"brown/{n}", almost, [0.5] * n, [1.0] * n)
        yield least_squares(f"broyden/{n}", tridiagonal, [-1.0] * n)
        yield least_squares(
            f"variable/{n}", variable, (1 - np.arange(1, n + 1) / n).tolist(), [1.0] * n
        )


def likelihoods():
    # An unbinned Gaussian NLL has a closed-form MLE, even with a nontrivial start.
    y = np.random.default_rng(2026).normal(1, 2, 200)

    def gaussian(p):
        mu, sigma = p
        return 0.5 * np.sum(((y - mu) / sigma) ** 2) + len(y) * np.log(sigma)

    def gradient(p):
        mu, sigma = p
        return np.array(
            [
                np.sum(mu - y) / sigma**2,
                (len(y) - np.sum(((y - mu) / sigma) ** 2)) / sigma,
            ]
        )

    sol = [y.mean(), y.std()]
    yield Case(
        "gaussian",
        gaussian,
        [0.5, 1.5],
        [0.1, 0.1],
        gaussian(sol),
        grad=gradient,
        bounds=[(None, None), (0.1, None)],
        up=0.5,
        solution=sol,
    )

    def rounded(p):
        mu, sigma = p.astype(np.float32)
        d = y.astype(np.float32)
        return 0.5 * np.sum(((d - mu) / sigma) ** 2) + np.float32(len(y)) * np.log(
            sigma
        )

    yield Case(
        "gaussian-f32",
        rounded,
        [0.5, 1.5],
        [0.1, 0.1],
        gaussian(sol),
        0.002,
        bounds=[(None, None), (0.1, None)],
        up=0.5,
        precision=1e-7,
        solution=sol,
    )

    # A two-bin count model with an empty bin and signal at a physical boundary.
    def counts(p):
        signal, background = p
        return signal + 2 * background - 12 * np.log(background)

    yield Case(
        "empty-bin",
        counts,
        [4.0, 3.0],
        [0.2, 0.2],
        counts([0.0, 6.0]),
        0.001,
        grad=lambda p: np.array([1.0, 2 - 12 / p[1]]),
        bounds=[(0.0, None), (0.0, None)],
        up=0.5,
        solution=[0.0, 6.0],
    )


def suite(seeds=(42,)):
    yield from small()
    yield from basins()
    yield from likelihoods()
    yield from minpack()
    for seed in seeds:
        for n in (2, 3, 10, 20, 100):
            yield from families(n, seed)
    yield from nist_cases()
