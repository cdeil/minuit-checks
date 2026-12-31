"""Smooth profile oracles based on sufficient statistics and strict convexity."""

import math
from dataclasses import dataclass

import numpy as np
from scipy.optimize import brentq

MODELS = ("binomial", "poisson-trend", "binomial-sinh")
UP = 0.5
CONTOUR_UP = -2 * UP * math.log(0.32)


def logit(success, failure):
    return math.log(success) - math.log(failure)


def softplus(x):
    return max(0.0, x) + math.log1p(math.exp(-abs(x)))


def logsumexp3(b):
    peak = abs(b)
    return peak + math.log1p(math.exp(-peak) + math.exp(-2 * peak))


BINOMIAL_CONSTRAINTS = ((1, 0, 0), (-1, 1, 0), (-2, 1, 1))


@dataclass(frozen=True)
class Fit:
    kind: str
    counts: tuple
    trials: tuple = ()

    @property
    def n(self):
        return len(self.center())

    @property
    def events(self):
        return sum(self.trials or self.counts)

    def center(self):
        if self.kind == "poisson-trend":
            mean = (self.counts[2] - self.counts[0]) / self.events
            slope = math.log((mean + math.sqrt(4 - 3 * mean**2)) / (2 * (1 - mean)))
            return (math.log(self.events) - logsumexp3(slope), slope)
        a, *others = [
            logit(k, n - k) for k, n in zip(self.counts, self.trials, strict=True)
        ]
        if self.kind == "binomial":
            return (a,)
        b, c = others
        return (a, math.asinh(b - a), b + c - 2 * a)

    def canonical(self, x, sinh=math.sinh):
        a = x[0]
        if self.kind == "binomial":
            return (a,)
        if self.kind == "poisson-trend":
            b = x[1]
            return (a - b, a, a + b)
        b = sinh(x[1])
        return (a, a + b, a - b + x[2])

    def fcn(self, dtype):
        counts = np.asarray(self.counts, dtype=dtype)
        trials = np.asarray(self.trials, dtype=dtype)
        zero = dtype(0)
        if self.kind == "poisson-trend":

            def evaluate(*parameters):
                eta = np.asarray(
                    self.canonical(tuple(map(dtype, parameters))), dtype=dtype
                )
                return float(np.sum(np.exp(eta) - counts * eta, dtype=dtype))

            return evaluate

        def evaluate(*parameters):
            eta = np.asarray(
                self.canonical(tuple(map(dtype, parameters)), sinh=np.sinh), dtype=dtype
            )
            return float(
                np.sum(trials * np.logaddexp(zero, eta) - counts * eta, dtype=dtype)
            )

        return evaluate

    def profile_params(self, fixed):
        center = self.center()
        if self.kind == "binomial":
            return (fixed[0],)
        if self.kind == "poisson-trend":
            if len(fixed) == 2:
                return fixed[0], fixed[1]
            if 1 in fixed:
                b = fixed[1]
                return math.log(self.events) - logsumexp3(b), b
            a = fixed[0]
            slope = math.asinh((self.counts[2] - self.counts[0]) / (2 * math.exp(a)))
            return a, slope
        if len(fixed) == 2:
            a = fixed[0]
            beta = fixed[1]
            eta2 = self.canonical(center)[2]
            return a, beta, eta2 - a + math.sinh(beta)
        ((index, value),) = fixed.items()
        target = math.sinh(value) if index == 1 else value
        con = BINOMIAL_CONSTRAINTS[index]
        # With one linear constraint c·eta=target in canonical coordinates,
        # the stationary fitted successes are k - lambda*c. Each nonzero c_i
        # imposes an open interval on lambda. Their intersection contains zero
        # because all binomial MLEs are interior.
        ranges = [
            sorted(((k - n) / c, k / c))
            for n, k, c in zip(self.trials, self.counts, con, strict=True)
            if c
        ]
        lower = math.nextafter(max(r[0] for r in ranges), math.inf)
        upper = math.nextafter(min(r[1] for r in ranges), -math.inf)

        def eta(lam):
            return [
                logit(k - lam * c, n - k + lam * c)
                for n, k, c in zip(self.trials, self.counts, con, strict=True)
            ]

        def constraint(lam):
            return math.fsum(c * q for c, q in zip(con, eta(lam), strict=True)) - target

        lam = brentq(constraint, lower, upper, xtol=2e-14)
        a, b, d = eta(lam)
        return a, math.asinh(b - a), b + d - 2 * a

    def gap(self, fixed):
        if not all(map(math.isfinite, fixed.values())):
            return math.inf
        try:
            eta = self.canonical(self.profile_params(fixed))
            fitted = self.canonical(self.center())
            if self.kind == "poisson-trend":
                # The score vanishes on the design, cancelling every linear term.
                return math.fsum(
                    math.exp(q) * (math.expm1(p - q) - (p - q))
                    for p, q in zip(eta, fitted, strict=True)
                )
            return math.fsum(
                n * (softplus(p) - softplus(q)) - k * (p - q)
                for n, k, p, q in zip(
                    self.trials, self.counts, eta, fitted, strict=True
                )
            )
        except (OverflowError, ValueError):
            return math.inf

    def endpoint(self, i, sign, target=UP):
        center = self.center()[i]

        def residual(value):
            return self.gap({i: value}) - target

        width = 0.25
        while residual(center + sign * width) < 0:
            width *= 2
        a, b = sorted((center, center + sign * width))
        root = brentq(residual, a, b, xtol=2e-13)
        if abs(residual(root)) > 2e-8:
            raise RuntimeError(f"Unverified root {self} {i} {sign}: {root}")
        return root
