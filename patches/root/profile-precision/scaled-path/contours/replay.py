"""Replay contour-only fits with independent counter, profiling oracles and optional trace markers."""

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from _trial import run

path_dir = Path(os.environ["MINUIT_SCALED_PATH"])
sys.path.append(str(path_dir))
from likeness import make_function


def records(
    first,
    count,
    kinds,
    precisions,
    points=8,
    pair=(0, 1),
    strategy=1,
    import_parent=False,
):
    make = make_function()
    for kind in kinds:
        for seed in range(first, first + count):
            for formal, dtype, precision in (
                (True, np.float32, 1e-7),
                (False, np.float64, 0.0),
            ):
                if ("float" if formal else "double") not in precisions:
                    continue
                f, start, up, limits = make(kind, seed, dtype)
                values = list(start.values())
                errors = [0.01 * abs(v) if abs(v) else 0.1 for v in values]
                bounds = [
                    tuple(
                        (value if value is not None else sign * math.inf)
                        for value, sign in zip(limits.get(name, (None, None)), (-1, 1))
                    )
                    for name in start
                ]
                if "MINUIT_CONTOUR_TRACE" in os.environ:
                    print("case", kind, seed, formal, file=sys.stderr, flush=True)
                level = -2 * up * math.log(0.32)
                reference = (
                    make(kind, seed, np.float64)[0]
                    if formal and import_parent
                    else None
                )
                yield [
                    kind,
                    seed,
                    formal,
                    *run(
                        f,
                        None,
                        values,
                        errors,
                        bounds,
                        precision,
                        up,
                        (),
                        pair,
                        strategy,
                        True,
                        reference,
                        level,
                        points,
                    ),
                ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--first", type=int, default=0)
    parser.add_argument("--kinds", nargs="+", default=("gauss", "expdecay", "poisson"))
    parser.add_argument("--precisions", nargs="+", default=("float", "double"))
    parser.add_argument("--points", type=int, default=8)
    parser.add_argument("--pair", nargs=2, type=int, default=(0, 1))
    parser.add_argument("--strategy", type=int, default=1)
    parser.add_argument("--import-parent", action="store_true")
    args = parser.parse_args()
    for row in records(
        args.first,
        args.count,
        args.kinds,
        args.precisions,
        args.points,
        args.pair,
        args.strategy,
        args.import_parent,
    ):
        print(json.dumps(row, allow_nan=True))
