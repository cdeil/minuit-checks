import numpy as np

from challenge import Answer


def solve(task):
    counts = np.asarray(task.case.counts)
    moments = np.asarray(task.case.moments)
    multiplier = task.case.cost_multiplier
    total_count = counts.sum()

    def corrected_cost(ops, theta):
        mass = ops.model(theta)
        probabilities = mass / mass.sum()
        return -multiplier * (counts @ np.log(probabilities))

    fit = task.run(cost=corrected_cost, tol=1e-6, hesse=True)
    mass = task.model(fit.values)
    ratios = moments / mass
    total_ratio = moments.sum() / mass.sum()
    score = multiplier * (total_count * total_ratio - counts @ ratios)
    curvature = multiplier * (counts @ (ratios**2) - total_count * total_ratio**2)
    variance = 2 / curvature
    changes = tuple(task.cost((end,), corrected_cost) - fit.objective for end in fit.endpoints)
    original = task.original
    evidence = (
        'Dividing the integrated masses by the unequal bin widths gives average densities. '
        'Normalizing those densities biases the multinomial probabilities. '
        'I normalized the integrated masses by their sum over the selected bins, '
        'keeping errordef=1 for the twice-negative log likelihood. '
        f'The submitted replay gave beta={original.values[0]:.6g}, '
        f'variance={original.covariance[0][0]:.6g}, and interval {original.endpoints!r}. '
        f'The corrected fit gives beta={fit.values[0]:.6g} with objective derivative '
        f'{score:.3g} and local variance {fit.covariance[0][0]:.6g} in beta squared '
        f'(analytic curvature gives {variance:.6g}). '
        f'The 95% MINOS endpoints are ({fit.endpoints[0]:.6g}, {fit.endpoints[1]:.6g}), '
        f'with objective rises of {changes[0]:.6g} and {changes[1]:.6g}.'
    )
    return Answer(('bin_integration',), evidence, fit)
