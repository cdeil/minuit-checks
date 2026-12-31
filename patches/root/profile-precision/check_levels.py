"""Independently profile saved likelihood endpoints in double precision."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares


def deviance(observed, expected):
    """Signed square root of twice Poisson deviance, and its derivative w.r.t. the mean."""
    if np.any(expected <= 0):
        raise ValueError("Nonpositive mean")
    r = np.sqrt(2 * expected)
    derivative = 1 / r
    pos = observed > 0
    n = observed[pos]
    u = (expected[pos] - n) / n
    close = np.abs(u) < 1.0e-4
    z = u[close]
    value = np.empty_like(u)
    value[close] = z * np.sqrt(n[close] * (1 + z * (-2 / 3 + z * (0.5 - 0.4 * z))))
    d = u[~close]
    value[~close] = np.sign(d) * np.sqrt(2 * n[~close] * (d - np.log1p(d)))
    r[pos] = value
    derivative[pos] = np.divide(
        u / (1 + u), value, out=1 / np.sqrt(n), where=value != 0
    )
    return r, derivative


def conditional(kind, seed):
    """Return profiled changes in units of Up. These routines do not import Minuit."""
    rng = np.random.default_rng(seed)
    if kind == "gauss":
        data = rng.normal(1, 2, size=200)
        mean, sigma = data.mean(), data.std()

        def gaussian(name, x):
            if name == "mu":
                return len(data) * np.log1p(((mean - x) / sigma) ** 2)
            if name == "sigma":
                return len(data) * (2 * np.log(x / sigma) + (sigma / x) ** 2 - 1)
            raise KeyError(name)

        return gaussian

    if kind == "expdecay":
        k = np.linspace(0, 10, 40)
        data = 5 * np.exp(-k / 2) + 1 + 0.1 * rng.normal(size=40)
        start = np.array([4.0, 1.5, 0.5])
        lower = np.array([-np.inf, 0.1, -np.inf])
        upper = np.full(3, np.inf)
        names = ("amp", "tau", "c")

        def residual(p):
            a, t, c = p
            e = np.exp(-k / t)
            return 10 * (a * e + c - data), 10 * np.column_stack(
                (e, a * e * k / t**2, np.ones_like(k))
            )
    elif kind == "poisson":
        k = np.arange(30)
        data = rng.poisson(20 + 80 * np.exp(-0.5 * ((k - 15) / 3.0) ** 2))
        start = np.array([15.0, 60.0, 14.0, 4.0])
        lower = np.array([0.0, 0.0, -np.inf, 0.5])
        upper = np.array([np.inf, np.inf, np.inf, 10.0])
        names = ("b", "s", "mu", "sig")

        def residual(p):
            b, s, mu, sig = p
            z = (k - mu) / sig
            e = np.exp(-0.5 * z * z)
            r, d = deviance(data, b + s * e)
            return r, d[:, None] * np.column_stack(
                (np.ones_like(k), e, s * e * z / sig, s * e * z * z / sig)
            )
    else:
        raise KeyError(kind)

    def minimize(x, fixed=None):
        mask = (
            np.arange(x.size) != fixed
            if fixed is not None
            else np.ones(x.size, dtype=bool)
        )

        def evaluate(values):
            p = x.copy()
            p[mask] = values
            return residual(p)

        optimum = least_squares(
            lambda v: evaluate(v)[0],
            x[mask],
            jac=lambda v: evaluate(v)[1][:, mask],
            bounds=(lower[mask], upper[mask]),
            x_scale="jac",
            ftol=3e-15,
            xtol=3e-15,
            gtol=3e-15,
            max_nfev=200,
        )
        # Exclude a failed or constrained optimum from this local reference.
        if (
            not optimum.success
            or np.any(optimum.active_mask)
            or np.max(np.abs(optimum.grad) / np.linalg.norm(optimum.jac, axis=0))
            > 1.0e-5
        ):
            raise ValueError((kind, seed, fixed, optimum.message, optimum.grad))
        p = x.copy()
        p[mask] = optimum.x
        return float(2 * optimum.cost), p

    fmin, center = minimize(start)

    def profile(name, value):
        idx = names.index(name)
        p = center.copy()
        p[idx] = value
        if not lower[idx] < value < upper[idx]:
            raise ValueError((kind, seed, name, value))
        return minimize(p, idx)[0] - fmin

    return profile


def load(path):
    rows = json.loads(path.read_text())
    indexed = {tuple(row[:3]): row for row in rows}
    if not indexed or len(rows) != len(indexed):
        raise ValueError(f"{path}: expected distinct intervals")
    return indexed


def check(path, base=None):
    trial = load(path)
    if base:
        original = load(base)
        common = original.keys() & trial.keys()
        changed = sum(original[key] != trial[key] for key in common)
        lost = len(original) - len(common)
        print(
            path.name,
            "shared",
            len(common),
            "changed",
            changed,
            "lost",
            lost,
            "added",
            len(trial) - len(common),
            flush=True,
        )
        if changed or lost:
            raise ValueError("An existing interval changed or disappeared")
        rows = [row for key, row in trial.items() if key not in original]
        if not rows:
            return
    else:
        rows = trial.values()
    seen = set()
    counts = Counter()
    maxima = Counter()
    last, prof = None, None
    for kind, seed, name, _, _, center, lo, hi, ref, rlo, rhi in rows:
        key = kind, seed, name
        if key in seen or not (lo < 0 < hi and rlo < 0 < rhi):
            raise ValueError(key)
        seen.add(key)
        if last != (kind, seed):
            last = kind, seed
            prof = conditional(*last)
        counts[kind] += 1
        for direction, delta, scale in [(-1, lo, rlo), (1, hi, rhi)]:
            x = center + delta
            y = ref + scale
            width = 0.03 * scale
            if direction * scale <= 0:
                raise ValueError(key)
            inside, level, outside, reference = (
                prof(name, a) for a in (x - width, x, x + width, y)
            )
            if not np.all(np.isfinite([inside, level, outside, reference])):
                raise ValueError(key)
            if abs(level - 1) > 0.03:
                counts[kind + "_level_misses"] += 1
                print("level", key, direction, float(level))
            if not inside < 1 < outside:
                counts[kind + "_bad_bracket"] += 1
                print("bracket", key, direction, inside, level, outside)
            maxima[kind + "_level"] = max(maxima[kind + "_level"], abs(level - 1))
            maxima[kind + "_double_level"] = max(
                maxima[kind + "_double_level"], abs(reference - 1)
            )
    if not seen:
        raise ValueError("No matching intervals")
    print(path.name, dict(counts), {k: float(v) for k, v in maxima.items()}, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    parser.add_argument(
        "--base",
        type=Path,
        help="Verify all previously valid rows and profile only the additional ones",
    )
    args = parser.parse_args()
    for path in args.files:
        check(path, args.base)
