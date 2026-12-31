"""Replay the original fits and record the coordinates returned by MINOS and MnContours."""

import argparse
import json
import os
import platform
import warnings
from pathlib import Path

import iminuit
import numpy as np
import scipy
from objectives import MODELS, VARIANTS, objective


def collect(kind, seed, variant):
    cost, start, up, limits = objective(kind, seed, variant)
    m = iminuit.Minuit(cost, *start.values(), name=tuple(start))
    m.errordef = up
    m.precision = 1.0e-7
    for name, bounds in limits.items():
        m.limits[name] = bounds
    m.migrad()
    parent = [m.valid, m.fval, m.fmin.edm, list(m.values), list(m.errors)]
    fit_calls = m.nfcn
    sides, new_minima, points = {}, [], []
    minos_calls = contour_calls = 0
    if m.valid:
        m.minos()
        minos_calls = m.nfcn - fit_calls
        for name, result in m.merrors.items():
            for side in ("lower", "upper"):
                key = f"{name}.{side}"
                if getattr(result, side + "_valid"):
                    sides[key] = getattr(result, side)
                if getattr(result, side + "_new_min"):
                    new_minima.append(key)
        points = m.mncontour(0, 1, cl=0.68, size=8).tolist()
        contour_calls = m.nfcn - fit_calls - minos_calls
    calls = [fit_calls, minos_calls, contour_calls]
    return [kind, seed, variant, parent, sides, points, calls, new_minima]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--first", type=int, default=0)
    cli.add_argument("--count", type=int, default=100)
    cli.add_argument("--models", nargs="+", choices=MODELS, default=MODELS)
    cli.add_argument("--variants", nargs="+", choices=VARIANTS, default=VARIANTS)
    args = cli.parse_args()
    if args.first < 0 or args.count < 1:
        cli.error("Specify a nonnegative first seed and a positive seed count")
    binding = Path(iminuit.__file__).resolve().parents[1]
    if binding != Path(os.environ["PYTHONPATH"]).resolve():
        raise ValueError(f"Unexpected binding at {binding}")
    print(
        platform.platform(),
        platform.python_version(),
        iminuit.__version__,
        np.__version__,
        scipy.__version__,
        binding,
        flush=True,
    )
    with warnings.catch_warnings(), args.output.open("w") as stream:
        warnings.filterwarnings("ignore", category=RuntimeWarning)
        for kind in args.models:
            print(kind, args.first, args.count, ",".join(args.variants), flush=True)
            for seed in range(args.first, args.first + args.count):
                for variant in args.variants:
                    row = collect(kind, seed, variant)
                    print(
                        json.dumps(row, allow_nan=False, separators=(",", ":")),
                        file=stream,
                    )


if __name__ == "__main__":
    main()
