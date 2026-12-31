"""Private reference solutions independent of the submitted fitting callbacks."""

from dataclasses import dataclass
from math import log1p
from statistics import NormalDist

import numpy as np


@dataclass(frozen=True)
class Reference:
    values: np.ndarray
    covariance: np.ndarray
    interest: tuple
    threshold: float
    endpoints: tuple | None
    objective: object
    profile_rise: object


def quantile(confidence, dimensions):
    if dimensions == 1:
        return NormalDist().inv_cdf((1 + confidence) / 2) ** 2
    if dimensions == 2:
        return -2 * log1p(-confidence)
    raise ValueError(f"unsupported test dimensionality {dimensions}")


def gaussian(case, interest, threshold):
    """Whiten with an eigendecomposition, then solve by thin SVD."""
    data = case.data
    config = case.config
    position = np.array(data["position"])
    responses = np.array(data["reading"])
    design = np.array((np.ones_like(position), position, position**2)).T
    free = tuple(i for i in range(len(config["start"])) if i not in config["fixed"])
    fixed = config["fixed"]
    value = np.asarray(config["start"], dtype=float).copy()
    if fixed:
        responses = responses - design[:, list(fixed)] @ value[list(fixed)]
    rows = np.arange(len(position))
    corr = data["rho"] ** abs(np.subtract.outer(rows, rows))
    sigma = np.asarray(data["sigma"])
    spectrum, vectors = np.linalg.eigh(corr * sigma[:, None] * sigma)
    transform = vectors.T / np.sqrt(spectrum)[:, None]
    regressors = transform @ design[:, list(free)]
    left, scales, right = np.linalg.svd(regressors, full_matrices=False)
    value[list(free)] = right.T @ ((left.T @ transform @ responses) / scales)
    covariance = np.zeros((len(value), len(value)))
    covariance[np.ix_(free, free)] = (right.T / scales**2) @ right
    interval_covariance = covariance[np.ix_(interest, interest)]
    conditioned = [config["parameters"].index(n) for n in config["requested_freeze"]]
    if conditioned:
        cross = covariance[np.ix_(interest, conditioned)]
        fixed_covariance = covariance[np.ix_(conditioned, conditioned)]
        interval_covariance -= cross @ np.linalg.solve(fixed_covariance, cross.T)
    metric = np.linalg.inv(interval_covariance)
    centre = value[list(interest)]

    def objective(theta):
        r = (design @ theta - data["reading"])
        z = transform @ r
        return float(z @ z)

    def profile_rise(p):
        displacement = np.asarray(p) - centre
        return np.einsum("...i,ij,...j->...", displacement, metric, displacement)

    endpoints = None
    if len(interest) == 1:
        radius = np.sqrt(threshold * interval_covariance[0, 0])
        endpoints = (centre[0] - radius, centre[0] + radius)
    return Reference(value, covariance, interest, threshold, endpoints,
                     objective, profile_rise)


def bisect(fun, lo, hi):
    flo = fun(lo)
    fhi = fun(hi)
    if flo == 0:
        return lo
    if fhi == 0:
        return hi
    if flo * fhi > 0:
        raise ValueError(f"interval [{lo}, {hi}] does not bracket a root")
    for _ in range(60):
        mid = (lo + hi) / 2
        fm = fun(mid)
        if fm == 0 or mid in (lo, hi):
            return mid
        if flo * fm < 0:
            hi = mid
        else:
            lo, flo = mid, fm
    return (lo + hi) / 2


def shape(case, interest, threshold):
    """Use a mean-centred slope where the multinomial NLL is strictly convex."""
    edges = np.array(case.data["edges"])
    counts = np.asarray(case.data["counts"])
    width = np.diff(edges)
    support = edges[-1] - edges[0]
    centre = (edges[0] + edges[-1]) / 2
    u = (edges[:-1] + edges[1:]) / 2 - centre

    def centred(beta):
        return beta / (1 + beta * centre)

    def external(s):
        return s / (1 - s * centre)

    def score(s):
        return -counts @ (u / (1 + s * u))

    bounds = case.config["limits"][0]
    slo, shi = map(centred, bounds)
    best = bisect(score, slo, shi)
    value = external(best)
    nll_rr = counts @ np.square(u / (1 + best * u))
    variance = (1 + value * centre) ** 4 / nll_rr

    def profile_rise(p):
        param = np.squeeze(np.asarray(p), axis=-1)
        ratio = (centred(param)[..., None] - best) * u / (1 + best * u)
        return -2 * np.log1p(ratio) @ counts

    def objective(p):
        (param,) = p
        probabilities = (width / support) * (1 + centred(param) * u)
        return float(-2 * counts @ np.log(probabilities))

    fit_equation = lambda param: float(profile_rise([param])) - threshold
    endpoints = (bisect(fit_equation, bounds[0], value),
                 bisect(fit_equation, value, bounds[1]))
    return Reference(np.array([value]), np.array([[variance]]), interest, threshold,
                     endpoints, objective, profile_rise)


def reference(case):
    interest = tuple(case.config["parameters"].index(n) for n in case.config["interest"])
    threshold = quantile(case.config["requested_confidence"], len(interest))
    method = {"gaussian": gaussian, "shape": shape}[case.family]
    return method(case, interest, threshold)
