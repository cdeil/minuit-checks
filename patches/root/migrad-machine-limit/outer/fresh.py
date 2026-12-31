"""Check baseline parity and score status gains on the fresh smooth objectives."""

import argparse
import csv
import math
from collections import Counter
from pathlib import Path

NAMES = ("rotated quartic", "parabolic valley", "narrow well", "tanh valley")
DESIGN = (
    "id",
    "family",
    "offset",
    "precision",
    "up",
    "a",
    "b",
    "k",
    "w",
    "c",
    "s",
    "x0",
    "y0",
    "ex0",
    "ey0",
)


def covariance_ratios(row):
    a, b, k, w, c, s, x, y = [
        float(row[field]) for field in ("a", "b", "k", "w", "c", "s", "x", "y")
    ]
    u = c * x + s * y
    v = -s * x + c * y
    cxx, cxy, cyy = [float(row[field]) for field in ("cxx", "cxy", "cyy")]
    cuu = c * c * cxx + 2 * c * s * cxy + s * s * cyy
    cuv = c * s * (cyy - cxx) + (c * c - s * s) * cxy
    cvv = s * s * cxx - 2 * c * s * cxy + c * c * cyy
    # The entries below are the exact local Hessian divided by 2 Up, in (u, v).
    match row["family"]:
        case "0":
            huu, huv, hvv = a * (1 + 6 * k * u * u), 0.0, b * (1 + 6 * w * v * v)
        case "1":
            huu, huv, hvv = (
                a + 4 * b * k * k * u * u - 2 * b * k * (v - k * u * u),
                -2 * b * k * u,
                b,
            )
        case "2":
            huu, huv, hvv = (
                a + k * w * w * (w * w - 3 * u * u) / (u * u + w * w) ** 3,
                0.0,
                b,
            )
        case "3":
            t = math.tanh(u)
            dp = k * (1 - t * t)
            ddp = -2 * t * dp
            huu, huv, hvv = a + b * (dp * dp - (v - k * t) * ddp), -b * dp, b
        case _:
            raise ValueError(f"Unknown family {row['family']!r}")
    if huu <= 0 or huu * hvv <= huv * huv:
        return "indefinite", math.nan, math.nan
    if not math.isfinite(cuu):
        return "unavailable", math.nan, math.nan
    trace = cuu * huu + 2 * cuv * huv + cvv * hvv
    determinant = (cuu * cvv - cuv * cuv) * (huu * hvv - huv * huv)
    variance_max = (trace + math.sqrt(max(0.0, trace * trace - 4 * determinant))) / 2
    if variance_max <= 0:
        return "unavailable", math.nan, math.nan
    return "positive", determinant / variance_max, variance_max


def compare(base, variant, fits):
    accepted = 0
    gains = []
    with base.open() as old, variant.open() as new:
        paired = zip(
            csv.DictReader(old, delimiter="\t"),
            csv.DictReader(new, delimiter="\t"),
            strict=True,
        )
        observed = 0
        for a, b in paired:
            observed += 1
            if any(a[field] != b[field] for field in DESIGN):
                raise ValueError(f"Unpaired row {observed} in {base} and {variant}")
            if a["valid"] == "1":
                accepted += 1
                if a != b:
                    raise ValueError(
                        f"Previously valid row {observed} changed in {variant}"
                    )
            elif b["valid"] == "1":
                b["gap"] = float(b["gap"])
                b["old_gap"] = float(a["gap"])
                b["old_edm"] = float(a["edm"])
                b["hessian"], b["low"], b["high"] = covariance_ratios(b)
                b["shard"] = variant.name
                gains.append(b)
        if observed != fits:
            raise ValueError(f"Expected {fits} rows in {variant}, found {observed}")
    return accepted, gains


def summary(rows):
    counts = [
        sum(row["gap"] > cutoff for row in rows)
        for cutoff in (0.002, 0.01, 0.045, 0.1, 1.0)
    ]
    covariance = sum(row["low"] < 0.5 for row in rows)
    indefinite = sum(row["hessian"] == "indefinite" for row in rows)
    return (
        len(rows),
        *counts,
        covariance,
        indefinite,
        max((row["gap"] for row in rows), default=0.0),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory produced by run.sh")
    parser.add_argument("--fits", type=int, default=12000)
    args = parser.parse_args()

    print(
        "variant\tunchanged base-valid\tadded\tgap>0.002\tgap>0.01\tgap>0.045\tgap>0.1\tgap>1\t"
        "min variance ratio<0.5\tindefinite local Hessian\tmax gap"
    )
    for variant in ("retry", "verified", "capped"):
        unchanged = 0
        gains = []
        for strategy in (1, 2):
            for mode in (0, 1, 2):
                same, added = compare(
                    args.output / f"challenge-base-{strategy}-{mode}.tsv",
                    args.output / f"challenge-{variant}-{strategy}-{mode}.tsv",
                    args.fits,
                )
                unchanged += same
                gains.extend(added)
        print(variant, unchanged, *summary(gains), sep="\t")
        if gains:
            worst = max(gains, key=lambda row: row["gap"])
            print(
                "  Largest gap",
                worst["shard"],
                worst["id"],
                "old gap",
                worst["old_gap"],
                "new EDM",
                worst["edm"],
            )
            print(
                "  Covariance status counts",
                Counter(row["covariance"] for row in gains),
            )
        for family, label in enumerate(NAMES):
            print(
                f"  {label}",
                "",
                *summary([row for row in gains if row["family"] == str(family)]),
                sep="\t",
            )


if __name__ == "__main__":
    main()
