"""Verify gradient, boundary and target mathematics without running fits."""

from collections import Counter

import numpy as np
import pytest
from numpy.testing import assert_allclose

from bounded.fixtures import suite

CASES = {case.name: case for case in suite()}


def test_suite_coverage():
    assert len(CASES) == len(suite()) == 69
    dimensions = Counter()
    kinds = set()
    exact_limit_starts = 0
    for name, case in CASES.items():
        prefix, _, dimension, label = name.split("/")
        assert prefix == "bounded" and label
        dimensions[int(dimension)] += 1
        assert (
            len(case.bounds) == len(case.solution) == len(case.start) == int(dimension)
        )
        kinds.update((lo is not None, hi is not None) for lo, hi in case.bounds)
        exact_limit_starts += any(
            value in bounds for value, bounds in zip(case.start, case.bounds)
        )
    assert dimensions == {1: 9, 2: 18, 3: 27, 10: 5, 20: 5, 100: 5}
    assert len({name.split("/")[1] for name in CASES}) == 7
    assert kinds == {(False, False), (True, False), (False, True), (True, True)}
    assert exact_limit_starts >= 20


@pytest.mark.parametrize("name", CASES)
def test_targets_and_first_order_conditions(name):
    case = CASES[name]
    assert case.inside(case.start) and np.isfinite(case.f(case.start))
    assert len(case.step) == len(case.start) and np.all(np.asarray(case.step) > 0)
    reference = np.asarray(case.solution)
    assert case.reached(reference, case.f(reference))
    assert_allclose(case.f(reference), case.target, rtol=5e-14, atol=3e-13)

    active_lower, active_upper = [], []
    for coordinate, (low, high) in zip(reference, case.bounds):
        active_lower.append(
            low is not None and np.isclose(coordinate, low, atol=1e-14, rtol=1e-14)
        )
        active_upper.append(
            high is not None and np.isclose(coordinate, high, atol=1e-14, rtol=1e-14)
        )
    gradient = case.grad(reference)
    assert np.all(gradient[active_lower] > 0.0)
    assert np.all(gradient[active_upper] < 0.0)
    assert_allclose(
        gradient[~(np.array(active_lower) | np.array(active_upper))], 0.0, atol=2e-12
    )

    if case.residual is not None:
        for point in (case.start, reference):
            diff = case.residual(point)
            assert_allclose(diff @ diff, case.f(point))


@pytest.mark.parametrize("name", CASES)
def test_gradients_in_external_coordinates(name):
    case = CASES[name]
    start, solution = np.asarray(case.start), np.asarray(case.solution)
    point = 0.57 * start + 0.43 * solution
    scale = np.maximum.reduce((np.abs(start), np.abs(solution), np.asarray(case.step)))
    step = 5e-6 * scale
    for i, (low, high) in enumerate(case.bounds):
        if low is not None:
            point[i] = max(point[i], low + 8 * step[i])
        if high is not None:
            point[i] = min(point[i], high - 8 * step[i])
    diffs = []
    for i, shift in enumerate(np.diag(step)):
        assert case.inside(point - 2 * shift) and case.inside(point + 2 * shift)
        near = case.f(point + shift) - case.f(point - shift)
        far = case.f(point + 2 * shift) - case.f(point - 2 * shift)
        diffs.append((8 * near - far) / (12 * step[i]) * scale[i])
    assert_allclose(case.grad(point) * scale, diffs, rtol=7e-7, atol=3e-7)


def test_replicated_attenuation_clips_in_both_directions():
    path = np.linspace(0.2, 2.1, 9)
    noise = 0.012 * np.sin(np.arange(1, len(path) + 1))
    for variant, truth, expected in (("floor", 0.14, 0.35), ("ceiling", 1.7, 0.95)):
        case = CASES[f"bounded/attenuation/1/{variant}-standard"]
        assert_allclose(case.solution, [expected])
        probe = [0.6]
        discrepancy = np.exp(-path * probe[0]) - np.exp(-path * truth)
        assert_allclose(case.f(probe), 2 * (noise @ noise + discrepancy @ discrepancy))
        assert case.f(probe) > case.target


def _integrated_line_error(amplitude, position):
    width = 0.65
    centers = np.array([-1.6, 1.6, position])
    heights = np.array([0.85, 1.24, -amplitude])
    knots = np.sort((centers[:, None] + [-width, 0, width]).ravel())

    def integrand(x):
        triangles = np.maximum(1 - np.abs((x[:, None] - centers) / width), 0)
        return (triangles @ heights) ** 2

    # Between consecutive knots, the squared trace is quadratic.
    left, right = knots[:-1], knots[1:]
    return (
        (right - left)
        @ (integrand(left) + 4 * integrand((left + right) / 2) + integrand(right))
        / 6
    )


def test_line_registration_integral_and_competing_minima():
    ordinary = CASES["bounded/line-blend/2/ordinary-faint-line"]
    clipped = CASES["bounded/line-blend/2/clipped-strong-line"]
    truncated = CASES["bounded/line-blend/2/truncated-strong-line"]
    for case in (ordinary, clipped, truncated):
        for point in (case.start, case.solution):
            assert_allclose(case.f(point), _integrated_line_error(*point), atol=2e-15)
    for point in ([0.7, -2.05], [0.33, 0.04], [1.01, 0.85], [0.92, 1.22], [0.12, 2.4]):
        assert_allclose(ordinary.f(point), _integrated_line_error(*point), atol=2e-15)

    faint = np.array([0.85, -1.6])
    faint_value = ordinary.f(faint)
    assert ordinary.target < faint_value
    assert_allclose(ordinary.grad(faint), [0, 0], atol=1e-14)
    for perturbation in ([0.01, 0], [-0.01, 0], [0, 0.01], [0, -0.01]):
        assert ordinary.f(faint + perturbation) > faint_value
    assert_allclose(clipped.solution, [0.95, 1.46])
    assert_allclose(truncated.solution, faint)


def test_polarimetry_accepts_both_physical_angle_representations():
    case = CASES["bounded/polarimetry/3/wrapped-far"]
    mean, amplitude, phase = case.solution
    equivalent = [mean, amplitude, phase - np.pi]
    assert not case.identifiable
    assert case.reached(equivalent, case.f(equivalent))


@pytest.mark.parametrize("size", [10, 20, 100])
def test_response_bank_quadratic_gap_in_response_coordinates(size):
    units = np.geomspace(0.2, 5.0, size)
    for variant in ("ordinary", "limited"):
        case = CASES[f"bounded/response-bank/{size}/{variant}-edge"]
        response_change = 0.5 * (
            np.tanh(case.start / units) - np.tanh(case.solution / units)
        )
        delta = np.r_[response_change, (response_change[:-1] + response_change[1:]) / 2]
        residual = case.residual(case.solution)
        assert_allclose(case.residual(case.start) - residual, delta, atol=2e-15)
        cross = 2 * residual @ delta
        assert_allclose(case.f(case.start) - case.target, delta @ delta + cross)
        if variant == "limited":
            assert cross > 0
        else:
            assert_allclose(cross, 0.0, atol=2e-15)
