"""Score returned coordinates without Minuit and without the float32 reformulations."""

import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_levels import deviance


class Profile:
    def __init__(self, kind, seed):
        rng = np.random.default_rng(seed)
        self.names = {
            "gauss": ("mu", "sigma"),
            "expdecay": ("amp", "tau", "c"),
            "poisson": ("b", "s", "mu", "sig"),
        }[kind]
        self.up = 1.0 if kind == "expdecay" else 0.5
        self.kind = kind
        self.seed = seed
        if kind == "gauss":
            y = rng.normal(1, 2, size=200)
            self.size = y.size
            self.center = np.array([y.mean(), y.std()])
            self.fmin = 0.0
            return
        if kind == "expdecay":
            self.x = np.linspace(0, 10, 40)
            self.y = 5 * np.exp(-self.x / 2) + 1 + 0.1 * rng.normal(size=40)
            self.center = np.array([4.0, 1.5, 0.5])
            self.lower = np.array([-np.inf, 0.1, -np.inf])
            self.upper = np.full(3, np.inf)
        else:
            self.x = np.arange(30)
            self.y = rng.poisson(20 + 80 * np.exp(-0.5 * ((self.x - 15) / 3.0) ** 2))
            self.center = np.array([15.0, 60.0, 14.0, 4.0])
            self.lower = np.array([0.0, 0.0, -np.inf, 0.5])
            self.upper = np.array([np.inf, np.inf, np.inf, 10.0])
            self.saturated = math.fsum(n - n * math.log(n) for n in self.y if n)
        self.fmin, self.center = self.optimize((), ())

    def residual(self, p):
        if self.kind == "expdecay":
            amp, tau, c = p
            e = np.exp(-self.x / tau)
            return 10 * (amp * e + c - self.y), 10 * np.column_stack(
                (e, amp * e * self.x / tau**2, np.ones_like(e))
            )
        b, s, mu, sig = p
        z = (self.x - mu) / sig
        e = np.exp(-0.5 * z**2)
        r, d = deviance(self.y, b + s * e)
        return r, d[:, None] * np.column_stack(
            (np.ones_like(e), e, s * e * z / sig, s * e * z**2 / sig)
        )

    def optimize(self, fixed, coords):
        mask = np.ones(len(self.names), dtype=bool)
        mask[list(fixed)] = False
        p = self.center.copy()
        p[list(fixed)] = coords
        if np.any((p < self.lower) | (p > self.upper)):
            raise ValueError((self.kind, self.seed, fixed, coords, "outside bounds"))
        if self.kind == "expdecay" and fixed == (0, 1):
            amp, tau = coords
            p[2] = np.mean(self.y - amp * np.exp(-self.x / tau))
            r, _ = self.residual(p)
            return float(r @ r), p

        def evaluate(v):
            p[mask] = v
            return self.residual(p)

        fit = least_squares(
            lambda v: evaluate(v)[0],
            p[mask],
            jac=lambda v: evaluate(v)[1][:, mask],
            bounds=(self.lower[mask], self.upper[mask]),
            x_scale="jac",
            ftol=3e-15,
            xtol=3e-15,
            gtol=3e-15,
            max_nfev=200,
        )
        if (
            not fit.success
            or np.any(fit.active_mask)
            or np.any(np.abs(fit.grad) > 1e-5 * np.linalg.norm(fit.jac, axis=0))
        ):
            raise ValueError(
                (self.kind, self.seed, fixed, coords, fit.message, fit.grad)
            )
        p[mask] = fit.x
        if self.kind == "poisson":
            # Use the original mathematical cost in double precision for the score.
            b, s, mu, sig = p
            mean = b + s * np.exp(-0.5 * ((self.x - mu) / sig) ** 2)
            nll = math.fsum(
                lam - n * math.log(lam) for n, lam in zip(self.y, mean, strict=True)
            )
            value = nll - self.saturated
            if not math.isclose(value, fit.cost, abs_tol=8e-12, rel_tol=0):
                raise ValueError((self.kind, self.seed, fixed, coords, value, fit.cost))
        else:
            value = float(2 * fit.cost)
        return value, p

    def value(self, p):
        if self.kind == "gauss":
            mu, sigma = p
            mu0, sigma0 = self.center
            gap = 2 * math.log(sigma / sigma0) + (sigma0 / sigma) ** 2 - 1
            return float(self.size / 2 * (gap + ((mu - mu0) / sigma) ** 2))
        r, _ = self.residual(p)
        return float(self.up * (r @ r))

    def delta(self, fixed, coords):
        if self.kind != "gauss":
            f, _ = self.optimize(fixed, coords)
            return (f - self.fmin) / self.up
        mu0, sigma0 = self.center
        if fixed == (0,):
            return self.size * math.log1p(((coords[0] - mu0) / sigma0) ** 2)
        if fixed == (1,):
            return self.value((mu0, coords[0])) / self.up
        return self.value(coords) / self.up
