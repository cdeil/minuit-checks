"""Run native MIGRAD variants on the pinned paired models and controls."""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

source = Path(os.environ["MINUIT_SCALED_PATH"])
sys.path.extend(
    (str(source), str(Path(os.environ["MINUIT_RESEARCH"]) / "scaled-path/parent"))
)
from _native import run
from likeness import make_function

KINDS = ("gauss", "expdecay", "poisson")


def fit(make, kind, seed, mode, profiles=True, double=False):
    dtype = np.float64 if double else np.float32
    f, start, up, limits = make(kind, seed, dtype)
    values = list(start.values())
    errors = [0.01 * abs(v) if abs(v) else 0.1 for v in values]
    bounds = [
        tuple(
            x if x is not None else sign * math.inf
            for x, sign in zip(limits.get(name, (None, None)), (-1, 1))
        )
        for name in start
    ]
    return run(
        f,
        None,
        values,
        errors,
        bounds,
        0.0 if double else 1e-7,
        up,
        range(len(values)) if profiles else (),
        (0, 1) if profiles else None,
        1,
        True,
        None,
        -2 * up * math.log(0.32),
        *mode,
    )


def parse_mode(spec):
    fields = spec.split(",")
    return float(fields[0]), float(fields[1]), *(int(value) for value in fields[2:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", type=parse_mode)
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--double", action="store_true")
    parser.add_argument("--center-only", action="store_true")
    parser.add_argument("--kind", choices=KINDS)
    args = parser.parse_args()
    if args.controls:
        from controls import models

        targets = models()
    else:
        make = make_function()
        targets = (
            (kind, make) for kind in KINDS if args.kind is None or kind == args.kind
        )
    for kind, factory in targets:
        for seed in range(args.first, args.first + args.count):
            row = fit(factory, kind, seed, args.mode, not args.center_only, args.double)
            print(json.dumps([kind, seed, not args.double, *row]))


if __name__ == "__main__":
    main()
