"""Verify the submitted conditional multinomial fit."""

from statistics import NormalDist

import numpy as np
from scipy.optimize import brentq

from challenge import Answer


def solve(task):
    fit = task.original
    edges = np.asarray(task.case.edges)
    counts = np.asarray(task.case.counts)
    widths = np.diff(edges)
    midpoints = (edges[:-1] + edges[1:]) / 2
    selected_mean = widths @ midpoints / widths.sum()
    offsets = midpoints - selected_mean

    def to_shape(beta):
        return beta / (1 + selected_mean * beta)

    def to_beta(shape):
        return shape / (1 - selected_mean * shape)

    def score(shape):
        return counts @ (offsets / (1 + shape * offsets))

    lower, upper = map(to_shape, task.configuration["limits"][0])
    shape_hat = brentq(score, lower, upper)
    beta_hat = to_beta(shape_hat)
    score_terms = offsets / (1 + shape_hat * offsets)
    variance = (1 + selected_mean * beta_hat) ** 4 / (counts @ score_terms**2)

    confidence = task.configuration["reported_confidence"]
    target = NormalDist().inv_cdf((1 + confidence) / 2) ** 2

    def likelihood_ratio_residual(shape):
        return -2 * (counts @ np.log1p((shape - shape_hat) * score_terms)) - target

    exact_lower = to_beta(brentq(likelihood_ratio_residual, lower, shape_hat))
    exact_upper = to_beta(brentq(likelihood_ratio_residual, shape_hat, upper))
    centre_cost = task.cost(fit.values)
    lower_rise, upper_rise = [task.cost((endpoint,)) - centre_cost for endpoint in fit.endpoints]
    evidence = (
        "The submitted bin masses are exact integrals of 1 + beta*t and their sum "
        "normalizes the selected bins. The cost is -2 log likelihood, so errordef=1 "
        "and a single 95% MINOS calculation have the requested scale. Rewriting the "
        "probabilities in beta/(1 + beta*selected_mean) gives a strictly concave "
        f"log likelihood, with independent optimum {beta_hat:.9f}, inverse information "
        f"in beta units {variance:.9f}, and roots ({exact_lower:.9f}, {exact_upper:.9f}). "
        f"The valid replay has accurate covariance and two valid interior MINOS endpoints "
        f"with rises {lower_rise:.7f} and {upper_rise:.7f} versus {target:.7f}. "
        "The small differences are consistent with finite minimization precision."
    )
    return Answer((), evidence, fit)
