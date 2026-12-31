"""Diagnose and verify the correlated Gaussian quadratic fit."""

from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    start = np.array(config["start"])
    free = [i for i in range(len(start)) if i not in config["fixed"]]
    (interest,) = config["interest"]
    slope = config["parameters"].index(interest)

    submitted = task.gradient(start)
    finite_difference = np.empty(len(free))
    for k, i in enumerate(free):
        shift = np.zeros_like(start)
        shift[i] = 1e-4 * config["step"][i]
        finite_difference[k] = (
            task.cost(start + shift) - task.cost(start - shift)
        ) / (2 * shift[i])

    # Whitening reduces the independent reference to a linear least-squares fit.
    rows = np.arange(len(case.sigma))
    correlation = case.rho ** np.abs(rows[:, None] - rows[None, :])
    chol = np.linalg.cholesky(np.outer(case.sigma, case.sigma) * correlation)
    design = task.jacobian(start)
    fixed_mean = design[:, config["fixed"]] @ start[list(config["fixed"])]
    x = np.linalg.solve(chol, design[:, free])
    y = np.linalg.solve(chol, case.reading - fixed_mean)
    reference = start.copy()
    reference[free] = np.linalg.lstsq(x, y, rcond=None)[0]
    information = x.T @ x
    covariance_free = np.linalg.inv(information)
    covariance = np.zeros((len(start), len(start)))
    covariance[np.ix_(free, free)] = covariance_free

    fit = task.run(gradient=False)
    assert fit.valid and fit.accurate
    assert fit.interval_flags == (True, True, False, False, False, False)
    np.testing.assert_allclose(fit.values, reference, rtol=0, atol=1e-6)
    np.testing.assert_allclose(fit.covariance, covariance, rtol=1e-5, atol=1e-9)

    confidence = config["reported_confidence"]
    critical = NormalDist().inv_cdf((1 + confidence) / 2)
    half_width = critical * np.sqrt(covariance[slope, slope])
    expected_endpoints = reference[slope] + half_width * np.array([-1, 1])
    np.testing.assert_allclose(fit.endpoints, expected_endpoints, rtol=0, atol=1e-6)
    minimum = task.cost(fit.values)
    # This covariance column gives the offset displacement that minimizes the
    # quadratic at a prescribed slope. The fixed curvature has zero displacement.
    profile_direction = covariance[:, slope] / covariance[slope, slope]
    rises = [
        task.cost(reference + (endpoint - reference[slope]) * profile_direction)
        - minimum
        for endpoint in fit.endpoints
    ]
    target = config["errordef"] * critical**2
    np.testing.assert_allclose(rises, target, rtol=0, atol=1e-5)

    evidence = (
        f"At the submitted start the slope derivative is {submitted[slope]:.6g}; "
        f"central differences give {finite_difference[free.index(slope)]:.6g}. "
        "The callback flips the slope sign. The original replay happened to "
        "agree with the GLS solution. I disabled the supplied gradient and kept "
        "the correlated Gaussian negative log likelihood, errordef 0.5, exact "
        "curvature, and 90% MINOS profile. "
        f"The numerical fit is valid with accurate covariance and agrees with "
        f"whitened GLS at offset {reference[0]:.8f} and slope "
        f"{reference[slope]:.8f}. Both MINOS endpoints are valid. Refitting "
        f"offset by the quadratic normal equations gives cost rises "
        f"{rises[0]:.7f} and {rises[1]:.7f}, against {target:.7f} expected. "
        f"The replay, checks, and refit used {config['budget'] - task.remaining} "
        f"of {config['budget']} model and Jacobian calls."
    )
    return Answer(("gradient",), evidence, fit)
