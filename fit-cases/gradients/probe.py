"""External-coordinate gradient smoke test. Callable inputs are parameter vectors."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Stencil:
    points: tuple
    coefficients: tuple
    divisor: float

    def estimate(self, point, evaluate, epsilon):
        values = np.asarray([evaluate(p) for p in self.points])
        coefficients = np.asarray(self.coefficients)
        offsets = np.asarray(self.points) - point
        # Apply the same difference formula to the points actually represented.
        direction = coefficients @ offsets / self.divisor
        numerical = coefficients @ (values - values[0]) / self.divisor
        roundoff = (
            np.abs(coefficients).sum() * epsilon * np.max(np.abs(values)) / self.divisor
        )
        return direction, numerical, roundoff


@dataclass(frozen=True)
class Samples:
    coarse: tuple
    fine: tuple
    mode: tuple
    nfcn: int

    def assess(self, gradient, rtol=1e-4, noise=0.0):
        """Return per-direction state, numerical/analytic slope, and tolerance."""
        results = []
        for (dc, nc, rc, ac), (df, nf, rf, af) in zip(self.coarse, self.fine):
            c, f = np.dot(gradient, dc), np.dot(gradient, df)
            if not np.all(np.isfinite([c, f, nc, nf, rc, rf])) or not np.any(df):
                results.append(("unresolved", nf, f, np.nan))
                continue
            # Compare residuals so minor rounding-induced direction changes cancel.
            coarse_error, fine_error = nc - c, nf - f
            resolution = 2 * abs(fine_error - coarse_error) + max(
                8 * rf, noise * af, 8 * rc, noise * ac
            )
            tolerance = rtol * max(abs(f), abs(nf)) + resolution
            if abs(fine_error) > tolerance:
                state = "mismatch"
            elif max(abs(f), abs(nf)) <= 2 * resolution:
                state = "unresolved"
            else:
                state = "agreement"
            results.append((state, nf, f, tolerance))
        return results

    def single(self, gradient, rtol=1e-4, *, roundoff=False):
        """One stencil, optionally with a roundoff allowance, for comparison."""
        result = []
        for direction, numerical, rounding, _ in self.coarse:
            predicted = np.dot(gradient, direction)
            if not np.isfinite(numerical + predicted) or not np.any(direction):
                result.append("unresolved")
            else:
                diff = abs(numerical - predicted)
                tolerance = rtol * max(abs(predicted), abs(numerical))
                if roundoff:
                    tolerance += 8 * rounding
                result.append("mismatch" if diff > tolerance else "agreement")
        return result


def directions(n, seed, count, distribution):
    rng = np.random.default_rng(seed)
    if distribution == "normal":
        vectors = rng.standard_normal((count, n))
    elif distribution == "sign":
        vectors = rng.choice([-1.0, 1.0], (count, n))
    elif distribution == "axis":
        vectors = np.eye(n)
    else:
        raise ValueError(f"unknown direction distribution {distribution}")
    return vectors


def sample(fcn, point, scale, bounds, fixed, vectors, *, dtype=np.float64, eps=None):
    """Collect finite differences at h and h/2 without calling the gradient.

    Pass model scales in external coordinates, and the effective input dtype and
    relative FCN precision if it differs from that dtype. Start at a point
    representable in dtype. The caller must handle additional FCN domains.
    """
    epsilon = np.finfo(dtype).eps if eps is None else eps
    point = np.asarray(point, dtype=dtype).astype(float)
    scale = np.asarray(scale, dtype=float)
    bounds = bounds or [(None, None)] * len(point)
    lower = np.array([a if a is not None else -np.inf for a, _ in bounds])
    upper = np.array([b if b is not None else np.inf for _, b in bounds])
    if np.any(~np.isfinite(point)) or np.any(point < lower) or np.any(point > upper):
        raise ValueError("point must be feasible and representable in dtype")
    free = np.ones(len(point), dtype=bool)
    free[list(fixed)] = False
    free &= lower < upper
    scale = np.where(free, np.minimum(scale, (upper - lower) / 4), 0)
    if np.any(~np.isfinite(scale)) or np.any(scale[free] <= 0):
        raise ValueError("free parameters need positive finite scales")
    h = epsilon ** (1 / 3)
    left, right = point - lower, upper - point
    observed = {}

    def evaluate(p):
        key = p.tobytes()
        if key not in observed:
            if np.any(p < lower) or np.any(p > upper):
                raise ValueError("stencil outside the box")
            observed[key] = float(fcn(p))
        return observed[key]

    def moved(delta):
        p = (point + delta).astype(dtype).astype(float)
        # A rounded value just outside a nonrepresentable bound is moved inward.
        low, high = p < lower, p > upper
        p[low] = np.nextafter(p[low].astype(dtype), dtype(np.inf))
        p[high] = np.nextafter(p[high].astype(dtype), dtype(-np.inf))
        return p

    def estimate(stencil):
        result = stencil.estimate(point, evaluate, epsilon)
        noise_gain = np.abs(stencil.coefficients).sum() / stencil.divisor
        return (*result, noise_gain)

    coarse, fine, mode = [], [], []
    for vector in vectors:
        vector = np.where(free, vector, 0)
        if not np.any(vector):
            continue
        delta = scale * (vector / np.max(np.abs(vector))) * h
        edge = np.abs(delta) > np.minimum(left, right)
        if np.any(edge):
            delta = np.where(
                edge, np.where(right >= left, np.abs(delta), -np.abs(delta)), delta
            )
            delta = np.where(
                (delta > 0) & (2 * delta > right), np.abs(delta) * -1, delta
            )
            delta = np.where((delta < 0) & (-2 * delta > left), np.abs(delta), delta)
            half, one, two = moved(delta / 2), moved(delta), moved(2 * delta)
            coarse.append(estimate(Stencil((point, one, two), (-3, 4, -1), 2 * h)))
            fine.append(estimate(Stencil((point, half, one), (-3, 4, -1), h)))
            mode.append("inward")
        else:
            coarse.append(
                estimate(Stencil((moved(-delta), moved(delta)), (-1, 1), 2 * h))
            )
            fine.append(
                estimate(Stencil((moved(-delta / 2), moved(delta / 2)), (-1, 1), h))
            )
            mode.append("central")
    return Samples(tuple(coarse), tuple(fine), tuple(mode), len(observed))
