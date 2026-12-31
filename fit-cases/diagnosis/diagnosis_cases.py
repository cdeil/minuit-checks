"""Private case generator. Use benchmark.py pack to prepare solver-facing files."""

from dataclasses import dataclass
from math import log1p
from pprint import pformat
from textwrap import dedent


@dataclass(frozen=True)
class Case:
    split: str
    family: str
    original: str
    cause: str
    data: dict
    config: dict
    source: str


GAUSSIAN = """Fit a quadratic mean to measurements with known Gaussian errors.
The arrays contain the measured positions, readings, and marginal standard
deviations. Their error correlation follows rho**abs(i-j) in observation order.
The mean is offset + slope * position + curvature * position**2. Report the
fitted coordinates in that order and their local covariance in these units.
{constant}
{request}
Reproduce the analyst's submitted workflow and decide whether its result
answers the request. Identify any changes needed and why."""

SHAPE = """Fit the shape of the selected counts using a density proportional
to 1 + beta * t. Each count covers the interval between consecutive edges.
The conditioning sample consists of exactly those bins, even though the
instrument can collect events over a wider range. The conditional counts have
a multinomial likelihood, with bin probabilities integrating the density and
summing to one across the selected bins. The hard domain for beta is
[-0.18, 3]. Report the estimate, the local variance in beta units, and a 95%
one-dimensional likelihood-ratio interval. Reproduce the submitted workflow
and explain whether any changes are needed."""

WLS_SOURCE = """
    import numpy as np

    design = np.column_stack((np.ones(len(position)), position, np.square(position)))
    row = np.arange(len(position))
    covariance = np.outer(sigma, sigma) * rho ** np.abs(row[:, None] - row)
    chol = np.linalg.cholesky(covariance)


    def model(theta):
        return design @ theta


    def jacobian(theta):
        return design


    def cost(ops, theta):
        residual = ops.model(theta) - reading
        z = {whiten_residual}
        return cost_multiplier * (z @ z)


    def gradient(ops, theta):
        residual = ops.model(theta) - reading
        j = ops.jacobian(theta)
        z = {whiten_residual}
        j = {whiten_gradient}
        result = 2 * cost_multiplier * (j.T @ z)
        return {gradient}
"""

SHAPE_SOURCE = """
    import numpy as np

    widths = np.diff(edges)
    moments = np.diff(np.square(edges)) / 2


    def model(theta):
        (beta,) = theta
        return widths + beta * moments


    def jacobian(theta):
        return moments[:, None]


    def cost(ops, theta):
        bin_mass = ops.model(theta)
        (beta,) = theta
        {normalization}
        return cost_multiplier * (-(counts @ np.log(probability)))


    gradient = None
"""


def preamble(contract, data, config):
    public_config = {key: value for key, value in config.items() if not key.startswith("requested_")}
    return "".join((
        "DESCRIPTION = " + repr(contract) + "\n\n",
        *(f"{name} = {value!r}\n" for name, value in data.items()),
        "\nCONFIG = " + pformat(public_config, sort_dicts=False) + "\n",
    ))


def gaussian(split, original="clean"):
    if split == "open":
        dataset = dict(
            position=(0.0, 0.22, 0.61, 1.15, 1.43, 1.91, 2.45),
            reading=(1.25, 1.281, 1.578, 1.798, 1.789, 1.899, 1.810),
            sigma=(0.2, 0.13, 0.16, 0.17, 0.22, 0.16, 0.24),
            rho=0.28,
            cost_multiplier=0.5,
        )
        fixed = (2,)
        start = (0.91, 0.40, -0.17)
        interest = ("slope",)
        confidence = 0.90
    else:
        dataset = dict(
            position=(0.04, 0.35, 0.65, 1.04, 1.20, 1.62, 1.95, 2.28, 2.55),
            reading=(0.753, 0.929, 0.952, 1.137, 1.338, 1.163, 1.424, 1.327, 1.245),
            sigma=(0.09, 0.09, 0.17, 0.12, 0.19, 0.11, 0.16, 0.12, 0.20),
            rho=0.57,
            cost_multiplier=0.5,
        )
        fixed = ()
        start = (0.55, 0.40, -0.12)
        interest = ("offset", "slope")
        if original == "diagonal":
            interest = ("curvature",)
        confidence = 0.90
    requested_freeze = ()
    if original == "conditional_control":
        interest = ("slope",)
        confidence = 0.80
        dataset["cost_multiplier"] = 1.0
        requested_freeze = ("offset",)
    errordef = dataset["cost_multiplier"]
    freeze = requested_freeze
    whiten_residual = "np.linalg.solve(chol, residual)"
    whiten_gradient = "np.linalg.solve(chol, j)"
    gradient = "result"
    if original == "scale":
        errordef *= 2
    elif original == "double_level":
        errordef *= -2 * log1p(-confidence)
    elif original == "slice":
        freeze = ("offset",)
    elif original == "diagonal":
        whiten_residual = "residual / sigma"
        whiten_gradient = "j / np.asarray(sigma)[:, None]"
    elif original == "gradient":
        gradient = "result * np.array([1.0, -1.0, 1.0])"

    labels = {
        "clean": "clean",
        "conditional_control": "clean",
        "scale": "error_scale",
        "double_level": "confidence_scaling",
        "slice": "nuisance",
        "diagonal": "observational_covariance",
        "gradient": "gradient",
    }
    config = dict(
        parameters=("offset", "slope", "curvature"),
        start=start,
        step=(0.25, 0.20, 0.10),
        limits=((None, None),) * 3,
        fixed=fixed,
        interest=interest,
        reported_confidence=confidence,
        requested_confidence=confidence,
        requested_freeze=requested_freeze,
        errordef=errordef,
        tol=1e-4,
        freeze=freeze,
        vertices=16,
        budget=280 if len(interest) == 1 else 1800,
    )
    constant = ("Curvature is externally calibrated and fixed exactly at -0.17."
                if fixed else "Vary all three coordinates during the fit.")
    if requested_freeze:
        request = ("Report an 80% conditional likelihood-ratio interval for slope, holding "
                   "offset at its fitted value and allowing curvature to vary. Report the "
                   "covariance from the full three-parameter fit.")
    elif len(interest) == 1:
        request = (f"Report a {confidence:.0%} one-dimensional likelihood-ratio interval for "
                   f"{interest[0]}, allowing every other free coordinate to vary.")
    else:
        request = ("Report a 90% joint likelihood-ratio contour in (offset, slope), "
                   "with 16 vertices and curvature profiled at each vertex.")
    source = preamble(GAUSSIAN.format(constant=constant, request=request), dataset, config)
    source += dedent(WLS_SOURCE).format(whiten_residual=whiten_residual,
                                        whiten_gradient=whiten_gradient, gradient=gradient)
    return Case(split, "gaussian", original, labels[original], dataset, config, source)


def shape(split, original="clean"):
    if split == "open":
        dataset = dict(
            edges=(0.8, 1.7, 2.4, 3.2, 4.0),
            counts=(153, 135, 172, 191),
            acquisition_range=(0.0, 4.9),
            cost_multiplier=1.0,
        )
    else:
        dataset = dict(
            edges=(0.5, 0.9, 1.7, 3.2, 3.8, 4.5),
            counts=(46, 104, 242, 114, 145),
            acquisition_range=(0.0, 5.0),
            cost_multiplier=2.0,
        )
    normalization = "probability = bin_mass / bin_mass.sum()"
    cause = "clean"
    if original == "full_range":
        normalization = (
            "low, high = acquisition_range\n"
            "    norm = (high - low) + beta * (high**2 - low**2) / 2\n"
            "    probability = bin_mass / norm"
        )
        cause = "normalization"
    elif original == "density":
        normalization = (
            "density = bin_mass / widths\n"
            "    probability = density / density.sum()"
        )
        cause = "bin_integration"
    config = dict(
        parameters=("beta",),
        start=(0.06 if split == "open" else 0.12,),
        step=(0.06,),
        limits=((-0.18, 3.0),),
        fixed=(),
        interest=("beta",),
        reported_confidence=0.95,
        requested_confidence=0.95,
        requested_freeze=(),
        errordef=dataset["cost_multiplier"] / 2,
        tol=1e-4,
        freeze=(),
        vertices=16,
        budget=260,
    )
    source = preamble(SHAPE, dataset, config)
    source += dedent(SHAPE_SOURCE).format(normalization=normalization)
    return Case(split, "shape", original, cause, dataset, config, source)


CASES = {
    "fit_17": gaussian("open"),
    "fit_28": gaussian("open", "scale"),
    "fit_31": gaussian("open", "gradient"),
    "fit_46": gaussian("open", "slice"),
    "fit_54": shape("open"),
    "fit_62": shape("open", "full_range"),
    "fit_13": gaussian("holdout"),
    "fit_24": gaussian("holdout", "double_level"),
    "fit_37": gaussian("holdout", "diagonal"),
    "fit_59": shape("holdout", "density"),
    "fit_71": shape("holdout"),
    "fit_92": gaussian("holdout", "conditional_control"),
}
