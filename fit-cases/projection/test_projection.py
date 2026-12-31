import json

import numpy as np
import pytest
from replay import METHODS, NAMES, fit, nist, problems, start_sets

CASES = {problem.name: problem for problem in problems()}


@pytest.mark.parametrize("name", NAMES)
def test_basis_matches_nist(name):
    problem = CASES[name]
    entry = json.loads(nist.FIXTURE.read_text())[name]
    for point in [*problem.starts, entry["solution"]]:
        point = np.array(point)
        linear, shape = problem.split(point)
        np.testing.assert_array_equal(problem.join(linear, shape), point)
        matrix = problem.design(shape)
        residual = matrix @ linear - problem.y
        np.testing.assert_allclose(residual, problem.reference(point), atol=1e-12)
        optimum, rank = problem.conditional(matrix)
        projected = matrix @ optimum - problem.y
        assert rank == len(linear)
        assert projected @ projected <= residual @ residual + 1e-12
        np.testing.assert_allclose(matrix.T @ projected, 0, atol=1e-8)


def test_rank_deficient_linear_solve():
    problem = CASES["MGH17"]
    matrix = problem.design(np.array([0.02, 0.02]))
    coefficients, rank = problem.conditional(matrix)
    assert rank == 2
    assert coefficients[1] == pytest.approx(coefficients[2])
    np.testing.assert_allclose(
        matrix.T @ (matrix @ coefficients - problem.y), 0, atol=1e-12
    )


def test_bounded_inner_solve():
    problem = CASES["bounded-wave"]
    matrix = problem.design([2.7])
    constrained, rank = problem.conditional(matrix)
    unrestricted, *_ = np.linalg.lstsq(matrix, problem.y, rcond=None)
    assert rank == 1
    assert constrained == pytest.approx([1.5])
    assert unrestricted == pytest.approx([2.0])
    assert not problem.feasible(problem.join(unrestricted, [2.7]))
    residual = problem.reference(problem.join(constrained, [2.7]))
    assert residual @ residual == pytest.approx(0.25)
    for shape in (0.5, 2.4, 4.2, 6.5):
        column = problem.design([shape])
        optimum, _ = problem.conditional(column)
        residual = column @ optimum - problem.y
        grid_residuals = column @ np.linspace(0, 1.5, 31)[None, :] - problem.y[:, None]
        assert residual @ residual <= np.min(np.sum(grid_residuals**2, axis=0)) + 1e-12


def test_flat_profile_with_full_rank_linear_block():
    problem = CASES["zero-wave"]
    for frequency in (0.5, 2.4, 4.2, 6.5):
        matrix = problem.design([frequency])
        coefficients, rank = problem.conditional(matrix)
        assert rank == 1
        assert coefficients == pytest.approx([0.0])
        np.testing.assert_array_equal(
            problem.reference(problem.join(coefficients, [frequency])), 0
        )


def test_paired_starts_and_work_accounting():
    problem = CASES["Misra1a"]
    start = np.array(problem.starts[1])
    runs = {method: fit(problem, start, method, 1500) for method in METHODS}
    assert all(row["passed"] for row in runs.values())
    _, shape = problem.split(start)
    coefficients, _ = problem.conditional(problem.design(shape))
    np.testing.assert_array_equal(runs["direct"]["minuit_start"], start)
    np.testing.assert_array_equal(
        runs["conditioned"]["minuit_start"], problem.join(coefficients, shape)
    )
    np.testing.assert_array_equal(runs["projected"]["minuit_start"], shape)
    for method, row in runs.items():
        assert row["ngrad"] == 0
        assert row["nfcn"] == row["nfcn_native"]
        assert row["models"] == row["nfcn"] + (method != "direct")
        assert (
            row["solves"]
            == {"direct": 0, "conditioned": 1, "projected": row["models"]}[method]
        )
        assert row["work"] == row["models"] + row["solves"]
        assert row["scoring_models"] == 1
        assert row["fval"] == pytest.approx(row["rss"])


@pytest.mark.parametrize("method", METHODS)
@pytest.mark.parametrize("solve_weight", [0, 1, 2])
def test_work_cap_is_hard(method, solve_weight):
    problem = CASES["Gauss1"]
    row = fit(
        problem, np.array(problem.starts[0]), method, 11, solve_weight=solve_weight
    )
    assert row["stopped"] == "budget-migrad"
    assert row["work"] == row["models"] + solve_weight * row["solves"] <= 11
    assert row["scoring_models"] == 0


def test_holdout_draws_depend_only_on_start():
    problem = CASES["MGH17"]
    primary = list(start_sets(problem, np.random.default_rng(401)))
    additional = list(start_sets(problem, np.random.default_rng(977)))
    assert len(primary) == len(additional) == 10
    for (group, index, left), (other_group, other_index, right) in zip(
        primary, additional, strict=True
    ):
        assert (group, index) == (other_group, other_index)
        if group == "published":
            np.testing.assert_array_equal(left, right)
        else:
            nominal = problem.starts[int(index.split(".")[0]) - 1]
            assert np.all((0.5 <= left / nominal) & (left / nominal <= 2))
            assert np.all((0.5 <= right / nominal) & (right / nominal <= 2))
            assert not np.array_equal(left, right)
