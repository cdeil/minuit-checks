"""Equivalent single-precision costs for the original likelihood sample."""

import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

from basins.poisson import observations, poisson
from likelihoods import make

VARIANTS = ("raw", "shifted", "stable", "initial")
MODELS = ("gauss", "expdecay", "poisson")


def log_gap(value, ratio):
    """Evaluate u - log(1 + u), using the separately known ratio for u near -1."""
    real = type(value)
    if abs(value) < real(0.05):
        series = real(0.25) + value * (real(-0.2) + value * real(1 / 6))
        return value**2 * (real(0.5) + value * (real(-1 / 3) + value * series))
    if value > real(-0.5):
        return value - np.log1p(value)
    return value - np.log(ratio)


def gaussian(seed, raw, start, variant, dtype):
    data = np.random.default_rng(seed).normal(1, 2, size=200).astype(dtype)
    if variant in ("stable", "shifted"):
        anchor_mu = data.mean(dtype=dtype)
        anchor_sigma = data.std(dtype=dtype)
        if variant == "shifted":
            return raw(anchor_mu, anchor_sigma)

        def centered(mu, sigma):
            sigma = dtype(sigma)
            d = (anchor_sigma - sigma) / sigma
            r = anchor_sigma / sigma
            shift = (dtype(mu) - anchor_mu) / sigma
            gap = log_gap(d * (dtype(2) + d), r**2)
            return float(dtype(len(data) / 2) * (shift**2 + gap))

        return centered

    anchor_mu, anchor_sigma = (dtype(v) for v in start.values())
    z = (data - anchor_mu) / anchor_sigma
    moment = np.mean(z * z, dtype=dtype) - dtype(1)
    mean = z.mean(dtype=dtype)

    def relative(mu, sigma):
        sigma = dtype(sigma)
        d = (anchor_sigma - sigma) / sigma
        r = (anchor_sigma / sigma) ** 2
        u = d * (dtype(2) + d)
        shift = (dtype(mu) - anchor_mu) / anchor_sigma
        gap = log_gap(u, r) + moment * u + r * shift * (shift - dtype(2) * mean)
        return float(dtype(len(data) / 2) * gap)

    return relative


def exponential(seed, raw, start, variant, dtype):
    x = np.linspace(0, 10, 40).astype(dtype)
    noise = np.random.default_rng(seed).normal(size=40)
    y = (5 * np.exp(-x / 2) + 1 + 0.1 * noise).astype(dtype)
    amp0, tau0, c0 = (dtype(v) for v in start.values())
    e0 = np.exp(-x / tau0)
    if variant != "initial":
        # Solve the two linear coefficients at the supplied starting tau.
        delta = e0 - e0.mean(dtype=dtype)
        amp0 = (delta @ (y - y.mean(dtype=dtype))) / (delta @ delta)
        c0 = y.mean(dtype=dtype) - amp0 * e0.mean(dtype=dtype)
    if variant == "shifted":
        return raw(amp0, tau0, c0)
    residual = y - (amp0 * e0 + c0)

    def relative(amp, tau, c):
        amp, tau, c = dtype(amp), dtype(tau), dtype(c)
        de = e0 * np.expm1((x / tau0) * ((tau - tau0) / tau))
        dm = ((amp - amp0) * e0 + amp * de) + (c - c0)
        return float(np.sum(dm * (dm - dtype(2) * residual), dtype=dtype) / dtype(0.01))

    return relative


def objective(kind, seed, variant, dtype=np.float32):
    raw, start, up, limits = make(kind, seed, dtype)
    if variant == "raw":
        return raw, start, up, limits
    if kind == "gauss":
        transformed = gaussian(seed, raw, start, variant, dtype)
    elif kind == "expdecay":
        transformed = exponential(seed, raw, start, variant, dtype)
    elif variant == "shifted":
        n = observations(seed).astype(dtype)
        n = n[n > 0]
        transformed = float(np.sum(n - n * np.log(n), dtype=dtype))
    else:
        stable = poisson(seed, dtype, stable=True)
        anchor = stable(*start.values()) if variant == "initial" else 0.0
        return lambda *v: stable(*v) - anchor, start, up, limits
    if variant == "shifted":
        return lambda *v: raw(*v) - transformed, start, up, limits
    return transformed, start, up, limits
