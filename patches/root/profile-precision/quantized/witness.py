"""A pair of smooth convex profiles with identical float32 callbacks."""

from ctypes import c_float
from math import log, sqrt

BIN = 2.0**-10
RADIUS = sqrt(BIN / 2)
OFFSET = 8192.5
UP = 0.30


def smooth_hinge(value):
    transition = 0.01
    if value <= 0:
        return 0.0
    if value >= transition:
        return value - transition / 2
    t = value / transition
    return transition * t**3 * (1 - t / 2)


def rise(x, sign, y=0.0):
    square = x * x + y * y
    if square >= RADIUS * RADIUS:
        return square
    z = x / RADIUS
    squared_radius = square / (RADIUS * RADIUS)
    return (
        BIN
        / 2
        * (
            squared_radius
            + smooth_hinge(0.94 + sign * 0.02 * z - 0.999 * squared_radius)
        )
    )


def reference(sign):
    left, right = -RADIUS, RADIUS
    for _ in range(80):
        a = (2 * left + right) / 3
        b = (left + 2 * right) / 3
        if rise(a, sign) < rise(b, sign):
            right = b
        else:
            left = a
    center = (left + right) / 2
    endpoint = sqrt(UP + rise(center, sign))
    return center, -endpoint - center, endpoint - center


def run(sign):
    from iminuit import Minuit, __version__

    def objective(x):
        return c_float(OFFSET + rise(x, sign)).value

    m = Minuit(objective, x=0.4)
    m.errors["x"] = 0.2
    m.errordef = UP
    m.precision = 1e-7
    m.migrad(iterate=1, use_simplex=False)
    m.minos()
    error = m.merrors["x"]
    expected = reference(sign)
    actual = m.values["x"], error.lower, error.upper
    signed_errors = tuple(abs(a / b - 1) for a, b in zip(actual[1:], expected[1:]))
    print(sign, __version__, m.valid, error.lower_valid, error.upper_valid, m.nfcn)
    print(
        "actual", actual, "reference", expected, "relative signed errors", signed_errors
    )
    print("covariance", m.covariance["x", "x"])
    return actual


def run_with_nuisance(sign):
    from iminuit import Minuit, __version__

    def objective(x, y):
        return c_float(OFFSET + rise(x, sign, y)).value

    m = Minuit(objective, x=0.4, y=0.2)
    m.errors = 0.2
    m.errordef = UP
    m.precision = 1e-7
    m.migrad(iterate=1, use_simplex=False)
    m.minos()
    error = m.merrors["x"]
    expected = reference(sign)
    actual = m.values["x"], m.values["y"], error.lower, error.upper
    signed_errors = tuple(abs(a / b - 1) for a, b in zip(actual[2:], expected[1:]))
    fcn_before_contour = m.nfcn
    result = m.mncontour("x", "y", cl=0.68, size=8)
    vertices = tuple(map(tuple, result))
    contour_up = -2 * UP * log(0.32)
    contour_error = max(
        abs((rise(x, sign, y) - rise(expected[0], sign)) / contour_up - 1)
        for x, y in vertices
    )
    print(
        "with nuisance",
        sign,
        __version__,
        m.valid,
        error.lower_valid,
        error.upper_valid,
        fcn_before_contour,
    )
    print(
        "actual", actual, "reference", expected, "relative signed errors", signed_errors
    )
    print(
        "contour",
        len(vertices),
        "points including closure,",
        m.nfcn - fcn_before_contour,
        "calls",
        "worst relative level error",
        contour_error,
    )
    return actual, vertices


if __name__ == "__main__":
    for trial in (run, run_with_nuisance):
        if trial(1) != trial(-1):
            raise ValueError("Identical callbacks gave different estimates")
