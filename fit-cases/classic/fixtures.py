"""Standard nonlinear benchmarks with deterministic starts and reference targets."""

import numpy as np
from numpy.polynomial import chebyshev

from cases import Case
from classic.targets import chebyquad_minimum, penalty_minimum, styblinski_minimum

DIMENSIONS = (1, 2, 3, 10, 20, 100)


def _variants(name, f, grad, starts, *, solution=None, **options):
    for label, point in starts:
        start = np.asarray(point, dtype=float)
        step = 0.1 * np.maximum(1, np.abs(start))
        yield Case(
            f"classic/{name}/{len(start)}/{label}",
            f,
            start.tolist(),
            step.tolist(),
            grad=grad,
            solution=list(solution) if solution is not None else None,
            **options,
        )


def _least_squares(name, residual, jacobian_transpose, starts, **options):
    def objective(x):
        r = residual(x)
        return r @ r

    def gradient(x):
        return 2 * jacobian_transpose(x, residual(x))

    return _variants(name, objective, gradient, starts, residual=residual, **options)


def _published(start, extra):
    start = np.asarray(start, dtype=float)
    return (
        ("standard", start),
        ("10x", 10 * start),
        ("perturbed", extra),
    )


def trigonometric(n):
    i = np.arange(1, n + 1)

    def residual(x):
        difference = 2 * np.sin(x / 2) ** 2
        return difference.sum() + i * difference - np.sin(x)

    def jacobian_transpose(x, r):
        sine = np.sin(x)
        return sine * r.sum() + (i * sine - np.cos(x)) * r

    return _least_squares(
        "trigonometric",
        residual,
        jacobian_transpose,
        _published(np.full(n, 1 / n), 0.4 * np.cos(i)),
        solution=[0.0] * n,
        identifiable=False,
    )


def penalty(n):
    root_a = np.sqrt(1e-5)
    i = np.arange(1, n + 1)
    target, solution = penalty_minimum(n)

    def residual(x):
        return np.r_[root_a * (x - 1), x @ x - 0.25]

    def jacobian_transpose(x, r):
        return root_a * r[:-1] + 2 * x * r[-1]

    return _least_squares(
        "penalty-i",
        residual,
        jacobian_transpose,
        _published(i, 0.5 / np.sqrt(n) * (1 + 0.25 * np.cos(i))),
        target=target,
        atol=1e-3 * target,
        solution=solution,
    )


def discrete_boundary(n):
    h = 1 / (n + 1)
    i = np.arange(1, n + 1)
    t = h * i

    def laplacian(x):
        r = 2 * x
        r[1:] -= x[:-1]
        r[:-1] -= x[1:]
        return r

    def residual(x):
        return laplacian(x) + (h**2 / 2) * (x + t + 1) ** 3

    def jacobian_transpose(x, r):
        return laplacian(r) + (1.5 * h**2) * (x + t + 1) ** 2 * r

    return _least_squares(
        "discrete-boundary-value",
        residual,
        jacobian_transpose,
        _published(t * (t - 1), np.where(i % 2, -0.2, 0.2)),
        atol=1e-4 * n * h**4,
    )


def broyden_banded(n):
    i = np.arange(1, n + 1)

    def residual(x):
        neighbor = x * (1 + x)
        r = x * (2 + 5 * x**2) + 1
        for offset in range(1, 6):
            r[offset:] -= neighbor[:-offset]
        r[:-1] -= neighbor[1:]
        return r

    def jacobian_transpose(x, r):
        neighbor = np.zeros_like(r)
        for offset in range(1, 6):
            neighbor[:-offset] += r[offset:]
        neighbor[1:] += r[:-1]
        return (2 + 15 * x**2) * r - (1 + 2 * x) * neighbor

    return _least_squares(
        "broyden-banded",
        residual,
        jacobian_transpose,
        _published(np.full(n, -1.0), -0.5 + 0.6 * np.cos(i)),
    )


def arrowhead(n):
    def objective(x):
        u, v = x[:-1], x[-1]
        return np.sum((u - 1) ** 2 * ((u + 1) ** 2 + 2) + v**2 * (2 * u**2 + v**2))

    def gradient(x):
        u, v = x[:-1], x[-1]
        square = u**2 + v**2
        return np.r_[4 * (u * square - 1), 4 * v * square.sum()]

    return _variants(
        "arwhead",
        objective,
        gradient,
        _published(np.ones(n), 1.5 * np.cos(np.arange(1, n + 1))),
        solution=np.r_[np.ones(n - 1), 0.0],
    )


def griewank(n):
    i = np.arange(1, n + 1)
    scale = np.sqrt(i)

    def objective(x):
        return x @ x / 4000 + (1 - np.cos(x / scale).prod())

    def gradient(x):
        phase = x / scale
        cosine = np.cos(phase)
        prefix = np.r_[1, np.cumprod(cosine[:-1])]
        suffix = np.r_[np.cumprod(cosine[:0:-1])[::-1], 1]
        return x / 2000 + np.sin(phase) / scale * prefix * suffix

    starts = (
        ("near", 0.1 * scale * np.cos(i)),
        ("periodic", 2 * np.pi * scale),
        ("wide", 20 * np.cos(i)),
    )
    return _variants("griewank", objective, gradient, starts, solution=[0.0] * n)


def styblinski_tang(n):
    target, solution = styblinski_minimum(n)
    i = np.arange(1, n + 1)

    def objective(x):
        return np.sum(x**4 - 16 * x**2 + 5 * x) / 2

    def gradient(x):
        return 2 * x**3 - 16 * x + 2.5

    starts = (
        ("left", -1.0 + 0.25 * np.cos(i)),
        ("right", 1.8 + 0.25 * np.cos(i)),
        ("mixed", np.where(i % 2, 1.2, -1.2) + 0.2 * np.sin(i)),
    )
    return _variants(
        "styblinski-tang", objective, gradient, starts, target=target, solution=solution
    )


def beale():
    observed = np.array([1.5, 2.25, 2.625])
    k = np.arange(1, 4)

    def residual(x):
        a, b = x
        return observed + a * (b**k - 1)

    def jacobian_transpose(x, r):
        a, b = x
        return np.array([r @ (b**k - 1), a * (r @ (k * b ** (k - 1)))])

    return _least_squares(
        "beale",
        residual,
        jacobian_transpose,
        _published([1, 1], [0.35, -0.4]),
        solution=[3.0, 0.5],
    )


def brown_badly_scaled():
    def residual(x):
        a, b = x
        return np.array([a - 1e6, b - 2e-6, a * b - 2])

    def jacobian_transpose(x, r):
        a, b = x
        return r[:2] + np.array([b, a]) * r[2]

    return _least_squares(
        "brown-badly-scaled",
        residual,
        jacobian_transpose,
        _published([1, 1], [8e5, 1.5e-6]),
        solution=[1e6, 2e-6],
    )


def helical_valley():
    def residual(p):
        x, y, z = p
        theta = (np.arctan2(-x, y) + np.pi / 2) / (2 * np.pi)
        return np.array([10 * (z - 10 * theta), 10 * (np.hypot(x, y) - 1), z])

    def jacobian_transpose(p, r):
        x, y, _ = p
        if x == 0 and y <= 0:
            return np.full(3, np.nan)
        radius = np.hypot(x, y)
        angular = (100 / (2 * np.pi)) * r[0] / radius**2
        radial = 10 * r[1] / radius
        return np.array(
            [angular * y + radial * x, -angular * x + radial * y, 10 * r[0] + r[2]]
        )

    return _least_squares(
        "helical-valley",
        residual,
        jacobian_transpose,
        _published([-1, 0, 0], [0.2, -1.7, -1.0]),
        solution=[1.0, 0.0, 0.0],
    )


def chebyquad(n):
    degree = max(2, n)
    integral = np.zeros(degree)
    integral[1::2] = 1 / (1 - np.arange(2, degree + 1, 2) ** 2)
    target, solution = chebyquad_minimum(n)

    def residual(x):
        values = chebyshev.chebvander(2 * x - 1, degree)
        return values[:, 1:].mean(axis=0) - integral

    def jacobian_transpose(x, r):
        derivative = chebyshev.chebder(np.r_[0, r])
        return (2 / n) * chebyshev.chebval(2 * x - 1, derivative)

    return _least_squares(
        "chebyquad",
        residual,
        jacobian_transpose,
        _published(np.arange(1, n + 1) / (n + 1), np.full(n, 0.45)),
        target=target,
        solution=solution,
        identifiable=False,
    )


def suite():
    """Yield fresh cases over all six dimensions and the documented starts."""
    for n in DIMENSIONS:
        for family in (
            trigonometric,
            penalty,
            discrete_boundary,
            broyden_banded,
            griewank,
            styblinski_tang,
        ):
            yield from family(n)
        if n >= 2:
            yield from arrowhead(n)
        if n <= 3:
            yield from chebyquad(n)
    yield from beale()
    yield from brown_badly_scaled()
    yield from helical_valley()
