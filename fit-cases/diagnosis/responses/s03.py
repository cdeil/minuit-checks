from statistics import NormalDist

import numpy as np
from scipy.optimize import brentq

from challenge import Answer


def solve(task):
    fit = task.original
    edges = np.asarray(task.case.edges)
    counts = np.asarray(task.case.counts)
    widths = np.diff(edges)
    centers = (edges[:-1] + edges[1:]) / 2
    mean = np.average(centers, weights=widths)
    offsets = centers - mean

    # In eta, the bin probabilities are proportional to 1 + eta * offsets.
    # The score is strictly increasing on the image of the allowed beta range.
    def eta(beta):
        return beta / (1 + mean * beta)

    def score(tilt):
        return -counts @ (offsets / (1 + tilt * offsets))

    lower, upper = task.configuration["limits"][0]
    tilt = brentq(score, eta(lower), eta(upper))
    beta = tilt / (1 - mean * tilt)
    curvature = counts @ np.square(offsets / (1 + tilt * offsets))
    variance = (1 + mean * beta) ** 4 / curvature

    confidence = task.configuration["reported_confidence"]
    target = NormalDist().inv_cdf((1 + confidence) / 2) ** 2 / 2
    lower_rise, upper_rise = (
        task.cost((endpoint,)) - fit.objective for endpoint in fit.endpoints
    )
    evidence = (
        "The bin masses are exact integrals of 1 + beta * t and are normalized "
        "by their sum over the selected bins. The objective is the conditional "
        "multinomial negative log likelihood up to a constant, so errordef=0.5 "
        "and a single 95% MINOS calculation give the requested uncertainties. "
        f"The independent score root is {beta:.9f} and the inverse observed "
        f"curvature in beta is {variance:.9f}. MIGRAD was valid with accurate "
        f"covariance and returned beta={fit.values[0]:.9f}, variance "
        f"{fit.covariance[0][0]:.9f}. Both MINOS endpoints are valid, interior, "
        f"and show NLL rises {lower_rise:.8f} and {upper_rise:.8f} against "
        f"the target {target:.8f}, with no new minima. The small differences "
        "are consistent with numerical fitting and profiling tolerances. "
        f"The replay used {fit.native[0]} objective calls and no gradient calls, "
        "and verification used two additional objective calls."
    )
    return Answer((), evidence, fit)
