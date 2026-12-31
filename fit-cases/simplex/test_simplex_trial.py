import numpy as np
import pytest
from simplex_trial import DIMENSIONS, Quadratic, axis_steps, draw, fit


def witness(up=1):
    return Quadratic(np.full(2, 3.0), np.ones(2), np.zeros(2), up=up)


@pytest.mark.parametrize("size", DIMENSIONS)
@pytest.mark.parametrize("trial", [0, 1])
def test_exact_minimum_and_gradient(size, trial):
    q = draw(size, trial, decades=6)
    assert q.objective(q.center) == q.gap(q.center) == 0
    np.testing.assert_array_equal(q.gradient(q.center), np.zeros(size))

    assert q.objective(q.start) / q.up == pytest.approx(q.gap(q.start), rel=1e-13)
    direction = q.width * np.cos(np.arange(size))
    h = 1e-5
    finite_difference = (
        q.objective(q.start + h * direction) - q.objective(q.start - h * direction)
    ) / (2 * h)
    assert q.gradient(q.start) @ direction == pytest.approx(finite_difference, abs=1e-7)
    normalized_grad = q.width * q.gradient(q.start) / q.up
    assert (
        q.gap(q.start)
        <= (normalized_grad @ normalized_grad) / (4 * (1 - 2 * q.rho)) + 1e-12
    )


def test_small_spread_far_from_minimum():
    q = witness()
    short = fit(q, "simplex", 500)
    assert short["valid"] and short["high"]
    assert short["gap"] > 17
    assert short["stages"][0]["edm_over_up"] < 0.005
    assert not fit(q, "tight", 500)["passed"]
    assert fit(q, "step", 500)["passed"]
    assert fit(q, "step-tight", 500)["passed"]
    for method in ("polish", "polish-grad", "migrad", "migrad-grad"):
        assert fit(q, method, 500)["passed"]


def test_objective_units_affect_simplex():
    q = witness(2**-30)
    scaled = fit(q, "step-tight", 500)
    assert scaled["valid"] and scaled["gap"] == pytest.approx(2)
    assert fit(q, "migrad", 500)["passed"]


def test_probe_work_is_charged():
    q = draw(20, 1, decades=6)
    np.testing.assert_allclose(
        axis_steps(q.start, q.up, q.objective), 0.5 * q.width, rtol=2e-6
    )
    r = fit(witness(), "probe-tight", 200)
    assert r["passed"]
    assert r["setup_nfcn"] == 5
    assert r["nfcn"] == r["stages"][0]["nfcn"] + r["setup_nfcn"]
    assert r["stages"][0]["ncall"] == 200 - r["setup_nfcn"]


def test_native_overrun_and_shared_limit():
    r = fit(witness(), "polish", 8)
    simplex, migrad = r["stages"]
    assert simplex["nfcn"] > simplex["ncall"]
    assert simplex["call_limit"]
    assert migrad["ncall"] == 8 - simplex["nfcn"]
    assert migrad["interrupted"]
    assert r["chosen"] == 0
    assert not r["passed"]
    assert sum(s["nfcn"] for s in r["stages"]) == r["nfcn"] == 8
    assert migrad["native_nfcn"] >= migrad["nfcn"]


def test_analytic_gradient_uses_work():
    r = fit(witness(), "polish-grad", 500)
    simplex, migrad = r["stages"]
    assert r["passed"]
    assert r["chosen"] == 1
    assert r["ngrad"] == migrad["ngrad"] > simplex["ngrad"] == 0
    assert r["nfcn"] + r["ngrad"] <= r["budget"]
