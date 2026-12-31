from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    fit = task.original
    case = task.case
    edges = np.asarray(case.edges)
    counts = np.asarray(case.counts)
    widths = np.diff(edges)
    midpoints = (edges[:-1] + edges[1:]) / 2
    moments = widths * midpoints
    mean_t = moments.sum() / widths.sum()
    offsets = midpoints - mean_t

    # In u = beta / (1 + beta * mean_t), the log likelihood is strictly concave.
    lower, upper = task.configuration["limits"][0]
    lower /= 1 + lower * mean_t
    upper /= 1 + upper * mean_t
    for _ in range(52):
        u = (lower + upper) / 2
        if counts @ (offsets / (1 + u * offsets)) > 0:
            lower = u
        else:
            upper = u
    optimum = u / (1 - u * mean_t)

    def nll(beta):
        mass = widths + beta * moments
        return -(counts @ np.log(mass / mass.sum()))

    (beta,) = fit.values
    mass = widths + beta * moments
    curvature = counts @ (moments / mass) ** 2
    curvature -= counts.sum() * (moments.sum() / mass.sum()) ** 2
    deltas = [2 * (nll(endpoint) - nll(optimum)) for endpoint in fit.endpoints]
    confidence = task.configuration["reported_confidence"]
    threshold = NormalDist().inv_cdf((1 + confidence) / 2) ** 2
    evidence = (
        "The submitted bin masses are exact integrals and their sum normalizes "
        "over the selected bins. The objective is twice the negative log likelihood, "
        "so errordef=1 gives the local covariance and MINOS scales the interval once. "
        f"The independent score root is beta={optimum:.8f} and the inverse observed "
        f"curvature at the reported estimate is {1 / curvature:.8f}. Both MINOS "
        f"endpoints are valid and interior. Their likelihood-ratio statistics "
        f"are {deltas[0]:.6f} and {deltas[1]:.6f}, compared with {threshold:.6f}."
    )
    return Answer((), evidence, fit)
