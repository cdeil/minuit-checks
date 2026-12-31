import numpy as np

from challenge import Answer


def solve(task):
    fit = task.original
    case = task.case
    config = task.configuration
    position = np.asarray(case.position)
    observation = np.arange(position.size)
    separation = np.abs(observation[:, None] - observation)
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho**separation
    whitening_factor = np.linalg.cholesky(observation_covariance)
    design = np.column_stack((np.ones_like(position), position, position**2))
    matrix = np.linalg.solve(whitening_factor, design)
    readings = np.linalg.solve(whitening_factor, case.reading)

    center = np.linalg.lstsq(matrix, readings, rcond=None)[0]
    covariance = np.linalg.inv(matrix.T @ matrix)
    minimum_residual = matrix @ center - readings
    minimum_nll = 0.5 * (minimum_residual @ minimum_residual)
    center_error = np.max(np.abs(fit.values - center))
    covariance_error = np.max(np.abs(fit.covariance - covariance))
    objective_error = abs(task.cost(fit.values) - minimum_nll)

    start_residual = matrix @ config['start'] - readings
    gradient_error = np.max(np.abs(task.gradient(config['start']) - matrix.T @ start_residual))

    vertices = np.asarray(fit.contour)
    if np.array_equal(vertices[0], vertices[-1]):
        vertices = vertices[:-1]
    distinct = len(np.unique(vertices, axis=0))
    # At each pair, the best curvature is a one-column weighted regression.
    remaining_readings = readings - vertices @ matrix[:, :2].T
    curvature_column = matrix[:, 2]
    curvature = remaining_readings @ curvature_column / (curvature_column @ curvature_column)
    residuals = remaining_readings - np.outer(curvature, curvature_column)
    increments = 0.5 * np.sum(residuals**2, axis=1) - minimum_nll
    target = -np.log1p(-config['reported_confidence'])  # Half the chi-square(2) quantile.
    contour_error = np.max(np.abs(increments - target))

    checks_pass = (
        fit.valid and fit.accurate and not fit.at_limit and not fit.reached_call_limit
        and not fit.forced_covariance and not fit.above_max_edm
        and center_error < 1e-6 and covariance_error < 1e-6
        and objective_error < 1e-8 and gradient_error < 1e-8
        and distinct == len(vertices) == config['vertices'] and contour_error < 1e-6
    )
    evidence = (
        'Gaussian GLS uses the supplied marginal errors and rho**|i-j| correlation. '
        'The objective is half the whitened residual sum of squares, so errordef=0.5. '
        f'The independent GLS solution agrees within {center_error:.2g} in coordinates, '
        f'{covariance_error:.2g} in covariance and {objective_error:.2g} in objective. '
        f'The gradient agrees at the submitted start within {gradient_error:.2g}. '
        f'Profiling curvature analytically at all {distinct} distinct vertices gives '
        f'delta NLL={target:.9f} within {contour_error:.2g}. '
        f'The replay used {fit.native[0]} objective and {fit.native[1]} gradient calls. '
        f'After checks, {task.remaining} model/Jacobian calls remain.'
    )
    if checks_pass:
        return Answer((), evidence + ' The fit and covariance are valid and no changes are needed.', fit)
    return Answer(('unresolved',), evidence + ' One or more numerical checks failed.', fit)
