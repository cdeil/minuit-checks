"""Check high-precision derivatives and compare paired fit result tables."""
from __future__ import annotations

import argparse
import csv
from collections import Counter
from decimal import Decimal as D
from decimal import localcontext
from math import isfinite
from pathlib import Path


def sin_cos(q):
    """Taylor series at |q| <= 1, evaluated with the active decimal context."""
    sin_term = sin_q = q
    cos_term = cos_q = D(1)
    for k in range(1, 45):
        sin_term *= -q * q / ((2 * k) * (2 * k + 1))
        cos_term *= -q * q / ((2 * k - 1) * (2 * k))
        sin_q += sin_term
        cos_q += cos_term
    return sin_q, cos_q


def transform(q, scale, limits):
    if limits == 0:
        return q, D(1), D(0)
    if limits == 3:
        sin_q, cos_q = sin_cos(q)
        half_range = 3 * scale
        return half_range * sin_q, half_range * cos_q, -half_range * sin_q
    sign = 1 if limits == 1 else -1
    r = (1 + q * q).sqrt()
    return sign * (-3 * scale + r - 1), sign * q / r, sign / (r * r * r)


def derivative_reference(row):
    x, jx, j2x = transform(D(row["dx"]), D(2), int(row["limits"]))
    y, jy, j2y = transform(D(row["dy"]), D("0.5"), int(row["limits"]))
    u, v = x / 2 - D("0.3"), y / D("0.5") + D("0.15")
    gx = (2 * u + D("0.8") * v + u**3) / 2
    gy = (4 * v + D("0.8") * u + v**3) / D("0.5")
    hxx = jx * jx * (2 + 3 * u * u) / 4 + j2x * gx
    hyy = jy * jy * (4 + 3 * v * v) / D("0.25") + j2y * gy
    return dict(gx=jx * gx, gy=jy * gy, g2x=hxx, g2y=hyy,
                hxx=hxx, hxy=jx * D("0.8") * jy, hyy=hyy)


def read(path):
    with path.open(newline="") as file:
        return list(csv.DictReader(file))


def check_derivatives(path):
    with localcontext(prec=70):
        for row in read(path):
            reference = derivative_reference(row)
            error = max(abs(D(row[key]) - value) for key, value in reference.items())
            print(f'limits={row["limits"]} max_abs_error={error:.3g}')
            assert error < D("1e-12"), (row, reference)


KEY = ("sx", "sy", "quartic", "offset", "start_x", "start_y", "limits", "strategy", "derivatives", "hesse")
COUNTS = ("fcn", "grad", "g2", "hessian")
REFERENCE_COVARIANCE = {"cov_xx": 8 / 7.36, "cov_xy": -1.6 / 7.36, "cov_yy": 4 / 7.36}


def good_location(row):
    return (
        row["valid"] == "1"
        and abs(float(row["x"]) - 0.3) < 0.002
        and abs(float(row["y"]) + 0.15) < 0.002
        and float(row["excess"]) < 1e-5
        and isfinite(float(row["edm"]))
    )


def good_covariance(row):
    return (good_location(row) and row["cov_status"] == "3" and
            all(abs(float(row[key]) / exact - 1) < 0.02 for key, exact in REFERENCE_COVARIANCE.items()))


def summary(pairs):
    totals = Counter()
    for before, after in pairs:
        assert all(before[k] == after[k] for k in KEY), (before, after)
        totals["fits"] += 1
        totals["changed_rows"] += before != after
        for metric, good in (("location", good_location), ("covariance", good_covariance)):
            a, b = good(before), good(after)
            totals[f"{metric}_before"] += a
            totals[f"{metric}_after"] += b
            totals[f"{metric}_gained"] += b and not a
            totals[f"{metric}_lost"] += a and not b
        for k in COUNTS:
            totals[f"{k}_before"] += int(before[k])
            totals[f"{k}_after"] += int(after[k])
    return dict(totals)


def compare(before_path, after_path):
    pairs = list(zip(read(before_path), read(after_path), strict=True))
    assert len(pairs) == 11340
    for title, condition in (
        ("all", lambda row: True),
        ("ordinary scales", lambda row: float(row["sx"]) < 1e5),
        ("large scales", lambda row: float(row["sx"]) >= 1e5),
        ("no declined Hessians", lambda row: int(row["derivatives"]) < 5),
        ("declined Hessian, no G2", lambda row: row["derivatives"] == "5"),
        ("declined Hessian, explicit G2", lambda row: row["derivatives"] == "6"),
    ):
        print(title, summary((a, b) for a, b in pairs if condition(a)))
    print("by capability and operation (baseline sums)")
    for hesse in ("0", "1"):
        for d in range(7):
            rows = [a for a, _ in pairs if a["derivatives"] == str(d) and a["hesse"] == hesse]
            print(hesse, d, len(rows), sum(good_location(row) for row in rows),
                  sum(good_covariance(row) for row in rows),
                  *(sum(int(row[k]) for row in rows) for k in COUNTS))


def compare_workers(before_path, after_path):
    keys = ("width", "sign", "distance", "start", "preseed", "strategy")
    pairs = list(zip(read(before_path), read(after_path), strict=True))
    assert len(pairs) == 720
    assert all(all(a[key] == b[key] for key in keys) for a, b in pairs)

    def good(row):
        return (row["valid"] == "1" and abs(float(row["x_error"])) < 0.002
                and float(row["value"]) < 1e-5 and isfinite(float(row["edm"])))

    for label, select in (
        ("all", lambda row: True),
        ("boundary", lambda row: row["distance"] == "0"),
        ("interior", lambda row: row["distance"] != "0"),
        ("boundary with preseed", lambda row: row["distance"] == "0" and row["preseed"] == "1"),
        ("boundary without preseed", lambda row: row["distance"] == "0" and row["preseed"] == "0"),
    ):
        subset = [(a, b) for a, b in pairs if select(a)]
        print(label, "cases", len(subset), "changed", sum(a != b for a, b in subset))
        print("good before/after", sum(good(a) for a, _ in subset), sum(good(b) for _, b in subset),
              "gained", sum(good(b) and not good(a) for a, b in subset),
              "lost", sum(good(a) and not good(b) for a, b in subset))
        for field in ("actual_fcn", "reported_fcn", "grad"):
            print(field, sum(int(a[field]) for a, _ in subset), sum(int(b[field]) for _, b in subset))


def compare_wells(before_path, after_path):
    keys = ("sx", "sy", "offset", "start_x", "start_y", "limits", "strategy", "derivatives")
    pairs = list(zip(read(before_path), read(after_path), strict=True))
    assert len(pairs) == 13440
    assert all(all(a[key] == b[key] for key in keys) for a, b in pairs)

    def good(row):
        return (row["valid"] == "1" and float(row["excess"]) < 1e-5
                and abs(abs(float(row["x"])) - 1.) < 0.0025)

    print("cases", len(pairs), "changed", sum(a != b for a, b in pairs))
    print("good before/after", sum(good(a) for a, _ in pairs), sum(good(b) for _, b in pairs),
          "gained", sum(good(b) and not good(a) for a, b in pairs),
          "lost", sum(good(a) and not good(b) for a, b in pairs))
    for field in COUNTS:
        print(field, sum(int(a[field]) for a, _ in pairs), sum(int(b[field]) for _, b in pairs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--derivatives", type=Path)
    parser.add_argument("--workers", type=Path, nargs=2)
    parser.add_argument("--two-wells", type=Path, nargs=2)
    parser.add_argument("fit_tables", type=Path, nargs="*")
    args = parser.parse_args()
    if args.derivatives:
        check_derivatives(args.derivatives)
    if args.workers:
        compare_workers(*args.workers)
    if args.two_wells:
        compare_wells(*args.two_wells)
    if args.fit_tables:
        before, after = args.fit_tables
        compare(before, after)


if __name__ == "__main__":
    main()
