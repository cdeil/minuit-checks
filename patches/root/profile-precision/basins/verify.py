"""Cross-check traced Poisson fits against the 100 corresponding iminuit runs."""

import argparse
import json
from pathlib import Path

NAMES = ("b", "s", "mu", "sig")


def verify(trace, iminuit):
    expected = {}
    with iminuit.open() as stream:
        for model, seed, parent, sides, *_ in map(json.loads, stream):
            if model == "poisson" and seed < 100:
                if seed in expected:
                    raise ValueError(f"{iminuit} repeats {seed}")
                expected[seed] = parent, sides
    if set(expected) != set(range(100)):
        raise ValueError(f"Missing Poisson fits in {iminuit}")
    count = sides = good = 0
    with trace.open() as stream:
        for seed, row in map(json.loads, stream):
            parent, reference = expected.pop(seed)
            if parent[0] != row["valid"]:
                raise ValueError(f"Parent validity differs on {seed}")
            if parent[0]:
                if (parent[1], parent[3], parent[4]) != (
                    row["fval"],
                    row["center"],
                    row["errors"],
                ):
                    raise ValueError(f"Parent differs on {seed}")
                count += 1
            endpoints = {}
            for index, direction, ok, x, *_ in row["sides"]:
                key = NAMES[index] + (".upper" if direction > 0 else ".lower")
                if key in endpoints:
                    raise ValueError(f"Duplicate side on {seed}")
                endpoints[key] = (ok, x)
                sides += 1
                good += ok
                if ok != (key in reference) or (
                    ok and parent[3][index] + reference[key] != x
                ):
                    raise ValueError(f"Different {key} endpoint on {seed}")
            if len(endpoints) != 8 * int(parent[0]):
                raise ValueError(f"Unexpected number of sides on {seed}")
    if expected:
        raise ValueError(f"Incomplete trace {trace}")
    print(
        f"{count}/100 parents valid, {good}/{sides} sides valid, all flags and endpoints reproduced"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("trace", type=Path)
    cli.add_argument("iminuit", type=Path)
    args = cli.parse_args()
    verify(args.trace, args.iminuit)
