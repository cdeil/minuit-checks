"""Deterministic bounded data-fitting cases with analytic references."""

import numpy as np

from cases import Case


def _cases(family, variant, starts, step, bounds, solution, **objective):
    for label, start in starts:
        yield Case(
            f"bounded/{family}/{len(solution)}/{variant}-{label}",
            start=list(start),
            step=list(step),
            bounds=list(bounds),
            solution=list(solution),
            **objective,
        )


def _squared(model, jacobian, observed):
    def residual(p):
        return model(p) - observed

    def loss(p):
        diff = residual(p)
        return diff @ diff

    def gradient(p):
        return 2 * jacobian(p).T @ residual(p)

    return {"f": loss, "grad": gradient, "residual": residual}


def _orthogonal_noise(design, amplitude):
    noise = amplitude * np.cos(2.4 * np.arange(len(design)))
    coefficients = np.linalg.solve(design.T @ design, design.T @ noise)
    return noise - design @ coefficients


def _attenuation():
    path = np.linspace(0.2, 2.1, 9)
    paths = np.tile(path, 2)
    noise = 0.012 * np.sin(np.arange(1, len(path) + 1))

    def model(p):
        return np.exp(-paths * p[0])

    def jacobian(p):
        return (-paths * model(p))[:, None]

    for label, truth, limits, starts in (
        ("ordinary", 0.84, (0.0, None), (0.47, 0.0, 4.8)),
        ("floor", 0.14, (0.35, None), (0.48, 0.3501, 3.6)),
        ("ceiling", 1.7, (0.0, 0.95), (0.24, 0.0001, 0.81)),
    ):
        signal = np.exp(-path * truth)
        observed = np.tile(signal, 2) + np.r_[noise, -noise]
        optimum = np.clip(truth, *limits)
        diff = np.exp(-path * optimum) - signal
        yield from _cases(
            "attenuation",
            label,
            zip(("standard", "near-floor", "high"), ([v] for v in starts)),
            [0.12],
            [limits],
            [optimum],
            target=2 * (noise @ noise + diff @ diff),
            **_squared(model, jacobian, observed),
        )


def _power_law():
    log_input = np.log([0.65, 0.85, 1.2, 1.7, 2.3, 3.8, 5.1])
    design = np.column_stack((np.ones_like(log_input), log_input))
    truth = np.array([np.log(1.7), 0.76])
    noise = _orthogonal_noise(design, 0.045)
    observed = design @ truth + noise

    def model(p):
        return np.log(p[0]) + p[1] * log_input

    def jacobian(p):
        return np.column_stack((np.full_like(log_input, 1 / p[0]), log_input))

    gain_cap = np.log(1.25)
    gain_adjusted_slope = truth[1] + (truth[0] - gain_cap) * log_input.sum() / (
        log_input @ log_input
    )
    slope_cap = 0.44
    slope_adjusted_gain = truth[0] + (truth[1] - slope_cap) * log_input.mean()
    for label, bounds, optimum, starts in (
        (
            "ordinary",
            [(0.3, None), (None, 2.5)],
            [1.7, truth[1]],
            ([1.05, 1.1], [0.3, 2.5], [4.5, -1.7]),
        ),
        (
            "gain-cap",
            [(0.3, 1.25), (-1.5, None)],
            [1.25, gain_adjusted_slope],
            ([0.9, 0.65], [0.3, -1.5], [1.25, 2.3]),
        ),
        (
            "slope-cap",
            [(0.35, None), (None, slope_cap)],
            [np.exp(slope_adjusted_gain), slope_cap],
            ([1.3, 0.27], [0.35, slope_cap], [4.2, -1.6]),
        ),
    ):
        diff = design @ (np.array([np.log(optimum[0]), optimum[1]]) - truth)
        yield from _cases(
            "power-law",
            label,
            zip(("standard", "edge", "far"), starts),
            [0.13, 0.16],
            bounds,
            optimum,
            target=noise @ noise + diff @ diff,
            **_squared(model, jacobian, observed),
        )


def _gaussian_beam():
    offset = np.linspace(-0.9, 0.9, 9)
    origin, height = 0.22, 1.7
    design = np.column_stack((np.ones_like(offset), offset, offset**2))
    noise = _orthogonal_noise(design, 0.038)

    def model(p):
        amplitude, center, width = p
        return np.log(amplitude) - 0.5 * ((offset + origin - center) / width) ** 2

    def jacobian(p):
        amplitude, center, width = p
        delta = offset + origin - center
        return np.column_stack(
            (np.full_like(offset, 1 / amplitude), delta / width**2, delta**2 / width**3)
        )

    for label, true_width, bounds, starts in (
        (
            "ordinary",
            0.62,
            [(0.12, 3.4), (-0.8, 1.2), (0.18, 1.65)],
            ([1.25, 0.04, 0.57], [0.12, -0.8, 1.65], [0.8, 0.85, 0.25]),
        ),
        (
            "width-floor",
            0.47,
            [(0.12, None), (None, 1.1), (0.63, None)],
            ([1.25, 0.04, 0.8], [0.12, 0.8, 0.63], [3.0, -0.74, 2.4]),
        ),
        (
            "width-cap",
            0.94,
            [(0.12, 4.2), (-0.8, None), (0.18, 0.66)],
            ([1.25, 0.04, 0.57], [0.12, -0.8, 0.66], [3.5, 0.85, 0.24]),
        ),
    ):
        width = np.clip(true_width, *bounds[2])
        curvature = -0.5 / true_width**2
        fitted_curvature = -0.5 / width**2
        fitted_height = height * np.exp(
            (curvature - fitted_curvature) * np.mean(offset**2)
        )
        observed = design @ [np.log(height), 0.0, curvature] + noise
        diff = (fitted_curvature - curvature) * (offset**2 - np.mean(offset**2))
        yield from _cases(
            "gaussian-beam",
            label,
            zip(("standard", "edge", "far"), starts),
            [0.14, 0.10, 0.07],
            bounds,
            [fitted_height, origin, width],
            target=noise @ noise + diff @ diff,
            **_squared(model, jacobian, observed),
        )


def _line_blend():
    # Continuous least squares for a one-line template against a two-line trace.
    centers = np.array([-1.6, 1.6])
    heights = np.array([0.85, 1.24])
    width = 0.65
    norm = 2 * width / 3
    trace_norm = heights @ heights

    def correlation(center, derivative=False):
        offset = (center - centers) / width
        distance = np.abs(offset)
        overlap = np.maximum(2 - distance, 0)
        if derivative:
            slope = np.where(
                distance <= 1, distance * (-3 + 2.25 * distance), -0.75 * overlap**2
            )
            return (heights @ (slope * np.sign(offset))) / width
        shape = np.where(
            distance <= 1, 1 + distance**2 * (-1.5 + 0.75 * distance), 0.25 * overlap**3
        )
        return heights @ shape

    def loss(p):
        amplitude, center = p
        return norm * (trace_norm + amplitude**2 - 2 * amplitude * correlation(center))

    def gradient(p):
        amplitude, center = p
        return (
            2
            * norm
            * np.array(
                [
                    amplitude - correlation(center),
                    -amplitude * correlation(center, True),
                ]
            )
        )

    for label, amplitude_cap, position_cap in (
        ("ordinary", 1.95, 2.4),
        ("clipped", 0.95, 1.46),
        ("truncated", 1.95, 1.12),
    ):
        center = max(np.clip(centers, -2.4, position_cap), key=correlation)
        peak = correlation(center)
        amplitude = min(peak, amplitude_cap)
        starts = (
            ("faint-line", [0.75, -1.5]),
            ("strong-line", [0.8, min(1.53, position_cap)]),
            ("between", [0.0, 0.03]),
        )
        yield from _cases(
            "line-blend",
            label,
            starts,
            [0.12, 0.14],
            [(0.0, amplitude_cap), (-2.4, position_cap)],
            [amplitude, center],
            f=loss,
            grad=gradient,
            target=norm * (trace_norm - peak**2 + (amplitude - peak) ** 2),
        )


def _noise_regression():
    x = np.array([-2.2, -1.6, -0.7, -0.1, 0.2, 0.65, 1.2, 1.7, 2.9])
    relative = np.array([0.9, 1.15, 1.0, 1.05, 0.7, 0.8, 1.0, 1.35, 1.2])
    x -= np.average(x, weights=1 / relative**2)
    design = np.column_stack((np.ones_like(x), x)) / relative[:, None]
    truth = np.array([1.3, -0.68])
    noise = _orthogonal_noise(design, 0.32)
    observed = design @ truth + noise

    def loss(p):
        scale = p[2]
        diff = design @ p[:2] - observed
        return len(x) * np.log(scale) + 0.5 * (diff @ diff) / scale**2

    def gradient(p):
        scale = p[2]
        diff = design @ p[:2] - observed
        return np.r_[
            design.T @ diff / scale**2, (len(x) - (diff @ diff) / scale**2) / scale
        ]

    for label, bounds, starts in (
        (
            "ordinary",
            [(None, None), (None, None), (0.04, None)],
            ([1.1, -0.8, 0.3], [0.9, 0.0, 0.04], [3.2, 1.3, 2.0]),
        ),
        (
            "noise-floor",
            [(None, 1.17), (-1.5, None), (0.5, None)],
            ([0.8, -0.44, 0.63], [1.17, -1.5, 0.5], [-0.9, 0.65, 2.4]),
        ),
        (
            "noise-cap",
            [(None, None), (-0.28, 1.9), (0.06, 0.27)],
            ([1.1, -0.06, 0.22], [2.4, 1.9, 0.06], [-1.4, 1.2, 0.27]),
        ),
    ):
        beta = [
            np.clip(value, *limits) if limits != (None, None) else value
            for value, limits in zip(truth, bounds)
        ]
        diff = design @ (beta - truth)
        squared_error = noise @ noise + diff @ diff
        scale = np.clip(np.sqrt(squared_error / len(x)), *bounds[2])
        yield from _cases(
            "noise-regression",
            label,
            zip(("standard", "edge", "far"), starts),
            [0.17, 0.16, 0.08],
            bounds,
            [*beta, scale],
            f=loss,
            grad=gradient,
            up=0.5,
            target=len(x) * np.log(scale) + 0.5 * squared_error / scale**2,
        )


def _polarimetry():
    angles = np.pi * np.arange(12) / 12
    mean, contrast, angle = 2.1, 1.05, 0.54
    noise = 0.06 * np.cos(4 * angles + 0.31)
    observed = mean + contrast * np.cos(2 * (angles - angle)) + noise

    def model(p):
        base, amplitude, phase = p
        return base + amplitude * np.cos(2 * (angles - phase))

    def jacobian(p):
        _, amplitude, phase = p
        delta = 2 * (angles - phase)
        return np.column_stack(
            (np.ones_like(angles), np.cos(delta), 2 * amplitude * np.sin(delta))
        )

    for label, contrast_cap, phase_bounds, starts in (
        (
            "ordinary",
            1.55,
            (-1.35, 1.35),
            ([2.2, 0.8, 0.65], [1.6, 0.0, -1.35], [3.1, 1.3, -1.25]),
        ),
        (
            "field-stop",
            0.78,
            (-0.85, 0.2),
            ([2.3, 0.65, -0.07], [1.6, 0.0, -0.85], [3.0, 0.77, -0.78]),
        ),
        (
            "wrapped",
            1.55,
            (-3.02, 1.22),
            ([2.2, 0.8, 0.66], [1.6, 0.0, -3.02], [2.3, 0.92, -2.47]),
        ),
    ):
        phase = min(angle, phase_bounds[1])
        alignment = np.cos(2 * (angle - phase))
        amplitude = min(contrast * alignment, contrast_cap)
        target = noise @ noise + len(angles) / 2 * (
            contrast**2 + amplitude**2 - 2 * contrast * amplitude * alignment
        )
        yield from _cases(
            "polarimetry",
            label,
            zip(("standard", "edge", "far"), starts),
            [0.19, 0.13, 0.09],
            [(1.6, None), (0.0, contrast_cap), phase_bounds],
            [mean, amplitude, phase],
            identifiable=label != "wrapped",
            target=target,
            **_squared(model, jacobian, observed),
        )


def _response_bank_scenario(size, active):
    index = np.arange(size)
    units = np.geomspace(0.2, 5.0, size)
    setting = 0.65 * np.sin(0.73 * index + 0.25)
    limits = [(None, None), (None, 1.4), (-1.4, None), (-1.2, 1.2)]
    bounds = [limits[i % 4] for i in index]
    normal = np.zeros(size)
    if active:
        for i in index:
            low, high = bounds[i]
            if i % 9 == 0:
                setting[i], bounds[i], normal[i] = -0.35, (-0.35, high), 0.07
            elif i % 9 == 4:
                setting[i], bounds[i], normal[i] = 0.44, (low, 0.44), -0.09

    def adjacent(v):
        return 0.5 * (v[:-1] + v[1:])

    def adjacent_transpose(v):
        return 0.5 * np.r_[v, 0.0] + 0.5 * np.r_[0.0, v]

    reference = 0.5 * (1 + np.tanh(setting))
    pair_error = 0.035 * np.cos(0.77 * (index[:-1] + 1))
    # Half of the loss gradient in response coordinates equals normal here.
    direct_error = normal - adjacent_transpose(pair_error)
    measured = reference - direct_error
    measured_pairs = adjacent(reference) - pair_error

    def residual(p):
        response = 0.5 * (1 + np.tanh(p / units))
        return np.r_[response - measured, adjacent(response) - measured_pairs]

    def loss(p):
        diff = residual(p)
        return diff @ diff

    def gradient(p):
        tanh = np.tanh(p / units)
        response = 0.5 * (1 + tanh)
        error = (
            response
            - measured
            + adjacent_transpose(adjacent(response) - measured_pairs)
        )
        return (1 - tanh**2) / units * error

    low_start = [lo if lo is not None else -1.3 for lo, _ in bounds]
    high_start = [hi if hi is not None else 1.3 for _, hi in bounds]
    even = index % 2 == 0
    starts = [
        ("standard", np.zeros(size)),
        ("edge", np.where(even, low_start, high_start) * units),
    ]
    if active:
        starts.append(("opposite", np.where(even, high_start, low_start) * units))
    bounds = [
        (None if lo is None else lo * unit, None if hi is None else hi * unit)
        for (lo, hi), unit in zip(bounds, units)
    ]
    yield from _cases(
        "response-bank",
        "limited" if active else "ordinary",
        starts,
        0.12 * units,
        bounds,
        setting * units,
        f=loss,
        grad=gradient,
        residual=residual,
        target=direct_error @ direct_error + pair_error @ pair_error,
    )


def _response_bank():
    for size in (10, 20, 100):
        yield from _response_bank_scenario(size, False)
        yield from _response_bank_scenario(size, True)


def suite():
    """Return fresh cases without reading data or invoking a minimizer."""
    return [
        case
        for family in (
            _attenuation,
            _power_law,
            _gaussian_beam,
            _line_blend,
            _noise_regression,
            _polarimetry,
            _response_bank,
        )
        for case in family()
    ]
