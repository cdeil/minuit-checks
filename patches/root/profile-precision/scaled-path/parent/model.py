"""Small, interior, opt-in local quadratic parent check.

FCN precision is a scale estimate. Neither this model nor the repeatability
test certifies an upper bound on FCN error or excludes another basin.
"""

import numpy as np


class Decline(Exception):
    pass


def local(
    function,
    start,
    indices,
    covariance,
    lower,
    upper,
    up,
    epsilon,
    old_value,
    budget,
    full=False,
    calibrated=False,
):
    calls = 0

    def result(reason, proposal=None, **details):
        return reason, None if proposal is None else proposal.tolist(), calls, details

    free = np.asarray(indices, dtype=int)
    n = len(free)
    original = np.asarray(start)
    current = original[free]
    lo = np.asarray(lower)[free]
    hi = np.asarray(upper)[free]
    matrix = np.asarray(covariance).reshape(n, n)
    input_scale = np.sqrt(np.diag(matrix))
    noise = epsilon * (abs(old_value) + up)
    try:
        basis = np.linalg.cholesky(matrix)
    except np.linalg.LinAlgError:
        return result("input-covariance")
    if not np.all(np.isfinite(basis)):
        return result("input-covariance")

    def absolute(z):
        p = original.copy()
        p[free] = current + basis @ z
        return p

    def evaluate(z):
        nonlocal calls
        p = absolute(z)
        if not np.all(np.isfinite(p)):
            raise Decline("nonfinite-trial")
        if np.any((p[free] <= lo) | (p[free] >= hi)):
            raise Decline("near-bound")
        if calls >= budget:
            raise Decline("budget")
        calls += 1
        value = function(*p.tolist())
        if not np.isfinite(value):
            raise Decline("nonfinite-fcn")
        return value

    def diagonal(z, radius, value):
        eye = radius * np.eye(n)
        plus = np.array([evaluate(z + d) - value for d in eye])
        minus = np.array([evaluate(z - d) - value for d in eye])
        return (plus - minus) / (2 * radius), (plus + minus) / radius**2

    def stencils(z, radius, value):
        small, diag_small = diagonal(z, radius, value)
        large, diag_large = diagonal(z, 2 * radius, value)
        # Extrapolate the central difference to cancel the leading odd bias.
        gradient = (4 * small - large) / 3
        return gradient, diag_small, diag_large, (small - large) / 3

    def model(z, radius, value):
        gradient, diag, broad, bias = stencils(z, radius, value)
        if np.any(np.abs(diag - broad) > (0.25 * np.abs(diag) + 8 * noise / radius**2)):
            raise Decline("curvature-scale")
        hessian = np.diag(diag)
        axes = radius * np.eye(n)
        for i in range(n):
            for j in range(i):
                a, b = axes[i], axes[j]
                hessian[i, j] = hessian[j, i] = (
                    (evaluate(z + a + b) - evaluate(z + a - b))
                    - (evaluate(z - a + b) - evaluate(z - a - b))
                ) / (4 * radius**2)
        eigenvalues = np.linalg.eigvalsh(hessian / up)
        if eigenvalues[0] < 0.45 or eigenvalues[-1] > 4.5:
            raise Decline("curvature")
        return gradient, hessian, bias

    def scaled(v):
        return float(np.max(np.abs(basis @ v) / input_scale))

    def error_scale(hessian, radius, bias):
        g_floor = 1.5 * noise / radius
        # The local cubic estimate is a sensitivity diagnostic. The same
        # observations cannot bound higher derivatives of a generic FCN.
        g_guard = g_floor + 0.15 * np.abs(bias)
        inverse = np.linalg.solve(hessian, np.eye(n))
        return float(np.max((np.abs(basis @ inverse) @ g_guard) / input_scale))

    try:
        z = np.zeros(n)
        value = evaluate(z)
        repeats = 7 if calibrated else 1
        if (
            any(evaluate(z) != value for _ in range(repeats))
            or abs(value - old_value) > noise
        ):
            raise Decline("repeatability")
        r = 0.29
        gradient, hessian, bias = model(z, r, value)
        if evaluate(z) != value:
            raise Decline("repeatability")
        step = np.linalg.solve(hessian, -gradient)
        shift = scaled(step)
        uncertain = error_scale(hessian, r, bias)
        if shift < max(0.002, 1.25 * uncertain):
            return result("unresolved-shift", shift=shift, uncertainty=uncertain)
        if np.linalg.norm(step) >= 0.30 or uncertain > 0.016:
            return result("uncertain-step", shift=shift, uncertainty=uncertain)

        proposal = z + step
        new_value = evaluate(proposal)
        if new_value > value + 2 * noise:
            raise Decline("higher-fcn")
        # Fresh slopes at the proposed center. Their stencil does not depend
        # on which individual FCN evaluations happened to round down.
        expected = {}
        if full:
            residual, candidate_hessian, new_bias = model(proposal, r, new_value)
            delta = np.linalg.norm(candidate_hessian - hessian, ord=2) / up
            if delta > 0.50:
                raise Decline("curvature-shift")
            candidate_covariance = (
                2 * up * basis @ np.linalg.solve(candidate_hessian, basis.T)
            )
            inverse = np.linalg.solve(basis, np.eye(n))
            external_hessian = inverse.T @ candidate_hessian @ inverse
            expected = {
                "expected_covariance": candidate_covariance.flatten().tolist(),
                "external_hesse_steps": (
                    0.36 * np.sqrt(2 * up / np.diag(external_hessian))
                ).tolist(),
                "external_gradient": (inverse.T @ residual).tolist(),
            }
        else:
            residual, diag_new, diag_broad, new_bias = stencils(proposal, r, new_value)
            if np.any(
                np.abs(diag_new - diag_broad)
                > 0.25 * np.abs(diag_new) + 8 * noise / r**2
            ):
                raise Decline("curvature-scale")
        if any(evaluate(proposal) != new_value for _ in range(repeats)):
            raise Decline("repeatability")
        residual_move = scaled(np.linalg.solve(hessian, residual))
        residual_error = error_scale(hessian, r, new_bias)
        if residual_move + residual_error >= min(0.025, shift):
            return result(
                "unresolved-residual",
                shift=shift,
                uncertainty=uncertain,
                residual=residual_move,
                residual_error=residual_error,
            )
        return result(
            "proposed",
            absolute(proposal),
            shift=shift,
            uncertainty=uncertain,
            residual=residual_move,
            residual_error=residual_error,
            actual_change=(value - new_value) / up,
            predicted_change=-(gradient @ step + 0.5 * step @ hessian @ step) / up,
            **expected,
        )
    except Decline as error:
        return result(str(error))
    except np.linalg.LinAlgError:
        return result("matrix")
