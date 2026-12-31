import math
import os
import sys
from collections import Counter
from pathlib import Path

from analyze import cohort, rows


def track(source):
    out = {}
    with Path(source).open() as stream:
        for line in stream:
            v = line.split()
            if v[0] == "id":
                key = int(v[1])
            elif v[0] == "minos":
                side = "hi" if v[1] == "1" else "lo"
                out[key, side] = {"seed": list(map(float, v[6:])), "min": []}
            elif v[0] == "migrad":
                out[key, side]["min"].append(
                    (bool(int(v[1])), int(v[2]), float(v[3]), list(map(float, v[4:])))
                )
    return out


def scaled(p, row):
    x, y, *z = p
    t, unit, slope, bend = map(
        float, (row[k] for k in ("theta", "unit", "slope", "bend"))
    )
    return (math.cos(t) * y + math.sin(t) * (z[0] if z else 0)) / unit - (
        slope * x + bend * x * x
    ) / (1 + x * x)


def stable_descent_to_other(seed, row):
    x = seed[0]
    u0 = scaled(seed, row)
    cost, rate, barrier, skew = map(
        float, (row[k] for k in ("cost", "rate", "barrier", "skew"))
    )
    tilt = cost - rate * x * x

    def derivative(u):
        d = u * u - 1
        q = skew * u
        return (
            barrier * (4 * u * d * (1 + q + q * q) + d * d * skew * (1 + 2 * q))
            + tilt * (1 - u * u) / (1 + u * u) ** 2
        )

    return all(
        (1 - u0) * derivative(u0 + (1 - u0) * i / 200) <= 1e-8 for i in range(200)
    )


def main(path, action):
    wanted = {}
    control = []
    for a, b, c in rows(path):
        for side in ("hi", "lo"):
            group = cohort(a, b, c, side)
            if group == "bad_double":
                wanted[int(a["id"]), side] = b
            elif group == "good_double":
                control.append(int(a["id"]))
    if action == "select":
        print(*sorted(set(control) | {i for i, _ in wanted}), sep="\n")
        return
    directory = Path(os.getenv("BASIN_TRACE_DIRECTORY", "."))
    traces = {
        name: track(directory / (name + ".trace"))
        for name in (
            "float",
            "double",
            "double-flatstart",
            "double-closer",
            "double-bigger",
        )
    }
    for name, trace in traces.items():
        result = Counter()
        for key, row in wanted.items():
            seq = trace[key]
            samples = seq["min"]
            result["samples"] += len(samples)
            result["first valid"] += samples[0][0]
            result["first other basin"] += scaled(samples[0][-1], row) > 0.5
            result["first valid other basin"] += (
                samples[0][0] and scaled(samples[0][-1], row) > 0.5
            )
            result["any other basin"] += any(scaled(x[-1], row) > 0.5 for x in samples)
            result["any valid other basin"] += any(
                x[0] and scaled(x[-1], row) > 0.5 for x in samples
            )
            result["first other seed"] += scaled(seq["seed"], row) > -1.0
            result["monotone seed to +1"] += stable_descent_to_other(seq["seed"], row)
            result["monotone and first +1"] += (
                stable_descent_to_other(seq["seed"], row)
                and scaled(samples[0][-1], row) > 0.5
            )
            cost, rate, barrier, skew = map(
                float, (row[k] for k in ("cost", "rate", "barrier", "skew"))
            )
            result["negative curvature at -1"] += (
                4 * barrier * (1 - skew + skew**2)
                + (cost - rate * seq["seed"][0] ** 2) / 4
                < 0.0
            )
            result["last other basin"] += scaled(samples[-1][-1], row) > 0.5
            result["last valid"] += samples[-1][0]
            result["wrong branch then jump"] += scaled(
                samples[0][-1], row
            ) < 0.0 and any(scaled(x[-1], row) > 0.5 for x in samples[1:])
        print(name, dict(result))


if __name__ == "__main__":
    main(
        Path(os.environ["BASIN_REFERENCE"]),
        sys.argv[1] if len(sys.argv) > 1 else "report",
    )
