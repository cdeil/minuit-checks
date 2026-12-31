"""Diagnose the interval with an independent generalized least-squares check."""

from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    curvature = config["start"][2]
    position = np.asarray(case.position)
    design = np.column_stack((np.ones_like(position), position))
    adjusted_reading = np.asarray(case.reading) - curvature * position**2
    order = np.arange(len(position))
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        order[:, None] - order
    )
    chol = np.linalg.cholesky(observation_covariance)
    whitened_design = np.linalg.solve(chol, design)
    whitened_reading = np.linalg.solve(chol, adjusted_reading)
    information = whitened_design.T @ whitened_design
    exact_values = np.linalg.lstsq(whitened_design, whitened_reading, rcond=None)[0]
    exact_covariance = np.linalg.inv(information)
    residual = whitened_design @ exact_values - whitened_reading
    exact_objective = 0.5 * (residual @ residual)

    z = NormalDist().inv_cdf((1 + config["reported_confidence"]) / 2)
    target = 0.5 * z**2
    exact_endpoints = exact_values[1] + np.array([-z, z]) * np.sqrt(exact_covariance[1, 1])
    frozen_rise = 0.5 * (np.asarray(task.original.endpoints) - exact_values[1]) ** 2
    frozen_rise /= exact_covariance[1, 1]

    fit = task.run(freeze=())
    endpoint_rises = []
    for slope in fit.endpoints:
        offset = exact_values[0] - information[0, 1] / information[0, 0] * (
            slope - exact_values[1]
        )
        endpoint_rises.append(task.cost((offset, slope, curvature)) - exact_objective)

    value_error = np.max(np.abs(np.asarray(fit.values[:2]) - exact_values))
    covariance_error = np.max(np.abs(np.asarray(fit.covariance)[:2, :2] - exact_covariance))
    endpoint_error = np.max(np.abs(np.asarray(fit.endpoints) - exact_endpoints))
    evidence = (
        "The submitted interval freezes offset at the joint minimum. Its endpoints "
        f"{task.original.endpoints[0]:.6f} and {task.original.endpoints[1]:.6f} "
        f"have profiled NLL rises {frozen_rise[0]:.6f} and {frozen_rise[1]:.6f}, "
        f"below the 90% target {target:.6f}. The correlated Gaussian NLL uses "
        "the correct errordef of 0.5. Releasing offset for MINOS gives endpoints "
        f"{fit.endpoints[0]:.6f} and {fit.endpoints[1]:.6f}, with NLL rises "
        f"{endpoint_rises[0]:.6f} and {endpoint_rises[1]:.6f} at the analytic "
        "conditional offset minima. Generalized least squares agrees with the fit "
        f"to {value_error:.2g} in free coordinates, {covariance_error:.2g} in covariance "
        f"and {endpoint_error:.2g} in endpoints. Curvature is fixed at {curvature:g}. "
        f"MINOS endpoint flags are {fit.interval_flags}."
    )
    return Answer(("nuisance",), evidence, fit)
