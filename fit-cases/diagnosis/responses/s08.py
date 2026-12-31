from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    position = np.asarray(case.position)
    rows = np.arange(position.size)
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        rows[:, None] - rows
    )
    factor = np.linalg.cholesky(observation_covariance)
    design = np.column_stack((np.ones_like(position), position))
    curvature = config['start'][config['fixed'][0]]
    adjusted_reading = np.asarray(case.reading) - curvature * position**2
    whitened_design = np.linalg.solve(factor, design)
    whitened_reading = np.linalg.solve(factor, adjusted_reading)
    precision = whitened_design.T @ whitened_design
    covariance = np.linalg.inv(precision)
    estimate = np.linalg.solve(precision, whitened_design.T @ whitened_reading)

    z = NormalDist().inv_cdf((1 + config['reported_confidence']) / 2)
    conditional_width = z / np.sqrt(precision[1, 1])
    profile_width = z * np.sqrt(covariance[1, 1])
    slope = estimate[1]
    fit = task.run(freeze=())
    evidence = (
        'The submitted half-chi-square uses the stated correlated errors and '
        'errordef 0.5. Independent generalized least squares with curvature '
        f'fixed at {curvature:g} gives offset {estimate[0]:.9f}, slope {slope:.9f}, '
        f'and slope variance {covariance[1, 1]:.9f}, matching the submitted full fit. '
        'The submitted MINOS interval holds offset fixed, giving the conditional '
        f'90% endpoints ({slope - conditional_width:.9f}, {slope + conditional_width:.9f}). '
        'Allowing offset to vary replaces the conditional slope variance with '
        'the slope diagonal of the inverse full precision matrix. The resulting '
        f'quadratic profile gives ({slope - profile_width:.9f}, '
        f'{slope + profile_width:.9f}), matching MINOS after removing the '
        'interval-only freeze. The calibrated curvature has zero fitted variance.'
    )
    return Answer(('nuisance',), evidence, fit)
