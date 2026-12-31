"""Verify the fixtures with numerical derivatives and independent identities."""

from collections import Counter

import numpy as np
import pytest

from classic.fixtures import DIMENSIONS, suite
from classic.targets import penalty_minimum

CASES = tuple(suite())
CASE_IDS = tuple(case.name for case in CASES)
BY_NAME = {case.name: case for case in CASES}


def test_suite_shape():
    assert len(set(CASE_IDS)) == len(CASES) == 141
    assert Counter(len(case.start) for case in CASES) == {
        1: 21,
        2: 30,
        3: 27,
        10: 21,
        20: 21,
        100: 21,
    }
    assert sum(case.residual is not None for case in CASES) == 90
    assert [case.start for case in suite()] == [case.start for case in CASES]
    starts = [(case.name.rsplit("/", 1)[0], tuple(case.start)) for case in CASES]
    assert len(set(starts)) == len(starts)


@pytest.mark.parametrize("case", CASES, ids=CASE_IDS)
def test_case(case):
    start = np.asarray(case.start)
    assert case.inside(start) and np.all(np.asarray(case.step) > 0)
    assert case.atol > 0
    for x in (start, start + np.linspace(-0.19, 0.13, start.size)):
        value = case.f(x)
        assert np.isfinite(value) and value >= case.target - 1e-10
        if case.residual is not None:
            r = case.residual(x)
            assert r.ndim == 1 and len(r) >= len(x) and np.all(np.isfinite(r))
            np.testing.assert_allclose(value, sum(r * r), rtol=2e-14)

        directions = np.eye(len(x))
        if "/helical-valley/" in case.name:
            h = 1e-5
            expected = [
                (case.f(x + h * d) - case.f(x - h * d)) / (2 * h) for d in directions
            ]
        else:
            h = 1e-25
            expected = [case.f(x + h * 1j * d).imag / h for d in directions]
        np.testing.assert_allclose(case.grad(x), expected, atol=1e-7, rtol=2e-8)

    if case.solution is not None:
        solution = np.asarray(case.solution)
        value = case.f(solution)
        assert case.reached(solution, value)
        np.testing.assert_allclose(value, case.target, atol=2e-11, rtol=1e-12)
        np.testing.assert_allclose(case.grad(solution), 0.0, atol=1e-8)


@pytest.mark.parametrize("n", DIMENSIONS)
def test_discrete_boundary_variational_identity(n):
    h = 1 / (n + 1)
    t = np.arange(1, n + 1) * h
    case = BY_NAME[f"classic/discrete-boundary-value/{n}/standard"]
    point = np.linspace(-0.25, 0.45, n)

    def energy(x):
        diff = np.diff(np.r_[0, x, 0])
        return (diff @ diff) / 2 + h**2 * sum((x + t + 1) ** 4) / 8

    h_derivative = 1e-25
    d_energy = [
        energy(point + h_derivative * 1j * d).imag / h_derivative for d in np.eye(n)
    ]
    np.testing.assert_allclose(case.residual(point), d_energy, atol=1e-14)
    assert case.atol == 1e-4 * n * h**4


@pytest.mark.parametrize("n", DIMENSIONS)
def test_broyden_banded_stencil_and_root_box(n):
    case = BY_NAME[f"classic/broyden-banded/{n}/standard"]
    point = np.linspace(-0.69, 0.13, n)
    expected = []
    for i, x in enumerate(point):
        neighbors = range(max(0, i - 5), min(n, i + 2))
        neighbor_sum = sum(point[j] * (1 + point[j]) for j in neighbors if j != i)
        expected.append(1 + 2 * x + 5 * x**3 - neighbor_sum)
    np.testing.assert_allclose(case.residual(point), expected, atol=1e-14)

    # The worst negative-face value occurs with every neighbor at -1/2.
    # The worst positive-face value occurs with neighbors at either endpoint.
    for i in range(n):
        face = np.full(n, -0.5)
        face[i] = -0.7
        assert case.residual(face)[i] < 0
        face.fill(-0.3)
        assert case.residual(face)[i] > 0


def test_published_penalty_i_value():
    target, _ = penalty_minimum(10)
    assert target == pytest.approx(7.08765e-5, rel=1e-6)


def test_reference_values():
    gaussian_nodes = BY_NAME["classic/chebyquad/2/standard"].solution
    np.testing.assert_allclose(
        [np.mean(np.asarray(gaussian_nodes) ** k) for k in (1, 2, 3)],
        [1 / 2, 1 / 3, 1 / 4],
    )
    chebyquad_1d = BY_NAME["classic/chebyquad/1/standard"]
    alternate = np.array([1.0 - chebyquad_1d.solution[0]])
    assert chebyquad_1d.f(alternate) == pytest.approx(13 / 48)
    styblinski = BY_NAME["classic/styblinski-tang/1/left"]
    assert styblinski.target == pytest.approx(-39.1661657037714)
    helical = BY_NAME["classic/helical-valley/3/standard"]
    start = np.asarray(helical.start)
    np.testing.assert_allclose(helical.residual(start), [-50, 0, 0])
