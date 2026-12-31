"""Check the three concrete two- and three-parameter contour examples."""

import math

from panel import FREE, boundary, call, score_poly, witness


def high_refit():
    def objective(x, y, z):
        u = z + 0.8 * x
        return (
            x * x
            + y * y
            + 4.0 * (u * u - 1.0) ** 2
            + (0.1 + x * x) * (0.5 + u / (1.0 + u * u))
        )

    def gap(x, y):
        return x * x + y * y

    return objective, (0.0, 0.0, -1.0), (0.1, 0.1, 0.1), (FREE, FREE, FREE), gap, 1.0


def verify():
    bad = call(witness())
    good_edge = call(boundary())
    good_profile = call(high_refit())
    assert len(bad[2]) == len(good_edge[2]) == len(good_profile[2]) == 8
    for case, original, label in (
        (witness(), bad, "wells"),
        (boundary(), good_edge, "boundary"),
        (high_refit(), good_profile, "high refit"),
    ):
        row = call(case, -0.01)
        print(
            label,
            "raw",
            original[4],
            "points/calls baseline and lower-only",
            len(original[2]),
            original[3][0],
            len(row[2]),
            row[3][0],
        )
    assert len(call(witness(), -0.01)[2]) < 8
    assert min(r[-1] for r in bad[4]) < 0.23
    assert call(boundary(), -0.01) == good_edge
    assert score_poly(boundary(), good_edge) < 0.001
    assert len(call(boundary(), -0.03, include_limits=True)[2]) < 8
    assert math.isclose(min(r[-1] for r in good_edge[4]), 0.36, abs_tol=0.001)
    assert call(high_refit(), -0.01) == good_profile
    assert score_poly(high_refit(), good_profile) < 0.001
    assert max(r[-1] for r in good_profile[4]) > 2.0
    assert len(call(high_refit(), 0.03)[2]) < 8


if __name__ == "__main__":
    verify()
