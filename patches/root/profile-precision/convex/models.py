"""Five-parameter grouped binomial and robust calibration objectives."""

from dataclasses import dataclass

import numpy as np

NAMES = ("intercept", "exposure", "group", "ambient", "batch")
PLOT = (1, 2)


@dataclass(frozen=True)
class Model:
    kind: str
    design: np.ndarray
    observed: np.ndarray
    auxiliary: np.ndarray
    ridge: np.ndarray
    lower: tuple[int, float] | None = None

    def evaluate(self, p, order=0, offset=0):
        """Evaluate the cost, gradient, or Hessian in the dtype of p."""
        cast = p.dtype.type
        x = self.design.astype(p.dtype, copy=False)
        y = self.observed.astype(p.dtype, copy=False)
        a = self.auxiliary.astype(p.dtype, copy=False)
        ridge = self.ridge.astype(p.dtype, copy=False)
        z = x @ p
        if self.kind == "binomial":
            # Use positive, cancellation-free contributions for each outcome.
            if order == 0:
                loss = 2 * (y * np.logaddexp(0, -z) + (a - y) * np.logaddexp(0, z))
            else:
                t = np.exp(-np.abs(z))
                denom = 1 + t
                if order == 1:
                    prob = np.where(z >= 0, 1, t) / denom
                    complement = np.where(z >= 0, t, 1) / denom
                    slope = 2 * ((a - y) * prob - y * complement)
                else:
                    weight = 2 * a * t / denom**2
        else:
            # Pseudo-Huber loss with transition scale a in residual units.
            residual = z - y
            scale = np.hypot(1, residual / a)
            if order == 0:
                loss = 2 * residual**2 / (scale + 1)
            elif order == 1:
                slope = 2 * residual / scale
            else:
                weight = 2 / scale**3
        if order == 0:
            return cast(offset) + np.sum(loss) + cast(0.5) * np.dot(ridge, p**2)
        if order == 1:
            return x.T @ slope + ridge * p
        return x.T @ (weight[:, None] * x) + np.diag(ridge)


def model(kind, sample, bounded):
    """Generate two repeatable datasets per model with overlapping covariates."""
    row = np.arange(32)
    group = np.repeat([-1.0, 1.0], 16)
    level = np.tile(np.linspace(-1, 1, 16), 2)
    exposure = 0.55 * group + 0.60 * level
    ambient = 0.55 * exposure + 0.50 * np.sin(2.0 * row)
    batch = (row % 4 - 1.5) / 1.5
    x = np.column_stack((np.ones(len(row)), exposure, group, ambient, batch))
    rng = np.random.default_rng(sample)
    if kind == "binomial":
        eta = x @ [-0.5, 1.15, -0.45, 0.25, 0.20]
        a = 6 + row % 7
        y = rng.binomial(a, 1 / (1 + np.exp(-eta)))
        lower = (1, 0.8)
    elif kind == "calibration":
        y = x @ [0.2, 0.65, -0.35, 0.35, 0.10] + 0.40 * rng.normal(size=len(row))
        y[[5, 24]] += [-2.0, 1.8]
        a = np.full(len(row), 0.6)
        lower = (3, 0.15)
    else:
        raise ValueError(kind)
    ridge = np.array([0.3, 0.5, 0.7, 0.5, 0.7])
    return Model(kind, x, y, a, ridge, lower if bounded else None)
