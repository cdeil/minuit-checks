"""Cross-check the signed widths in the native CSV with decimal arithmetic."""

import csv
import sys
from decimal import Decimal as D
from decimal import localcontext
from pathlib import Path


def reference():
    with localcontext(prec=65):
        # Positive minimizer. The opposite sign is its reflection.
        lo, hi = D(0), D(1)
        for _ in range(220):
            z = (lo + hi) / 2
            d = D(".94") - D(".02") * z - D(".999") * z**2
            t = max(0, min(1, 100 * d))
            g = 2 * z - (D(".02") + D("1.998") * z) * t**2 * (3 - 2 * t)
            if g > 0:
                hi = z
            else:
                lo = z
        assert 0 < t < 1 and abs(g) < D("1e-60")
        radius = (D(2) ** -11).sqrt()
        center = radius * z
        f = radius**2 * (z**2 + D(".01") * t**3 * (1 - t / 2))
        endpoint = (D(".30") + f).sqrt()
        assert endpoint > radius
        curvature = (
            2
            - D("1.998") * t**2 * (3 - 2 * t)
            + 600 * t * (1 - t) * (D(".02") + D("1.998") * z) ** 2
        )
        return center, endpoint, D(".60") / curvature


def check(path):
    center, endpoint, covariance = reference()
    small, large = endpoint - center, endpoint + center
    assert D("1.03") * small < D(".97") * large
    matched = 0
    with path.open() as stream:
        for record in csv.DictReader(stream):
            if record["case"] not in ("blind-left", "blind-right"):
                continue
            x = center if record["case"] == "blind-right" else -center
            for key, target in [
                ("true_x", x),
                ("true_cov", covariance),
                ("true_lower_dx", -endpoint - x),
                ("true_upper_dx", endpoint - x),
            ]:
                assert abs(D(record[key]) - target) < D("1e-13")
            matched += 1
    assert matched == 8
    print("Center and endpoint magnitudes", center, endpoint)
    print("Covariance at the exact minimum", covariance)
    print("Width magnitudes", small, large)
    print("Smallest possible worst relative error", center / endpoint)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    check(Path(sys.argv[1]))
