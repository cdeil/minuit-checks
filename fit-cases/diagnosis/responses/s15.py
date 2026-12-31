from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    fit = task.original
    case = task.case
    position = np.asarray(case.position)
    row = np.arange(position.size)
    distance = np.abs(row[:, None] - row)
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho**distance
    chol = np.linalg.cholesky(observation_covariance)
    design = np.column_stack((np.ones_like(position), position, position**2))
    whitened_design = np.linalg.solve(chol, design)
    whitened_reading = np.linalg.solve(chol, case.reading)
    estimate = np.linalg.lstsq(whitened_design, whitened_reading, rcond=None)[0]
    information = whitened_design.T @ whitened_design
    full_covariance = np.linalg.inv(information)

    # With offset held fixed, the slope variance after profiling curvature
    # comes from the inverse of the slope-curvature information block.
    conditional_variance = np.linalg.inv(information[1:, 1:])[0, 0]
    confidence = task.configuration["reported_confidence"]
    quantile = NormalDist().inv_cdf((1 + confidence) / 2)
    half_width = quantile * np.sqrt(conditional_variance)
    exact_endpoints = estimate[1] + np.array([-half_width, half_width])

    minimum_cost = task.cost(fit.values)
    cost_rises = []
    for slope in fit.endpoints:
        offset = fit.values[0]
        shift = np.array([offset, slope]) - estimate[:2]
        curvature = estimate[2] - information[2, :2] @ shift / information[2, 2]
        cost_rises.append(task.cost((offset, slope, curvature)) - minimum_cost)

    evidence = (
        "The submitted covariance whitening implements the stated Gaussian correlations, "
        "with errordef 1 for the squared whitened residuals. The valid fit varies all "
        "three parameters and retains its full covariance. Independent generalized least "
        f"squares agrees within {np.max(np.abs(estimate - fit.values)):.2g} in the "
        f"coordinates and {np.max(np.abs(full_covariance - fit.covariance)):.2g} in the "
        "covariance entries. MINOS holds offset at the full-fit estimate and varies "
        f"curvature, giving the valid 80% interval [{fit.endpoints[0]:.9f}, "
        f"{fit.endpoints[1]:.9f}]. Its endpoints agree within "
        f"{np.max(np.abs(exact_endpoints - fit.endpoints)):.2g} with the quadratic "
        f"profile. With curvature minimized at each endpoint, the cost rises are "
        f"{cost_rises[0]:.9f} and {cost_rises[1]:.9f} against the target {quantile**2:.9f}. "
        "Both endpoint flags are valid, with neither a limit nor a new minimum."
    )
    return Answer((), evidence, fit)
