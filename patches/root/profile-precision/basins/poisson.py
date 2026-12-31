"""Run the standalone profile trace using the original NumPy Poisson FCN."""

import argparse
import json
import sys

import numpy as np


def observations(seed):
    k = np.arange(30)
    return np.random.default_rng(seed).poisson(
        20 + 80 * np.exp(-0.5 * ((k - 15) / 3.0) ** 2)
    )


def poisson(seed, dtype=np.float32, stable=False):
    k = np.arange(30).astype(dtype)
    n = observations(seed).astype(dtype)

    def objective(b, s, mu, sig):
        lam = dtype(b) + dtype(s) * np.exp(
            dtype(-0.5) * ((k - dtype(mu)) / dtype(sig)) ** 2
        )
        if stable:
            positive = n > 0
            data, mean = n[positive], lam[positive]
            u = (mean - data) / data
            near = np.abs(u) < dtype(0.05)
            x = u[near]
            term = np.empty_like(u)
            term[near] = (
                x
                * x
                * (
                    dtype(0.5)
                    + x
                    * (
                        dtype(-1 / 3)
                        + x * (dtype(0.25) + x * (dtype(-0.2) + x * dtype(1 / 6)))
                    )
                )
            )
            moderate = ~near & (u > dtype(-0.5))
            term[moderate] = u[moderate] - np.log1p(u[moderate])
            small = ~near & ~moderate
            term[small] = u[small] - (np.log(mean[small]) - np.log(data[small]))
            return float(
                np.sum(data * term, dtype=dtype) + np.sum(lam[~positive], dtype=dtype)
            )
        return float(np.sum(lam - n * np.log(lam), dtype=dtype))

    return objective


def gradient(seed):
    k = np.arange(30)
    n = observations(seed)

    def evaluate(b, s, mu, sig):
        z = (k - mu) / sig
        shape = np.exp(-0.5 * z**2)
        signal = s * shape
        factor = 1 - n / (b + signal)
        return [
            factor.sum(),
            factor @ shape,
            factor @ (signal * z / sig),
            factor @ (signal * z**2 / sig),
        ]

    return evaluate


if __name__ == "__main__":
    import basin

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("seed", nargs="*", type=int)
    cli.add_argument("--gradient", action="store_true")
    cli.add_argument("--double", action="store_true")
    cli.add_argument("--stable", action="store_true")
    args = cli.parse_args()
    single = not args.double
    for seed in args.seed or range(100):
        print("SEED", seed, file=sys.stderr, flush=True)
        fn = poisson(seed, np.float32 if single else np.float64, stable=args.stable)
        result = basin.measure(fn, single, gradient(seed) if args.gradient else None)
        print(json.dumps([seed, result], allow_nan=False), flush=True)
