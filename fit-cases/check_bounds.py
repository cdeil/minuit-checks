"""Separate changes in the limit transforms from the effects of updating all of ROOT."""

import argparse
import math
from collections import Counter
from pathlib import Path

import numpy as np

from bounded.fixtures import suite
from publish import EXTRA, POLICIES, load

VARIANTS = ("release642", "old-limits", "one-sided", "base")


def violations(case, point):
    """Report one distance per violated coordinate, in units of the spacing at its bound."""
    for x, (lo, hi) in zip(point, case.bounds, strict=True):
        kind = "one" if lo is None or hi is None else "two"
        if lo is not None and x < lo:
            yield kind, float((lo - x) / math.ulp(lo))
        if hi is not None and x > hi:
            yield kind, float((x - hi) / math.ulp(hi))


def evaluate(rows, fixtures, reference):
    totals = Counter()
    for key, row in rows.items():
        trial, baseline = row["success"], reference[key]["success"]
        totals["pass"] += trial
        totals["gain"] += trial and not baseline
        totals["loss"] += baseline and not trial
        totals["nfcn"] += row["nfcn"]
        totals["ngrad"] += row["ngrad"]
        totals["outside"] += row["outside"]
        totals["affected"] += row["outside"] > 0
        totals["nonfinite"] += row["nonfinite"]
        if row["selected"] is None:
            continue
        x = row["attempts"][row["selected"]]["x"]
        case = fixtures[row["case"]]
        distances = list(violations(case, x))
        if bool(distances) == bool(row["validation_calls"]):
            raise ValueError(f"{key} inconsistent feasibility")
        if not distances:
            continue
        totals["returned"] += 1
        totals["valid"] += row["valid"]
        totals["ulps"] = max(totals["ulps"], *(d[1] for d in distances))
        kinds = {kind for kind, _ in distances}
        for kind in kinds:
            totals[kind] += 1
        # Diagnostic only. Do not repair the point in the official score.
        projected = np.array(
            [
                min(
                    hi if hi is not None else math.inf,
                    max(lo if lo is not None else -math.inf, xi),
                )
                for xi, (lo, hi) in zip(x, case.bounds, strict=True)
            ]
        )
        totals["projected"] += int(
            row["valid"] and case.reached(projected, case.f(projected))
        )
    return {
        k: totals[k]
        for k in (
            "pass",
            "gain",
            "loss",
            "nfcn",
            "ngrad",
            "nonfinite",
            "outside",
            "affected",
            "returned",
            "valid",
            "one",
            "two",
            "ulps",
            "projected",
        )
    }


def report(folder, wheel=None):
    fixtures = {c.name: c for c in suite()}

    def read(path):
        return load(path, fixtures, policies=POLICIES + EXTRA)

    old = read(folder / "old-limits.jsonl")
    for variant in VARIANTS:
        rows = read(folder / (variant + ".jsonl"))
        if variant == "release642" and wheel is not None and rows != read(wheel):
            raise ValueError("Reference release wheel did not replay the published run")
        totals = evaluate(rows, fixtures, old)
        print(variant, totals)
        for policy in ("once", "structured", "direct", "paired", "reflect"):
            subset = {k: r for k, r in rows.items() if k[2] == policy}
            group = evaluate(subset, fixtures, old)
            print(
                " ",
                policy,
                group["pass"],
                group["gain"],
                group["loss"],
                group["returned"],
            )
        for key in ("outside", "returned"):
            if variant == "base" and totals[key]:
                raise ValueError(f"Current transform has {totals[key]} {key} events")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--wheel", type=Path)
    args = parser.parse_args()
    report(args.folder, args.wheel)
