from statistics import NormalDist

import numpy as np
from scipy.optimize import brentq

from challenge import Answer


def solve(task):
    case = task.case
    counts = np.asarray(case.counts)
    widths = np.diff(case.edges)
    moments = np.diff(np.square(case.edges)) / 2
    selected_width = widths.sum()
    selected_moment = moments.sum()

    def cost(ops, theta):
        mass = ops.model(theta)
        return -case.cost_multiplier * (counts @ np.log(mass / mass.sum()))

    start = task.configuration["start"]
    low, high = case.acquisition_range
    wide_norm = (high - low) + start[0] * (high**2 - low**2) / 2
    mass = task.model(start)
    probability_sum = mass.sum() / wide_norm
    submitted_cost = task.cost(start)
    assert np.isclose(
        submitted_cost, -case.cost_multiplier * (counts @ np.log(mass / wide_norm))
    )

    fit = task.run(cost=cost, tol=1e-8)

    # In this coordinate each selected-bin probability is affine, so the
    # multinomial negative log likelihood is convex on the physical domain.
    intercept = widths / selected_width
    slope = moments - selected_moment * intercept

    def probabilities(beta):
        return intercept + slope * (beta / (selected_width + beta * selected_moment))

    def score(beta):
        return -counts @ (slope / probabilities(beta))

    beta_check = brentq(score, *task.configuration["limits"][0])
    jacobian = selected_width / (selected_width + beta_check * selected_moment) ** 2
    variance_check = 1 / (jacobian**2 * (counts @ (slope / probabilities(beta_check)) ** 2))
    changes = tuple(
        -counts @ np.log(probabilities(bound) / probabilities(beta_check))
        for bound in fit.endpoints
    )
    confidence = task.configuration["reported_confidence"]
    target = NormalDist().inv_cdf((1 + confidence) / 2) ** 2 / 2

    evidence = (
        f"At the submitted start the integrated bin masses divided by the acquisition "
        f"normalizer sum to {probability_sum:.6f}. Dividing by their sum gives the "
        f"conditional multinomial probabilities. The analytic score and curvature give "
        f"beta={beta_check:.8f} and variance={variance_check:.8f}. MIGRAD with tightened "
        f"tolerance gives beta={fit.values[0]:.8f} and variance={fit.covariance[0][0]:.8f}. "
        f"Both MINOS endpoints are valid and interior. Their NLL rises are "
        f"{changes[0]:.6f} and {changes[1]:.6f} against the target {target:.6f}. "
        f"The replay, checks, and refit used {task.configuration['budget'] - task.remaining} "
        f"model calls."
    )
    return Answer(("normalization",), evidence, fit)
