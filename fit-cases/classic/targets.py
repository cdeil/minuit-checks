"""Reference values from elementary reductions, independent of fit callbacks."""

import math


def _increasing_zero(f, left, right):
    for _ in range(55):
        middle = (left + right) / 2
        if f(middle) < 0:
            left = middle
        else:
            right = middle
    return (left + right) / 2


def penalty_minimum(n):
    a = 1e-5
    t = _increasing_zero(
        lambda t: 2 * n * t**3 + (a - 0.5) * t - a,
        0.5 / math.sqrt(n),
        1.0,
    )
    return (n * a * (t - 1) ** 2 + (n * t**2 - 0.25) ** 2, [t] * n)


def styblinski_minimum(n):
    t = _increasing_zero(lambda t: 4 * t**3 - 32 * t + 5, -3.0, -2.0)
    # Eliminate the quartic term using the stationary equation.
    return (n * (-4 * t**2 + 15 * t / 8), [t] * n)


def chebyquad_minimum(n):
    if n == 1:
        return (13 / 48, [(1 - math.sqrt(5 / 24)) / 2])
    if n == 2:
        z = math.sqrt(1 / 3)
        return (0.0, [(1 - z) / 2, (1 + z) / 2])
    z = math.sqrt(1 / 2)
    return (0.0, [(1 - z) / 2, 0.5, (1 + z) / 2])
