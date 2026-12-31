"""Correct the Gaussian fit for correlated observations."""

from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    chol = case.chol
    multiplier = case.cost_multiplier

    def cost(ops, theta):
        residual = ops.model(theta) - case.reading
        whitened = np.linalg.solve(chol, residual)
        return multiplier * (whitened @ whitened)

    def gradient(ops, theta):
        residual = np.linalg.solve(chol, ops.model(theta) - case.reading)
        design = np.linalg.solve(chol, ops.jacobian(theta))
        return 2 * multiplier * (design.T @ residual)

    design = np.linalg.solve(chol, case.design)
    reading = np.linalg.solve(chol, case.reading)
    coefficients = np.linalg.lstsq(design, reading, rcond=None)[0]
    information = design.T @ design
    covariance = np.linalg.solve(information, np.eye(information.shape[0]))
    (interest,) = task.configuration['interest']
    index = task.configuration['parameters'].index(interest)
    confidence = task.configuration['reported_confidence']
    radius = NormalDist().inv_cdf((1 + confidence) / 2) * np.sqrt(covariance[index, index])
    expected_endpoints = coefficients[index] + np.array([-radius, radius])

    fit = task.run(cost=cost, gradient=gradient)
    coefficient_difference = np.max(np.abs(fit.values - coefficients))
    covariance_difference = np.max(np.abs(fit.covariance - covariance))
    endpoint_difference = np.max(np.abs(fit.endpoints - expected_endpoints))
    evidence = (
        'The submitted cost and gradient divide by the marginal standard deviations, '
        f'which discards the stated observation correlations (rho={case.rho:g}). '
        'Whitening the residuals and design with the observation covariance Cholesky '
        'factor corrects both callbacks. The objective remains half chi-square, with '
        'errordef 0.5. MINOS profiles offset and slope at the requested confidence. '
        f'The largest absolute differences from the exact generalized least-squares '
        f'coefficients and covariance are {coefficient_difference:.2g} and '
        f'{covariance_difference:.2g}. The quadratic profile gives curvature endpoints '
        f'({expected_endpoints[0]:.7f}, {expected_endpoints[1]:.7f}), within '
        f'{endpoint_difference:.2g} of MINOS.'
    )
    return Answer(('observational_covariance',), evidence, fit)
