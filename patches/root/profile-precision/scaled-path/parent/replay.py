"""Replay explicit parent polishing modes alongside the pinned off run."""

import argparse
import json
import math
import os
import sys
from functools import partial

import numpy as np

sys.path.append(os.environ["MINUIT_SCALED_PATH"])
from _polish import run
from likeness import make_function


def models():
    make = make_function()
    for kind in ("gauss", "expdecay", "poisson"):
        yield kind, make


def rows(method, first, count, with_contours, budget, controls=False, double=False):
    if method.startswith("model"):
        from model import local

        if method in ("model-central", "model-calibrated"):
            local = partial(local, full=True, calibrated=method == "model-calibrated")
    else:
        local = None
    if controls:
        from controls import models as use_models
    else:
        use_models = models
    for kind, make in use_models():
        for seed in range(first, first + count):
            f, start, up, limits = make(
                kind, seed, np.float64 if double else np.float32
            )
            values = list(start.values())
            errors = [0.01 * abs(v) if abs(v) else 0.1 for v in values]
            bounds = [
                tuple(
                    x if x is not None else sign * math.inf
                    for x, sign in zip(limits.get(name, (None, None)), (-1, 1))
                )
                for name in start
            ]
            result = run(
                f,
                None,
                values,
                errors,
                bounds,
                0.0 if double else 1e-7,
                up,
                range(len(values)),
                (0, 1) if with_contours else None,
                1,
                True,
                None,
                -2 * up * math.log(0.32),
                method,
                budget,
                local,
            )
            yield [kind, seed, not double, *result]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "method",
        choices=(
            "none",
            "tight",
            "tightest",
            "simplex",
            "model",
            "model-migrad",
            "model-central",
            "model-calibrated",
        ),
    )
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--budget", type=int, default=240)
    parser.add_argument("--no-contours", action="store_true")
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--double", action="store_true")
    args = parser.parse_args()
    for row in rows(
        args.method,
        args.first,
        args.count,
        not args.no_contours,
        args.budget,
        args.controls,
        args.double,
    ):
        print(json.dumps(row, allow_nan=True))


if __name__ == "__main__":
    main()
