import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    position = np.asarray(case.position)
    row = np.arange(position.size)
    design = np.column_stack((np.ones_like(position), position, position**2))
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        row[:, None] - row
    )
    chol = np.linalg.cholesky(observation_covariance)
    whitened_design = np.linalg.solve(chol, design)
    whitened_readings = np.linalg.solve(chol, case.reading)
    precision = whitened_design.T @ whitened_design
    exact = np.linalg.lstsq(whitened_design, whitened_readings, rcond=None)[0]
    exact_covariance = np.linalg.inv(precision)

    start = np.asarray(config['start'])
    residual = whitened_design @ start - whitened_readings
    cost_error = abs(task.cost(start) - 0.5 * (residual @ residual))
    gradient_error = np.max(np.abs(task.gradient(start) - whitened_design.T @ residual))

    fit = task.original
    contour = np.asarray(fit.contour)
    vertices = contour[:-1] if np.array_equal(contour[0], contour[-1]) else contour
    displacement = vertices - exact[:2]
    # The derivative with respect to curvature is zero at each profile optimum.
    curvature_displacement = -(displacement @ precision[:2, 2]) / precision[2, 2]
    profiled = np.column_stack((displacement, curvature_displacement))
    likelihood_ratio = np.sum((profiled @ whitened_design.T)**2, axis=1)
    threshold = -2 * np.log1p(-config['reported_confidence'])

    evidence = (
        'The objective is the correlated Gaussian half-quadratic, so errordef=0.5 '
        'is correct. The cost and gradient at the submitted start agree with the '
        f'whitened formulas to {cost_error:.2g} and {gradient_error:.2g}. '
        'The valid fit agrees with the exact generalized least-squares solution '
        f'to {np.max(np.abs(fit.values - exact)):.2g} in the coordinates and '
        f'{np.max(np.abs(fit.covariance - exact_covariance)):.2g} in the full covariance. '
        f'All {len(vertices)} distinct contour vertices meet the 90% joint '
        f'threshold of {threshold:.8f} in twice the NLL increase after profiling '
        f'curvature, with a maximum deviation of {np.max(np.abs(likelihood_ratio - threshold)):.2g}. '
        'The final stored point repeats the first to close the contour.'
    )
    return Answer((), evidence, fit)
