"""Check the derivatives and the stored reference without MINUIT."""

import mpmath
import numpy as np
import pytest
from scipy.optimize import brentq, minimize_scalar

from cases import onoff, suite
from reference import Profile, load

CASES = {c.name: c for c in suite()}
REF = load()
SMALL = [n for n, c in CASES.items() if c.n <= 3 and c.kind != "none"]
mpmath.mp.dps = 40


def slopes(case, x, scale):
    """Gradient and Hessian times the scale, with 40 digits."""
    n = case.n
    x = np.array([mpmath.mpf(float(v)) for v in x], object)
    e = np.diag([mpmath.mpf(float(s)) * mpmath.mpf(10) ** -9 for s in scale])
    f = case.exact
    h = mpmath.mpf(10) ** -9
    g = [(f(x + e[i]) - f(x - e[i])) / (2 * h) for i in range(n)]
    cross = lambda i, j: (
        (
            f(x + e[i] + e[j])
            - f(x + e[i] - e[j])
            - f(x - e[i] + e[j])
            + f(x - e[i] - e[j])
        )
        / (4 * h * h)
    )
    return (
        np.array([float(v) for v in g]),
        np.array([[float(cross(i, j)) for j in range(n)] for i in range(n)]),
    )


@pytest.mark.parametrize("name", SMALL)
def test_small_case_with_40_digits(name):
    case, ref = CASES[name], REF[name]
    s = np.array(ref["scale"])
    g, h = slopes(case, ref["x"], s)
    free = ref["free"]
    # The value could still drop by about g**2 error definitions.
    assert np.max(np.abs(g[free]), initial=0) < 1e-5 * case.up
    for i in set(range(case.n)) - set(free):
        at_lower = ref["x"][i] == case.limits[i][0]
        assert g[i] > 0 if at_lower else g[i] < 0
    if case.kind == "regular" and free:
        c = 2 * case.up * np.linalg.inv(h[np.ix_(free, free)])
        # `weak` has a condition number of 1e10.
        np.testing.assert_allclose(np.diag(c), 1, rtol=1e-5)


@pytest.mark.parametrize("name", CASES)
def test_gradient(name):
    case = CASES[name]
    r = np.random.default_rng(0)
    unit = np.minimum(REF[name].get("scale", 1.0), 1.0)
    x = np.array(case.start) + 0.05 * unit * r.random(case.n)
    d = r.normal(size=case.n) * unit * 1e-4
    slope = case.grad(x) @ d
    a, b = ((case.exact(x + h * d) - case.exact(x - h * d)) / (2 * h) for h in (1, 0.5))
    np.testing.assert_allclose((4 * b - a) / 3, slope, rtol=1e-5)


@pytest.mark.parametrize("n", [2, 3, 10, 20, 100])
def test_onoff_with_closed_form_backgrounds(n):
    """The stationary background for a given signal solves a quadratic equation."""
    r = np.random.default_rng([2026, n, *b"onoff"])
    b0, w = r.uniform(0.3, 4, n - 1), r.uniform(0.5, 1.5, n - 1)
    on, off = r.poisson(2 * w + b0), r.poisson(2 * b0)
    case, ref = onoff(n), REF[f"onoff/{n}"]

    def profile(s):
        q = 3 * s * w - on - off
        b = (-q + np.sqrt(q * q + 12 * off * s * w)) / 6
        return case.exact(np.r_[s, np.maximum(b, 1e-300)])

    best = minimize_scalar(
        profile, bounds=(1e-9, 30), options={"xatol": 1e-10}, method="bounded"
    )
    (lo, _), (hi, _) = ref["minos"]["0"]
    width = hi - lo
    assert abs(best.x - ref["x"][0]) < 1e-5 * width
    level = best.fun + 0.5
    assert abs(brentq(lambda s: profile(s) - level, best.x, 60) - hi) < 1e-5 * width
    assert abs(brentq(lambda s: profile(s) - level, 1e-9, best.x) - lo) < 1e-5 * width


def test_closed_forms():
    for n in (1, 2, 3, 10, 20, 100):
        for family in ("control", "wide", "offset", "noisy"):
            np.testing.assert_allclose(REF[f"{family}/{n}"]["sigma"], 1, rtol=1e-6)
    for n in (2, 3, 10, 20, 100):
        np.testing.assert_allclose(REF[f"correlated/{n}"]["sigma"], 1, rtol=1e-6)
        # Along the valley a pair moves by ±d at a cost of 2e-6 d**2.
        np.testing.assert_allclose(REF[f"weak/{n}"]["sigma"][0], 5e5**0.5, rtol=1e-4)
        (lo, _), (hi, _) = REF[f"twist/{n}"]["minos"]["1"]
        np.testing.assert_allclose([lo, hi], [-0.1, 5.0005], rtol=1e-6)


@pytest.mark.parametrize("name", [n for n in SMALL if CASES[n].n == 2])
def test_endpoints_rise_by_one(name):
    case, ref = CASES[name], REF[name]
    p = Profile(case, ref)
    for i, ends in ref["minos"].items():
        for value, limit in ends:
            if not limit:
                assert p({int(i): value}) == pytest.approx(1, abs=1e-4)
