"""Model-agnostic controls with known exact constrained quadratic profiles."""

import math

import numpy as np

KINDS = (
    "rounding",
    "deterministic-noise",
    "call-noise",
    "near-bound",
    "active-bound",
    "strong-correlation",
    "high-offset",
)


class Quadratic:
    def __init__(self, kind, seed):
        rng = np.random.default_rng(seed)
        self.kind = kind
        self.center = rng.uniform(-0.2, 0.2, 2)
        self.scales = np.exp(rng.uniform(-1.5, 1.5, 2))
        rho = 0.995 if kind == "strong-correlation" else rng.uniform(-0.82, 0.82)
        P = np.diag(1.0 / self.scales)
        self.matrix = P @ np.array([[1.0, rho], [rho, 1.0]]) @ P
        self.lower = -math.inf
        self.upper = math.inf
        if kind == "near-bound":
            self.lower = self.center[1] - self.scales[1] * 0.03
        elif kind == "active-bound":
            self.lower = self.center[1] + self.scales[1] * 0.10
        self.true_center = self.center.copy()
        if self.center[1] < self.lower:
            offset = self.lower - self.center[1]
            self.true_center[0] -= self.matrix[0, 1] / self.matrix[0, 0] * offset
            self.true_center[1] = self.lower
        self.zero = self.excess(self.true_center)
        self.offset = 65000.0 if kind == "high-offset" else 4096.0
        self.phase = rng.uniform(0, 2 * math.pi, 2)
        self.start = self.center + self.scales * rng.uniform(0.35, 1.1, 2)
        self.rng = rng

    def excess(self, p):
        d = np.asarray(p) - self.center
        return float(d @ self.matrix @ d)

    def cost(self, x, y):
        value = self.offset + self.excess((x, y))
        if self.kind == "deterministic-noise":
            scaled = (np.array((x, y)) - self.center) / self.scales
            value += (
                self.offset
                * 1e-7
                * 0.75
                * math.sin(771 * scaled[0] + self.phase[0])
                * math.sin(367 * scaled[1] + self.phase[1])
            )
        elif self.kind == "call-noise":
            value += self.offset * 1e-7 * self.rng.uniform(-1.0, 1.0)
        return float(np.float32(value))

    def gap(self, pair):
        p = self.center.copy()
        if len(pair) == 1:
            ((i, fixed),) = pair.items()
            j = 1 - i
            p[i] = fixed
            p[j] -= self.matrix[j, i] / self.matrix[j, j] * (fixed - self.center[i])
            if j == 1:
                p[j] = max(p[j], self.lower)
        else:
            p[0], p[1] = pair[0], pair[1]
        if p[1] < self.lower:
            return math.nan
        return self.excess(p) - self.zero

    def endpoint(self, i, sign):
        low, high = 0.0, 2.0 * math.sqrt(np.linalg.inv(self.matrix)[i, i])
        if i == 1 and sign < 0:
            high = min(high, self.true_center[i] - self.lower)
        coordinate = self.true_center[i]
        if self.gap({i: coordinate + sign * high}) < 1:
            return coordinate + sign * high, True
        for _ in range(52):
            mid = 0.5 * (low + high)
            if self.gap({i: coordinate + sign * mid}) >= 1:
                high = mid
            else:
                low = mid
        return coordinate + sign * 0.5 * (low + high), False


def make(kind, seed, dtype):
    q = Quadratic(kind, seed)
    bounds = {"y": (q.lower, None)} if math.isfinite(q.lower) else {}
    return q.cost, dict(zip(("x", "y"), q.start)), 1.0, bounds


def models():
    return ((kind, make) for kind in KINDS)
