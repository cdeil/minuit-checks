"""Reproduce the two contour experiments and classify bound violations.

Run against the baseline, the rounding fix, and the incomplete contour fix.
The grid fixes independent inputs; counter totals can vary across platforms.
"""

import argparse
from collections import Counter
from math import expm1
import warnings

import numpy as np
from iminuit import Minuit


def run(unit_level):
    rng = np.random.default_rng(20261230 if unit_level else 7)
    cl = -expm1(-0.5) if unit_level else None
    interpolated = 201 if unit_level else 50
    counts = Counter()
    material = []
    raw_material = []
    for trial in range(2000):
        if unit_level:
            center = rng.uniform(-3, 3, 2)
            lower = center - rng.uniform(0.2, 1.6, 2)
            upper = center + rng.uniform(0.2, 1.6, 2)
            xlim, ylim = zip(lower, upper, strict=True)
            start = center + [0.05, -0.05]
        else:
            center = rng.uniform(-1, 1, 2)
            xlim = center[0] + np.array(
                [-rng.uniform(0.2, 1.6), rng.uniform(0.2, 1.6)]
            )
            ylim = (-np.inf, np.inf)
            if trial % 2:
                ylim = center[1] + np.array(
                    [-rng.uniform(0.2, 1.6), rng.uniform(0.2, 1.6)]
                )
            start = center + [0.1 * (trial % 2), 0.0]

        def cost(x, y):
            return (x - center[0]) ** 2 + (y - center[1]) ** 2

        m = Minuit(cost, x=start[0], y=start[1])
        m.limits["x"] = xlim
        m.limits["y"] = ylim
        m.migrad()
        counts["invalid fits"] += not m.valid
        lower, upper = np.array([xlim, ylim]).T
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            raw = m.mncontour("x", "y", size=16, cl=cl).reshape(-1, 2)
            closed = len(raw) > 1 and np.array_equal(raw[0], raw[-1])
            counts["incomplete raw contours"] += len(raw) - int(closed) < 16
            counts["incomplete warnings"] += any(
                "Incomplete contour" in str(w.message) for w in caught
            )
            excess = np.maximum(lower - raw, raw - upper)
            maximum = np.max(excess, initial=0).item()
            counts["raw contours outside either limit"] += maximum > 0
            if maximum > 1e-12:
                raw_material.append((trial, maximum))

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                points = m.mncontour(
                    "x", "y", size=16, cl=cl, interpolated=interpolated
                ).reshape(-1, 2)
            except RuntimeError as err:
                if "outside parameter limits" not in str(err):
                    raise
                counts["limit exceptions"] += 1
                continue
        excess = np.maximum(lower - points, points - upper)
        counts["returned contours outside x limits"] += np.any(excess[:, 0] > 0)
        counts["returned contours outside either limit"] += np.any(excess > 0)
        if np.max(excess, initial=0) > 1e-12:
            material.append((trial, np.max(excess).item()))

    for label, count in counts.items():
        print(f"{label} = {count}")
    print(f"material raw violations = {raw_material}")
    print(f"material returned violations = {material}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--unit-level", action="store_true", help="use the seed-20261230 grid")
    run(parser.parse_args().unit_level)
