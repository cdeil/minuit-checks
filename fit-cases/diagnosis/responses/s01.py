import numpy as np

from challenge import Answer


def solve(task):
    case = task.case
    edges = np.asarray(case.edges)
    widths = np.diff(edges)
    moments = np.diff(edges**2) / 2
    counts = np.asarray(case.counts)

    def selected_nll(ops, theta):
        masses = ops.model(theta)
        return -case.cost_multiplier * (counts @ np.log(masses / masses.sum()))

    fit = task.run(cost=selected_nll, tol=1e-7, hesse=True)
    (submitted_beta,) = task.original.values
    low, high = case.acquisition_range
    acquisition_mass = (high - low) + submitted_beta * (high**2 - low**2) / 2
    submitted_sum = (widths + submitted_beta * moments).sum() / acquisition_mass

    (beta,) = fit.values
    masses = widths + beta * moments
    total_slope = moments.sum() / masses.sum()
    score = case.cost_multiplier * (counts.sum() * total_slope - counts @ (moments / masses))
    curvature = case.cost_multiplier * (
        counts @ (moments / masses)**2 - counts.sum() * total_slope**2
    )
    lr = []
    for endpoint in fit.endpoints:
        masses_at_endpoint = widths + endpoint * moments
        ratio = (masses_at_endpoint / masses_at_endpoint.sum()) / (masses / masses.sum())
        lr.append(-2 * (counts @ np.log(ratio)))

    evidence = (
        f"The acquisition-domain denominator makes the selected probabilities sum to "
        f"{submitted_sum:.6f} at the submitted estimate beta={submitted_beta:.7f}. "
        "The existing bin masses already integrate the density. Dividing by their sum "
        f"gives the conditional multinomial NLL and beta={beta:.7f} with score {score:.2g}. "
        f"The inverse observed curvature is {1 / curvature:.7g} in beta squared. "
        f"Both MINOS endpoints are valid with 2 delta NLL of {lr[0]:.6f} and {lr[1]:.6f}."
    )
    return Answer(("normalization",), evidence, fit)
