import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    config = task.configuration
    position = np.asarray(case.position)
    design = np.column_stack((np.ones_like(position), position, position**2))
    order = np.arange(len(position))
    observation_covariance = np.outer(case.sigma, case.sigma) * case.rho ** np.abs(
        order[:, None] - order
    )
    whitening = np.linalg.cholesky(observation_covariance)
    weighted_design = np.linalg.solve(whitening, design)
    weighted_reading = np.linalg.solve(whitening, case.reading)
    estimate = np.linalg.lstsq(weighted_design, weighted_reading, rcond=None)[0]
    information = weighted_design.T @ weighted_design
    exact_covariance = np.linalg.inv(information)
    ellipse_factor = np.linalg.cholesky(exact_covariance[:2, :2])
    errordef = case.cost_multiplier
    confidence = config["reported_confidence"]
    target_rise = -2 * errordef * np.log1p(-confidence)

    def ellipse(ops, values, covariance, level, freeze):
        # The Schur complement for profiling curvature is the inverse
        # of the offset/slope block of the full covariance.
        angles = np.linspace(0, 2 * np.pi, config["vertices"], endpoint=False)
        directions = np.column_stack((np.cos(angles), np.sin(angles)))
        radius = np.sqrt(-2 * np.log1p(-level))
        return estimate[:2] + radius * (directions @ ellipse_factor.T)

    def profiled_parameters(vertices):
        shifts = np.asarray(vertices) - estimate[:2]
        curvature = estimate[2] - shifts @ information[:2, 2] / information[2, 2]
        return np.column_stack((vertices, curvature))

    original = task.original
    exact_residual = weighted_design @ estimate - weighted_reading
    minimum = errordef * (exact_residual @ exact_residual)
    original_shift = profiled_parameters(original.contour) - estimate
    original_rises = errordef * np.sum((original_shift @ weighted_design.T) ** 2, axis=1)
    original_covariance_scale = original.covariance[0][0] / exact_covariance[0, 0]

    fit = task.run(errordef=errordef, compute_region=ellipse)
    rises = np.array([task.cost(theta) for theta in profiled_parameters(fit.contour)]) - minimum
    parameter_error = np.max(np.abs(fit.values - estimate))
    covariance_error = np.max(np.abs(fit.covariance - exact_covariance))
    contour_error = np.max(np.abs(rises - target_rise))
    evidence = (
        f"The objective is chi-square multiplied by {errordef:g}. The submitted errordef "
        f"({config['errordef']:.8f}) already equals the 90% joint cost rise. "
        f"Passing the confidence level to mncontour applies the two-parameter chi-square "
        f"quantile again. The replay inflates the local covariance by "
        f"{original_covariance_scale:.6f} and its profiled contour rises range from "
        f"{original_rises.min():.6f} to {original_rises.max():.6f}. "
        f"Using the base errordef {errordef:g}, the valid fit agrees with independent "
        f"whitened least squares within {parameter_error:.2g} in the coordinates and "
        f"{covariance_error:.2g} in the covariance. The exact quadratic profile is an "
        f"ellipse from the offset/slope block of the full covariance. Minimizing over "
        f"curvature at each of its {len(rises)} distinct vertices gives a cost rise of "
        f"{target_rise:.8f} within {contour_error:.2g}."
    )
    return Answer(("confidence_scaling",), evidence, fit)
