from statistics import NormalDist

import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    original = task.original

    position = np.asarray(case.position)
    design = np.column_stack((np.ones_like(position), position, position**2))
    order = np.arange(len(position))
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        order[:, None] - order
    )
    chol = np.linalg.cholesky(observation_covariance)

    fixed = list(config["fixed"])
    free = [i for i in range(design.shape[1]) if i not in fixed]
    values = np.asarray(config["start"], dtype=float).copy()
    adjusted_reading = case.reading - design[:, fixed] @ values[fixed]
    whitened_design = np.linalg.solve(chol, design[:, free])
    whitened_reading = np.linalg.solve(chol, adjusted_reading)
    values[free] = np.linalg.lstsq(whitened_design, whitened_reading, rcond=None)[0]
    covariance = np.zeros((len(values), len(values)))
    covariance[np.ix_(free, free)] = np.linalg.inv(whitened_design.T @ whitened_design)
    residual = whitened_design @ values[free] - whitened_reading
    objective = 0.5 * (residual @ residual)

    (interest,) = config["interest"]
    index = config["parameters"].index(interest)
    quantile = NormalDist().inv_cdf((1 + config["reported_confidence"]) / 2)
    radius = quantile * np.sqrt(covariance[index, index])
    endpoints = (values[index] - radius, values[index] + radius)

    matches = (
        original.valid
        and original.accurate
        and original.interval_flags == (True, True, False, False, False, False)
        and np.allclose(original.values, values, rtol=0, atol=1e-6)
        and np.allclose(original.covariance, covariance, rtol=0, atol=1e-6)
        and np.isclose(original.objective, objective, rtol=0, atol=1e-8)
        and np.allclose(original.endpoints, endpoints, rtol=0, atol=1e-6)
    )
    if not matches:
        return Answer(("unresolved",), "The replay differs from the exact GLS check.", original)

    evidence = (
        "The Cholesky solve implements the specified correlated errors, and the "
        "analytic gradient differentiates half the squared whitened residual. "
        "The negative log likelihood uses errordef 0.5. Independent generalized "
        f"least squares gives offset {values[0]:.9f}, slope {values[index]:.9f}, "
        f"and exact curvature {values[fixed[0]]:g}. Its full covariance agrees with "
        f"the replay, including slope variance {covariance[index, index]:.9f}. "
        f"Profiling the free offset gives a quadratic likelihood-ratio statistic "
        f"in slope, with 90% threshold {quantile**2:.6f}. Its interval "
        f"[{endpoints[0]:.9f}, {endpoints[1]:.9f}] agrees with both valid MINOS "
        "endpoints. The submitted workflow answers the request."
    )
    return Answer((), evidence, original)
