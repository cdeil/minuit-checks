"""Count paired MINOS sides, including successful sides of incomplete intervals.

Read the full-precision traces written by ../traces.py for float and double.
With --levels, independently profile each accepted float endpoint.
"""

import argparse
import json
import math
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from check_levels import conditional
from traces import complete

PARAMETERS = {
    "gauss": ["mu", "sigma"],
    "expdecay": ["amp", "tau", "c"],
    "poisson": ["b", "s", "mu", "sig"],
}


def read(path, count):
    data = {}
    with path.open() as stream:
        for record in stream:
            kind, seed, parent, sides, points, calls = json.loads(record)
            key = kind, seed
            if key in data or (not parent[0] and (sides or points)):
                raise ValueError(f"Bad fit in {path} at {key}")
            if len(parent[3]) != len(PARAMETERS[kind]) or calls <= 0:
                raise ValueError(f"Wrong fit dimension or count at {key}")
            for name in sides:
                variable, sign = name.split(".")
                if variable not in PARAMETERS[kind] or sign not in ("lower", "upper"):
                    raise ValueError(name)
            data[key] = parent, sides, complete(points), calls
    if data.keys() != {(k, i) for k in PARAMETERS for i in range(count)}:
        raise ValueError(f"Incomplete run {path}")
    return data


def summarize(directory, variants, count, levels):
    def load(precision):
        return {
            name: read(directory / f"traces-{precision}-{count}-{name}.jsonl", count)
            for name in variants
        }

    single, double = load("float"), load("double")
    totals = {name: Counter() for name in variants}
    maxima = {name: Counter() for name in variants}
    for key in single["base"]:
        kind, seed = key
        old = single["base"][key][1]
        profile = lru_cache(None)(conditional(kind, seed)) if levels else None
        for variant in variants:
            counts, worst = totals[variant], maxima[variant]
            fit, sides, contour, calls = single[variant][key]
            reference, targets, _, _ = double[variant][key]
            counts["parents"] += bool(fit[0])
            counts["calls"] += calls
            counts["contours"] += contour
            counts["sides"] += len(sides)
            for i, parameter in enumerate(PARAMETERS[kind]):
                lower, upper = parameter + ".lower", parameter + ".upper"
                counts["intervals"] += lower in sides and upper in sides
                for name in (lower, upper):
                    if name not in sides:
                        continue
                    new = name not in old
                    category = "new" if new else "shared"
                    if name not in targets:
                        counts["no_double"] += 1
                        continue
                    width = targets[name]
                    x = fit[3][i] + sides[name]
                    target = reference[3][i] + width
                    if not math.isfinite(x + target) or not width * sides[name] > 0:
                        raise ValueError((variant, key, name, x, target))
                    delta = abs((x - target) / width)
                    worst[category + "_position"] = max(
                        worst[category + "_position"], delta
                    )
                    counts["different_from_double"] += delta > 0.03
                    if profile is not None:
                        value = float(profile(parameter, x))
                        left = float(profile(parameter, x - 0.03 * width))
                        right = float(profile(parameter, x + 0.03 * width))
                        if not all(map(math.isfinite, (value, left, right))):
                            raise ValueError((variant, key, name, value))
                        error = abs(value - 1)
                        worst[category + "_level"] = max(
                            worst[category + "_level"], error
                        )
                        counts[category + "_bad_level"] += error > 0.03
                        counts[category + "_bad_bracket"] += not left < 1 < right
                        if error > 0.03 or not left < 1 < right:
                            print(
                                variant,
                                key,
                                name,
                                category,
                                left,
                                value,
                                right,
                                flush=True,
                            )
            for other in variants:
                if other == variant:
                    continue
                other_sides = single[other][key][1].keys()
                counts["missing_vs_" + other] += len(other_sides - sides.keys())
    for name in variants:
        print(name, dict(totals[name]), dict(maxima[name]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("variants", nargs="+")
    parser.add_argument("--count", type=int, default=2000)
    parser.add_argument("--levels", action="store_true")
    args = parser.parse_args()
    if args.count < 1:
        parser.error("--count must be positive")
    summarize(
        args.directory,
        list(dict.fromkeys(["base", *args.variants])),
        args.count,
        args.levels,
    )
