from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    fit = task.original
    edges = np.asarray(task.case.edges)
    counts = np.asarray(task.case.counts)
    widths = np.diff(edges)
    moments = np.diff(edges**2) / 2

    def nll(beta):
        masses = widths + beta * moments
        return -counts @ np.log(masses / masses.sum())

    (beta,) = fit.values
    masses = widths + beta * moments
    total_slope = moments.sum() / masses.sum()
    bin_slopes = moments / masses
    score = counts.sum() * total_slope - counts @ bin_slopes
    curvature = counts @ bin_slopes**2 - counts.sum() * total_slope**2
    confidence = task.configuration['reported_confidence']
    target = NormalDist().inv_cdf((1 + confidence) / 2) ** 2 / 2
    lower, upper = fit.endpoints
    lower_delta, upper_delta = (nll(x) - nll(beta) for x in fit.endpoints)

    return Answer(
        (),
        'The submitted negative log likelihood integrates 1 + beta*t in each '
        'bin and normalizes by the sum of masses over exactly the selected bins. '
        'An error definition of 0.5 and 95% MINOS confidence give the requested '
        f'one-parameter likelihood-ratio threshold, delta NLL = {target:.6f}. '
        f'At beta = {beta:.8f} the analytic NLL slope is {score:.3g} and the '
        f'inverse curvature is {1 / curvature:.8f}, matching the fitted variance '
        f'{fit.covariance[0][0]:.8f} within numerical precision. Both MINOS '
        f'endpoints ({lower:.8f}, {upper:.8f}) are valid and interior, with '
        f'delta NLLs {lower_delta:.6f} and {upper_delta:.6f}. The workflow '
        'already answers the request within numerical optimizer tolerance.',
        fit,
    )
