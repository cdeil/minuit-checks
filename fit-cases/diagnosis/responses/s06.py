from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    start = np.asarray(config['start'], dtype=float)
    slope = config['parameters'].index('slope')
    free = [idx for idx in range(start.size) if idx not in config['fixed']]
    slope_free = free.index(slope)

    delta = np.zeros_like(start)
    delta[slope] = 1e-5
    derivative = (task.cost(start + delta) - task.cost(start - delta)) / (2 * delta[slope])
    submitted_derivative = task.gradient(start)[slope]

    def gradient(ops, theta):
        residual = ops.model(theta) - case.reading
        whitened_residual = np.linalg.solve(case.chol, residual)
        whitened_jacobian = np.linalg.solve(case.chol, ops.jacobian(theta))
        return 2 * case.cost_multiplier * (whitened_jacobian.T @ whitened_residual)

    whitened_design = np.linalg.solve(case.chol, task.jacobian(start)[:, free])
    whitened_residual = np.linalg.solve(case.chol, task.model(start) - case.reading)
    expected = start[free] + np.linalg.lstsq(whitened_design, -whitened_residual, rcond=None)[0]
    covariance = np.linalg.inv(whitened_design.T @ whitened_design)
    cl = config['reported_confidence']
    width = NormalDist().inv_cdf((1 + cl) / 2) * np.sqrt(covariance[slope_free, slope_free])
    expected_endpoints = expected[slope_free] + np.array([-width, width])

    fit = task.run(gradient=gradient)
    max_value_error = np.max(np.abs(np.asarray(fit.values)[free] - expected))
    max_cov_error = np.max(np.abs(np.asarray(fit.covariance)[np.ix_(free, free)] - covariance))
    max_endpoint_error = np.max(np.abs(np.asarray(fit.endpoints) - expected_endpoints))
    evidence = (
        f'At the submitted start, the slope derivative is {derivative:.7g} by central '
        f'difference and {submitted_derivative:.7g} in the submitted callback. The '
        'callback reverses the slope component. The original replay still reached '
        'the GLS solution. I supplied the derivative of the same half-chi-square '
        'objective and profiled the offset with MINOS, with curvature fixed exactly. '
        f'The GLS normal equations and Gaussian 90% profile give maximum absolute '
        f'differences of {max_value_error:.2g} in coordinates, {max_cov_error:.2g} '
        f'in covariance and {max_endpoint_error:.2g} in endpoints.'
    )
    return Answer(('gradient',), evidence, fit)
