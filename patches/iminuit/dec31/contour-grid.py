"""Since #1312, mncontour(interpolated > size) raises if a raw vertex is outside
the limits. Can the standard MnContours return a vertex one rounding step past a
limit, so that a legitimate bounded contour now raises?"""

import warnings
from math import expm1

import numpy as np
from iminuit import Minuit

cl = -expm1(-0.5)
rng = np.random.default_rng(20261230)
n_fit = 2000
n_raise = n_excess = n_linear = n_incomplete = n_other = n_output_outside = 0
worst = 0.0
first = None
for i in range(n_fit):
    a, c = rng.uniform(-3, 3, 2)
    # limits at random distances from the minimum, some inside the unit contour
    lo = np.array([a, c]) - rng.uniform(0.2, 1.6, 2)
    hi = np.array([a, c]) + rng.uniform(0.2, 1.6, 2)
    m = Minuit(lambda x, y: (x - a) ** 2 + (y - c) ** 2, a + 0.05, c - 0.05)  # noqa: B023
    m.limits = [(lo[0], hi[0]), (lo[1], hi[1])]
    m.migrad()
    if not m.valid:
        n_other += 1
        continue
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        raw = m.mncontour("x", "y", cl=cl, size=16).reshape(-1, 2)
        if len(raw) > 1 and np.array_equal(raw[0], raw[-1]):
            raw = raw[:-1]
        n_incomplete += len(raw) < 16
        ex = max(np.max(lo - raw, initial=0), np.max(raw - hi, initial=0))
        if ex > 0:
            n_excess += 1
            worst = max(worst, ex)
            if first is None:
                first = (
                    a,
                    c,
                    lo.tolist(),
                    hi.tolist(),
                    raw[np.any((raw < lo) | (raw > hi), axis=1)].tolist(),
                )
        try:
            out = m.mncontour("x", "y", cl=cl, size=16, interpolated=201)
        except RuntimeError:
            n_raise += 1
        else:
            n_output_outside += np.any((out < lo) | (out > hi))
        n_linear += any("linear interpolation" in str(x.message) for x in w)
print(f"fits: {n_fit}, not valid: {n_other}")
print(
    f"raw contour has a vertex outside the limits: {n_excess} (largest excess {worst:.3g})"
)
print(f"mncontour(interpolated=201) raised RuntimeError: {n_raise}")
print(f"fell back to linear interpolation with a warning: {n_linear}")
print(f"fewer than 16 raw points: {n_incomplete}")
print(f"returned outputs with a point outside the limits: {n_output_outside}")
print("first example:", first)
