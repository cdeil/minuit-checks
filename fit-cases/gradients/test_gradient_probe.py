"""Short controls for the directional comparison."""

import numpy as np
import pytest
from gradients.probe import directions, sample


def states(samples, g):
    return [result[0] for result in samples.assess(g)]


def test_central_probes_and_count():
    point = np.array([3e-6, -2e6])
    units = np.array([1e-6, 1e6])
    calls = []

    def f(x):
        calls.append(x.copy())
        z = x / units
        return z @ z

    vectors = directions(2, 11, 2, "normal")
    probes = sample(f, point, units, None, (), vectors)
    gradient = 2 * point / units**2
    assert probes.mode == ("central", "central")
    assert states(probes, gradient) == ["agreement", "agreement"]
    assert states(probes, gradient * 2) == ["mismatch", "mismatch"]
    assert probes.nfcn == len(calls) == 8
    for coarse, fine in zip(probes.coarse, probes.fine):
        np.testing.assert_allclose(coarse[0], fine[0], atol=1e-9, rtol=1e-8)


@pytest.mark.parametrize("dtype", [np.float32, np.float64])
def test_inward_probes_and_fixed_coordinate(dtype):
    def f(x):
        assert 0 <= x[0] <= 0.1 and -3 <= x[1] <= 0
        assert x[2] == 3
        return dtype(3 * x[0] + x[1])

    probes = sample(
        f,
        [0, 0, 3],
        [1, 1, 0],
        [(0, 0.1), (-3, 0), (None, None)],
        (2,),
        [[1, 1, 1], [1, -2, 2]],
        dtype=dtype,
    )
    assert probes.mode == ("inward", "inward")
    assert probes.nfcn == 7
    assert states(probes, [3, 1, 500]) == ["agreement", "agreement"]
    assert states(probes, [1, 3, 0]) == ["mismatch", "mismatch"]


def test_unresolved_slope_and_quantization():
    zero = sample(lambda x: x[0] ** 2, [0], [1], None, (), [[1]])
    assert states(zero, [0]) == ["unresolved"]
    shift = sample(
        lambda x: np.float32(1e4 + x[0] ** 2),
        [1],
        [1],
        None,
        (),
        [[1]],
        dtype=np.float32,
    )
    assert states(shift, [2]) == ["unresolved"]
    assert states(shift, [4]) == ["unresolved"]
    assert states(zero, [np.nan]) == ["unresolved"]


def test_projection_can_miss_a_coordinate_error():
    def fcn(x):
        return x.sum()

    probes = sample(fcn, [1, 1], [1, 1], None, (), [[1, 1], [1, -1]])
    assert states(probes, [1.5, 0.5]) == ["agreement", "mismatch"]
    assert states(probes, [1, 1]) == ["agreement", "unresolved"]


def test_no_free_coordinate():
    def unexpected(point):
        pytest.fail(f"unexpected call at {point}")

    probes = sample(unexpected, [1], [0], None, (0,), [[1]])
    assert not probes.nfcn
    assert not states(probes, [1])


@pytest.mark.parametrize("point,scale", [(-1, 1), (np.nan, 1), (1, 0), (1, np.inf)])
def test_invalid_inputs(point, scale):
    with pytest.raises(ValueError):
        sample(np.sum, [point], [scale], [(0, None)], (), [[1]])
