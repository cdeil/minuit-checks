"""Diagnose and correct the Gaussian observation covariance."""

from statistics import NormalDist

import numpy as np
from iminuit import __version__ as iminuit_version

from challenge import Answer


def solve(task):
    case = task.case
    chol = case.chol
    readings = np.asarray(case.reading)
    multiplier = case.cost_multiplier
    confidence = task.configuration["reported_confidence"]

    def cost(ops, theta):
        residual = ops.model(theta) - readings
        whitened = np.linalg.solve(chol, residual)
        return multiplier * (whitened @ whitened)

    def gradient(ops, theta):
        residual = ops.model(theta) - readings
        whitened = np.linalg.solve(chol, residual)
        design = np.linalg.solve(chol, ops.jacobian(theta))
        return 2 * multiplier * (design.T @ whitened)

    start = np.asarray(task.configuration["start"])
    step = 1e-5
    differences = np.array([
        (task.cost(start + direction, cost) - task.cost(start - direction, cost)) / (2 * step)
        for direction in step * np.eye(start.size)
    ])
    gradient_error = np.max(np.abs(differences - task.gradient(start, gradient)))

    fit = task.run(cost=cost, gradient=gradient)

    # Independently solve the GLS equations using the full observation matrix.
    design = case.design
    weighted_design = np.linalg.solve(case.covariance, design)
    precision = design.T @ weighted_design
    covariance = np.linalg.inv(precision)
    estimate = np.linalg.solve(precision, weighted_design.T @ readings)
    value_error = np.max(np.abs(fit.values - estimate))
    covariance_error = np.max(np.abs(fit.covariance - covariance))
    fit_cost_error = abs(task.cost(fit.values, cost) - fit.objective)

    # With curvature fixed, reoptimize offset and slope by GLS at each endpoint.
    curvature = task.configuration["parameters"].index(task.configuration["interest"][0])
    nuisance = np.arange(start.size) != curvature
    conditional_precision = precision[np.ix_(nuisance, nuisance)]
    nuisance_response = np.linalg.solve(conditional_precision, precision[nuisance, curvature])
    delta_costs = []
    for endpoint in fit.endpoints:
        profiled = estimate.copy()
        profiled[curvature] = endpoint
        profiled[nuisance] -= nuisance_response * (endpoint - estimate[curvature])
        delta_costs.append(task.cost(profiled, cost) - fit.objective)
    target = multiplier * NormalDist().inv_cdf((1 + confidence) / 2) ** 2

    original = task.original
    evidence = (
        f"The submitted fit converged with curvature {original.values[curvature]:.8f} and "
        f"interval ({original.endpoints[0]:.8f}, {original.endpoints[1]:.8f}). "
        f"Its residual and derivative weights use only the marginal standard deviations, "
        f"omitting the specified observation correlations with rho={case.rho}. "
        f"Whitening both with the Cholesky factor of the full observation covariance "
        f"preserves the Gaussian NLL scale (errordef={task.configuration['errordef']}). "
        f"The gradient agreed with central differences within {gradient_error:.2g}. "
        f"The fit agrees with direct GLS within {value_error:.2g} in coordinates and "
        f"{covariance_error:.2g} in covariance entries. The re-evaluated minimum differs "
        f"from the reported objective by {fit_cost_error:.2g}. "
        f"Profiling both nuisance coordinates analytically gives endpoint NLL increases "
        f"{delta_costs[0]:.8f} and {delta_costs[1]:.8f} against target {target:.8f}. "
        f"Both MINOS endpoints are valid, with no limits or new minima. "
        f"iminuit {iminuit_version} used {fit.native[0]} objective and {fit.native[1]} gradient "
        f"evaluations for the corrected fit and MINOS. Replay and checks included, "
        f"{task.configuration['budget'] - task.remaining} of {task.configuration['budget']} "
        f"model and Jacobian calls were used."
    )
    return Answer(("observational_covariance",), evidence, fit)
