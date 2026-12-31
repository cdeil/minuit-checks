"""Profile strongly convex objectives using Newton steps and an objective gap bound."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq


@dataclass(frozen=True)
class Optimum:
    point: np.ndarray
    value: float
    gap: float


class Oracle:
    def __init__(self, model):
        self.model = model
        self.mu = float(np.min(model.ridge))
        self.minimum = self.fit(start=np.zeros(model.design.shape[1]))

    def fit(self, fixed=None, *, start=None):
        """Minimize over the free coordinates, including a possible lower bound."""
        p = self.minimum.point.copy() if start is None else start.copy()
        free = np.ones(len(p), dtype=bool)
        if fixed:
            for idx, value in fixed.items():
                p[idx] = value
                free[idx] = False
        bound = self.model.lower
        if bound is not None:
            idx, limit = bound
            if not free[idx] and p[idx] < limit:
                raise ValueError("Fixed parameter below its lower limit")
        self._newton(p, free)
        residual = self.model.evaluate(p, 1)
        if bound is not None and free[idx] and p[idx] < limit:
            # With one inequality, its violation at the unrestricted optimum
            # implies an active bound at the constrained optimum.
            p[idx] = limit
            free[idx] = False
            self._newton(p, free)
            residual = self.model.evaluate(p, 1)
            free[idx] = True
            residual[idx] = min(residual[idx], 0)
        gap = float(np.sum(residual[free] ** 2) / (2 * self.mu))
        if gap > 2e-14:
            raise RuntimeError(f"Uncertified profile with objective gap bound {gap}")
        return Optimum(p, float(self.model.evaluate(p)), gap)

    def _newton(self, point, free):
        model = self.model
        for _ in range(50):
            gradient = model.evaluate(point, 1)[free]
            if gradient @ gradient <= 2e-15 * self.mu:
                return
            hessian = model.evaluate(point, 2)[np.ix_(free, free)]
            step = np.linalg.solve(hessian, -gradient)
            value = model.evaluate(point)
            factor = 1.0
            trial = point.copy()
            for _ in range(30):
                trial[free] = point[free] + factor * step
                rounding = 8 * np.finfo(float).eps * max(1, abs(value))
                if (
                    model.evaluate(trial)
                    <= value + 1e-4 * factor * (gradient @ step) + rounding
                ):
                    point[:] = trial
                    break
                factor *= 0.5
            else:
                raise RuntimeError("Newton line search stalled")
        raise RuntimeError("Newton iterations exhausted")

    def level(self, fixed):
        return self.fit(fixed).value - self.minimum.value

    def endpoint(self, idx, sign, target=1.0):
        """Return the exact-profile endpoint to numerical tolerance and its limit flag."""
        center = self.minimum.point[idx]
        bound = self.model.lower

        def cross(x):
            return self.level({idx: x}) - target

        distance = 1.0
        while True:
            edge = center + sign * distance
            clipped = bound is not None and bound[0] == idx and edge <= bound[1]
            if clipped:
                edge = bound[1]
            if cross(edge) >= 0:
                lo, hi = sorted((center, edge))
                return brentq(cross, lo, hi, xtol=2e-13), False
            if clipped:
                return edge, True
            distance *= 2
