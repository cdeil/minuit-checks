"""Check objective definitions, reference points and evaluation accounting."""

from collections import Counter

import numpy as np
from numpy.testing import assert_allclose

from holdout.fixtures import suite
from run import run

CASES = {case.name: case for case in suite()}


def test_starts_and_references():
    assert len(CASES) == len(list(suite())) == 89
    assert {1, 2, 4, 5, 12, 16, 35, 40, 100} <= {len(c.start) for c in CASES.values()}
    assert len(Counter(c.name.split("/")[1] for c in CASES.values())) == 9
    for case in CASES.values():
        start = np.array(case.start)
        step = np.array(case.step)
        solution = np.array(case.solution)
        assert case.inside(start) and np.isfinite(case.f(start)), case.name
        assert step.shape == start.shape and np.all(step > 0), case.name
        assert case.reached(solution, case.f(solution)), case.name
        assert_allclose(
            case.f(solution), case.target, rtol=2e-13, atol=2e-12, err_msg=case.name
        )
        if case.residual is not None:
            for point in (start, solution):
                residual = case.residual(point)
                assert_allclose(residual @ residual, case.f(point), err_msg=case.name)


def test_analytic_gradients_in_external_units():
    for case in CASES.values():
        if case.grad is None:
            continue
        start = np.array(case.start)
        solution = np.array(case.solution)
        point = 0.63 * start + 0.37 * solution
        scale = np.maximum(np.abs(start), np.abs(solution))
        scale[scale == 0] = np.asarray(case.step)[scale == 0]
        steps = scale * 1e-5
        # Move the one tester point used for a zero boundary gradient into the domain.
        for i, (low, high) in enumerate(case.bounds or []):
            if low is not None and point[i] - steps[i] <= low:
                point[i] = low + 10 * steps[i]
            if high is not None and point[i] + steps[i] >= high:
                point[i] = high - 10 * steps[i]
        diffs = np.array(
            [
                (
                    8 * (case.f(point + h) - case.f(point - h))
                    - (case.f(point + 2 * h) - case.f(point - 2 * h))
                )
                / 12
                for h in np.diag(steps)
            ]
        )
        assert_allclose(
            case.grad(point) * scale,
            diffs / 1e-5,
            rtol=1e-6,
            atol=2e-7,
            err_msg=case.name,
        )


def test_replicated_noise_gives_decomposition_at_other_points():
    for key in (
        "oscillation/16/far",
        "double-decay/8/edge",
        "dose-response/11/saturated",
    ):
        case = CASES["holdout/" + key]
        at_solution = case.residual(np.array(case.solution)).reshape(2, -1)
        assert_allclose(at_solution[0], -at_solution[1], atol=2e-15)
        at_start = case.residual(np.array(case.start)).reshape(2, -1)
        discrepancy = at_start.mean(axis=0)
        assert_allclose(at_start - discrepancy, at_solution, atol=2e-15)
        assert_allclose(
            case.f(np.array(case.start)), case.target + 2 * discrepancy @ discrepancy
        )


def test_equal_optima_are_accepted():
    oscillation = CASES["holdout/oscillation/23/alias"]
    offset, cosine, sine, frequency = oscillation.solution
    alias = [offset, cosine, -sine, 1 - frequency]
    assert oscillation.reached(alias, oscillation.f(alias))

    decay = CASES["holdout/double-decay/14/reversed"]
    a, b, slow, fast = decay.solution
    other_order = [b, a, fast, slow]
    assert decay.reached(other_order, decay.f(other_order))


def test_active_constraints_and_numeric_resolution():
    case = CASES["holdout/coupled-channels/6-0/wall"]
    assert case.inside([6.0, -6.001]) and not np.isfinite(case.f([6.0, -6.001]))
    assert case.reached([6.0, -6.0], case.f([6.0, -6.0]))

    case = CASES["holdout/binomial-power/pooled/near"]
    # The boundary gives both groups the same fitted rate, 5/14.
    assert_allclose(case.solution, [np.log(5 / 9), 0])
    assert case.f([case.solution[0], 0.5]) > case.target

    case = CASES["holdout/survival/none/typical"]
    assert case.solution == [0]
    assert case.f([1.0]) > case.target

    case = CASES["holdout/resolution/f32-18/offset"]
    wrong = np.array([0.85, 0.85**2])
    assert case.f(wrong) == case.target and not case.reached(wrong, case.f(wrong))


def test_callback_accounting():
    case = CASES["holdout/binomial-power/strong/near"]
    for method in ("once", "default", "gradient"):
        row = run(case, method, budget=1500)
        assert row["success"]
        assert row["nfcn"] == row["attempts"][0]["native_nfcn"]
        assert row["ngrad"] == row["attempts"][0]["native_ngrad"]
        assert (row["ngrad"] > 0) == (method == "gradient")
        assert row["nfcn"] + row["ngrad"] <= 1500
        assert row["validation_calls"] == 1
    row = run(case, "default", budget=3)
    assert row["exhausted"] and row["nfcn"] == 3
