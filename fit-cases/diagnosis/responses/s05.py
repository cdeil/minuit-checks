"""Check the Gaussian error convention against generalized least squares."""

from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    position = np.asarray(case.position)
    index = np.arange(position.size)
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        index[:, None] - index
    )
    chol = np.linalg.cholesky(observation_covariance)
    design = np.column_stack((np.ones_like(position), position))
    curvature = config["start"][config["fixed"][0]]
    adjusted = np.asarray(case.reading) - curvature * position**2
    whitened_design = np.linalg.solve(chol, design)
    whitened_data = np.linalg.solve(chol, adjusted)
    information = whitened_design.T @ whitened_design
    covariance = np.linalg.inv(information)
    optimum = np.linalg.solve(information, whitened_design.T @ whitened_data)

    def profiled_cost(slope):
        offset = optimum[0] - information[0, 1] / information[0, 0] * (slope - optimum[1])
        return task.cost((offset, slope, curvature))

    minimum = task.cost((*optimum, curvature))
    original_deltas = [profiled_cost(slope) - minimum for slope in task.original.endpoints]
    errordef = case.cost_multiplier
    confidence = config["reported_confidence"]
    quantile = NormalDist().inv_cdf((1 + confidence) / 2)
    expected_delta = errordef * quantile**2
    expected_half_width = quantile * np.sqrt(covariance[1, 1])

    wrong_scale = config["errordef"] != errordef
    fit = task.run(errordef=errordef) if wrong_scale else task.original
    deltas = [profiled_cost(slope) - minimum for slope in fit.endpoints]
    evidence = (
        f"The objective is {case.cost_multiplier:g} times the correlated residual chi-square, "
        f"so a unit chi-square increase requires errordef={errordef:g}. "
        f"The submitted errordef={config['errordef']:g} gave slope variance "
        f"{task.original.covariance[1][1]:.7f} and endpoint cost increases "
        f"{original_deltas[0]:.6f} and {original_deltas[1]:.6f}. "
        f"Generalized least squares with curvature fixed at {curvature:g} gives "
        f"offset {optimum[0]:.8f}, slope {optimum[1]:.8f}, and slope variance "
        f"{covariance[1, 1]:.7f}. Profiling over offset gives a {confidence:.0%} "
        f"half-width of {expected_half_width:.8f} at an objective increase of "
        f"{expected_delta:.6f}. The returned MINOS endpoints "
        f"({fit.endpoints[0]:.8f}, {fit.endpoints[1]:.8f}) give profiled increases "
        f"{deltas[0]:.6f} and {deltas[1]:.6f}."
    )
    return Answer(("error_scale",) if wrong_scale else (), evidence, fit)
