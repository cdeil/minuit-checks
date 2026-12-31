from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    fit = task.original
    case = task.case
    position = np.asarray(case.position)
    indices = np.arange(position.size)
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        indices[:, None] - indices[None, :]
    )
    factor = np.linalg.cholesky(observation_covariance)
    design = np.column_stack((np.ones_like(position), position, position**2))
    whitened_design = np.linalg.solve(factor, design)
    whitened_readings = np.linalg.solve(factor, case.reading)
    curvature = task.configuration["start"][2]
    free_design = whitened_design[:, :2]
    free_readings = whitened_readings - curvature * whitened_design[:, 2]
    free_values = np.linalg.lstsq(free_design, free_readings, rcond=None)[0]
    information = free_design.T @ free_design
    covariance = np.zeros((3, 3))
    covariance[:2, :2] = np.linalg.inv(information)
    exact_values = (*free_values, curvature)
    residual = free_design @ free_values - free_readings
    minimum = residual @ residual / 2

    confidence = 0.90
    quantile = NormalDist().inv_cdf((1 + confidence) / 2)
    target_rise = quantile**2 / 2
    half_width = quantile * np.sqrt(covariance[1, 1])
    exact_endpoints = free_values[1] + np.array([-half_width, half_width])

    if (
        not fit.valid
        or not fit.accurate
        or fit.reached_call_limit
        or fit.forced_covariance
        or fit.above_max_edm
        or fit.covariance is None
        or fit.endpoints is None
        or fit.interval_flags != (True, True, False, False, False, False)
    ):
        return Answer(("unresolved",), "The submitted fit or MINOS status needs investigation.", fit)

    start = np.asarray(task.configuration["start"])
    exact_gradient = whitened_design.T @ (whitened_design @ start - whitened_readings)
    gradient_error = np.max(np.abs(task.gradient(start) - exact_gradient))
    replay_minimum = task.cost(fit.values)
    rises = []
    for slope in fit.endpoints:
        offset = free_values[0] - information[0, 1] / information[0, 0] * (slope - free_values[1])
        rises.append(task.cost((offset, slope, curvature)) - replay_minimum)

    checks = (
        np.max(np.abs(np.asarray(fit.values) - exact_values)),
        np.max(np.abs(np.asarray(fit.covariance) - covariance)),
        abs(replay_minimum - minimum),
        np.max(np.abs(np.asarray(fit.endpoints) - exact_endpoints)),
        np.max(np.abs(np.asarray(rises) - target_rise)),
        gradient_error,
    )
    if max(checks) > 1e-7 or fit.values[2] != curvature:
        return Answer(("unresolved",), "The replay disagrees with the independent Gaussian calculation.", fit)

    return Answer(
        (),
        "The submitted workflow is sound and needs no changes. The AR(1) covariance "
        "is used to whiten the residuals, and half the residual sum of squares "
        "uses errordef 0.5. Independent generalized least squares with curvature "
        f"fixed gives agreement within {checks[0]:.1g} in the coordinates and "
        f"{checks[1]:.1g} in the covariance. The submitted gradient agrees with "
        f"the Gaussian score at the start to {gradient_error:.1g}. Both MINOS "
        f"endpoints are valid. Reoptimizing the offset at each endpoint gives "
        f"cost rises {rises[0]:.8f} and {rises[1]:.8f}, matching the 90% "
        f"one-parameter threshold {target_rise:.8f}.",
        fit,
    )
