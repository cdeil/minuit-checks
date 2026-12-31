from statistics import NormalDist

import numpy as np
from iminuit import Minuit

from challenge import Answer


def solve(task):
    case = task.case
    original = task.original
    position = np.asarray(case.position)
    sigma = np.asarray(case.sigma)
    rows = np.arange(position.size)
    observation_covariance = np.outer(sigma, sigma) * case.rho ** np.abs(
        rows[:, None] - rows
    )
    cholesky = np.linalg.cholesky(observation_covariance)
    curvature = task.configuration["start"][task.configuration["fixed"][0]]
    design = np.column_stack((np.ones_like(position), position))
    design_white = np.linalg.solve(cholesky, design)
    reading_white = np.linalg.solve(cholesky, case.reading - curvature * position**2)
    coefficients = np.linalg.lstsq(design_white, reading_white, rcond=None)[0]
    expected_values = (*coefficients, curvature)
    free_covariance = np.linalg.inv(design_white.T @ design_white)
    expected_covariance = np.zeros((3, 3))
    expected_covariance[:2, :2] = free_covariance

    fit = task.run(errordef=Minuit.LIKELIHOOD)
    np.testing.assert_allclose(fit.values, expected_values, rtol=0, atol=1e-8)
    np.testing.assert_allclose(fit.covariance, expected_covariance, rtol=1e-5)
    np.testing.assert_allclose(original.covariance, 2 * expected_covariance, rtol=1e-5)
    assert fit.valid and fit.accurate and fit.interval_flags == (
        True, True, False, False, False, False
    )

    confidence = task.configuration["reported_confidence"]
    quantile = NormalDist().inv_cdf((1 + confidence) / 2)
    half_width = quantile * np.sqrt(free_covariance[1, 1])
    np.testing.assert_allclose(
        fit.endpoints, coefficients[1] + np.array([-half_width, half_width]), atol=1e-7
    )
    minimum = task.cost(expected_values)
    np.testing.assert_allclose(fit.objective, minimum, rtol=0, atol=1e-10)

    def profile_rises(endpoints):
        offset_per_slope = free_covariance[0, 1] / free_covariance[1, 1]
        return tuple(
            task.cost((coefficients[0] + offset_per_slope * (slope - coefficients[1]),
                       slope, curvature)) - minimum
            for slope in endpoints
        )

    target_rise = Minuit.LIKELIHOOD * quantile**2
    original_rises = profile_rises(original.endpoints)
    corrected_rises = profile_rises(fit.endpoints)
    np.testing.assert_allclose(original_rises, 2 * target_rise, atol=1e-6)
    np.testing.assert_allclose(corrected_rises, target_rise, atol=1e-6)

    return Answer(
        ("error_scale",),
        f"The Gaussian objective is half the whitened residual sum of squares. "
        f"The submitted errordef=1 doubled the covariance and gave profiled "
        f"cost rises of {original_rises[0]:.6f} and {original_rises[1]:.6f}. "
        f"With errordef=0.5, the fitted coordinates and covariance agree with "
        f"generalized least squares at the fixed curvature. Both 90% MINOS "
        f"endpoints are valid, and analytically refitting the offset gives "
        f"cost rises of {corrected_rises[0]:.6f} and {corrected_rises[1]:.6f}. "
        f"The one-parameter target is {target_rise:.6f}.",
        fit,
    )
