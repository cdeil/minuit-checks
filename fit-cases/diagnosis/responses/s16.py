import numpy as np

from challenge import Answer


def joint_contour(ops, values, covariance, confidence, freeze):
    # The profiled precision is the inverse of the interest covariance block.
    indices = [ops.configuration['parameters'].index(name)
               for name in ops.configuration['interest']]
    center = np.asarray(values)[indices]
    interest_covariance = np.asarray(covariance)[np.ix_(indices, indices)]
    angles = 2 * np.pi * np.arange(ops.configuration['vertices']) / ops.configuration['vertices']
    unit_circle = np.column_stack((np.cos(angles), np.sin(angles)))
    chi2_threshold = -2 * np.log1p(-confidence)
    return center + np.sqrt(chi2_threshold) * unit_circle @ np.linalg.cholesky(interest_covariance).T


def solve(task):
    original = task.original
    case = task.case
    row = np.arange(len(case.sigma))
    noise_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(row[:, None] - row)
    noise_cholesky = np.linalg.cholesky(noise_covariance)
    design = np.linalg.solve(noise_cholesky, task.jacobian(original.values))
    readings = np.linalg.solve(noise_cholesky, case.reading)
    reference_values = np.linalg.lstsq(design, readings, rcond=None)[0]
    reference_covariance = np.linalg.inv(design.T @ design)
    covariance_factor = original.covariance[0][0] / reference_covariance[0, 0]
    original_displacements = np.asarray(original.contour) - reference_values[:2]
    interest_precision = np.linalg.inv(reference_covariance[:2, :2])
    original_rises = 0.5 * np.einsum('ni,ij,nj->n', original_displacements,
                                     interest_precision, original_displacements)

    fit = task.run(errordef=0.5, compute_region=joint_contour)
    corrected_displacements = np.asarray(fit.contour) - reference_values[:2]
    corrected_rises = 0.5 * np.einsum('ni,ij,nj->n', corrected_displacements,
                                      interest_precision, corrected_displacements)
    value_error = np.max(np.abs(np.asarray(fit.values) - reference_values))
    covariance_error = np.max(np.abs(np.asarray(fit.covariance) - reference_covariance))
    rise_error = np.max(np.abs(corrected_rises + np.log1p(-task.configuration['reported_confidence'])))
    return Answer(
        ('confidence_scaling',),
        f'The correlated Gaussian objective is half chi-square. The submitted errordef '
        f'already encodes the 90% joint objective rise, and mncontour scales it again. '
        f'The submitted offset variance is {covariance_factor:.6f} times the GLS value and '
        f'the submitted contour rises by {original_rises.min():.6f} to {original_rises.max():.6f} '
        f'in the objective, versus the target 2.302585. With errordef=0.5, the maximum '
        f'coordinate and covariance differences from GLS are {value_error:.2g} and '
        f'{covariance_error:.2g}. Profiling curvature in the quadratic objective gives '
        f'the inverse of the offset-slope covariance block as the profiled precision. '
        f'The 16 ellipse vertices have objective rises within {rise_error:.2g} of the target.',
        fit,
    )
