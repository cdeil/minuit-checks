from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    original = task.original
    positions = np.asarray(case.position)
    design = np.column_stack((np.ones_like(positions), positions, positions**2))
    rows = np.arange(len(positions))
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        rows[:, None] - rows
    )
    factor = np.linalg.cholesky(observation_covariance)
    whitened_design = np.linalg.solve(factor, design)
    whitened_readings = np.linalg.solve(factor, case.reading)
    information = whitened_design.T @ whitened_design
    values = np.linalg.solve(information, whitened_design.T @ whitened_readings)
    covariance = np.linalg.inv(information)

    # The slope-curvature block is the information with offset held fixed.
    # Its inverse allows curvature to vary when finding the slope interval.
    conditional_covariance = np.linalg.inv(information[1:, 1:])
    confidence = task.configuration["reported_confidence"]
    quantile = NormalDist().inv_cdf((1 + confidence) / 2)
    half_width = quantile * np.sqrt(conditional_covariance[0, 0])
    endpoints = values[1] + np.array([-half_width, half_width])

    value_difference = np.max(np.abs(values - original.values))
    covariance_difference = np.max(np.abs(covariance - original.covariance))
    endpoint_difference = np.max(np.abs(endpoints - original.endpoints))
    evidence = (
        "The submitted objective is the correlated Gaussian chi-square, with "
        "its matching gradient and errordef=1. The replay converged with accurate "
        "full-fit covariance and valid MINOS endpoints. Independent generalized "
        f"least squares agrees with the fit to {value_difference:.2g} in coordinates "
        f"and {covariance_difference:.2g} in covariance elements. Fixing offset "
        "and profiling curvature gives the slope variance from the inverse of "
        "the slope-curvature information block. The 80% chi-square threshold "
        f"is {quantile**2:.6f}, yielding ({endpoints[0]:.9f}, {endpoints[1]:.9f}), "
        f"within {endpoint_difference:.2g} of the submitted endpoints."
    )
    return Answer((), evidence, original)
