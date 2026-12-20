"""Reproduce the bounded contour plot. Print the public plot fixture to stdout."""

import json
from math import expm1

import numpy as np
from iminuit import Minuit
from scipy.interpolate import CubicSpline


def example(bound: float) -> dict:
    def cost(x, y):
        return x**2 + y**2

    m = Minuit(cost, 0.0, 0.0)
    m.limits = [(-bound, bound), (-bound, bound)]
    m.migrad()
    assert m.valid
    # chi-square CDF for two parameters at a cost rise of one.
    cl = -expm1(-0.5)
    raw = m.mncontour("x", "y", cl=cl, size=16)
    smooth = m.mncontour("x", "y", cl=cl, size=16, interpolated=201)
    np.testing.assert_array_equal(raw[0], raw[-1])
    assert np.max(abs(raw)) <= bound + 1e-12
    t = np.linspace(0, 1, len(raw))
    s = np.linspace(0, 1, 201)
    np.testing.assert_allclose(
        smooth, CubicSpline(t, raw, bc_type="periodic")(s), rtol=0, atol=1e-12
    )
    linear = np.column_stack([np.interp(s, t, col) for col in raw.T])
    assert np.max(abs(linear)) <= bound + 1e-12

    def summary(points):
        excess = np.max(abs(points), axis=1) - bound
        # The confidence region is the intersection of a unit disk and a box.
        scale = np.maximum(
            np.linalg.norm(points, axis=1), np.max(abs(points), axis=1) / bound
        )
        return {
            "outside": int(np.count_nonzero(excess > 1e-12)),
            "peak": round(float(np.max(abs(points))), 9),
            "deviation": round(float(np.max(abs(scale - 1))), 9),
        }

    return {
        "bound": bound,
        "raw": raw.round(9).tolist(),
        "cubic": smooth.round(9).tolist(),
        "stats": {
            key: summary(p)
            for key, p in zip(
                ("raw", "cubic", "linear"), (raw, smooth, linear), strict=True
            )
        },
    }


if __name__ == "__main__":
    print(json.dumps([example(b) for b in (0.25, 0.75, 1.5)], allow_nan=False))
