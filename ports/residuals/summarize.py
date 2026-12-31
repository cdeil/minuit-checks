"""Render paired callback counts and accuracy from a completed NIST comparison."""

import argparse
import json
from pathlib import Path
from statistics import median

from run import METHODS, nist, nist_cases

BUDGETS = (100, 500, 2_000, 10_000)


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def success(row):
    return row["valid"] and row["reached"]


def summarize(rows, profile_rows):
    cases = {case.name: case for case in nist_cases()}
    actual = {(row["case"], row["method"]) for row in rows}
    assert len(rows) == len(actual) and actual == {
        (c, m) for c in cases for m in METHODS
    }

    for row in rows:
        method = row["method"]
        r, j = row["residual_calls"], row["jacobian_calls"]
        npar = len(cases[row["case"]].start)
        if method in ("rust", "migrad-numeric"):
            assert (r, j) == (row["nfev"], 0)
        elif method == "migrad-analytic":
            assert (r, j) == (row["nfev"] + row["njev"], row["njev"])
        elif method == "trf-numeric":
            assert (r, j) == (row["nfev"] + npar * row["njev"], 0)
        elif method == "trf-analytic":
            assert (r, j) == (row["nfev"], row["njev"])

    entries = json.loads(nist.FIXTURE.read_text())
    complete = {
        method: [row for row in rows if row["method"] == method and success(row)]
        for method in METHODS
    }
    paired = set.intersection(
        *({row["case"] for row in selected} for selected in complete.values())
    )
    print(f"Paired successes across all six variants: {len(paired)} of {len(cases)}")
    print(
        "method | valid | target | both | <=100 | <=500 | <=2000 | <=10000 | paired R/J medians"
    )
    for method, passed in complete.items():
        trials = [row for row in rows if row["method"] == method]
        counts = [
            sum(
                row["residual_calls"] + row["jacobian_calls"] <= budget
                for row in passed
            )
            for budget in BUDGETS
        ]
        comparison = [row for row in passed if row["case"] in paired]
        r, j = (
            median(row[key] for row in comparison)
            for key in ("residual_calls", "jacobian_calls")
        )
        print(
            f"{method} | {sum(row['valid'] for row in trials)} | "
            f"{sum(row['reached'] for row in trials)} | {len(passed)} | "
            f"{' | '.join(map(str, counts))} | {r:g}/{j:g}"
        )

    print("\nPer-fit maximum errors among successful fits")
    print(
        "method | median parameter error in NIST SD | median/max GN SD % | median/max native SD %"
    )
    for method, passed in complete.items():
        sd = {}

        for key in ("gn_sd", "native_sd"):
            errors = []
            for row in passed:
                got = row.get(key)
                if got is None or any(x is None for x in got):
                    continue
                want = entries[row["case"].split("/")[1]]["sd"]
                errors.append(
                    max(abs(x / y - 1) * 100 for x, y in zip(got, want, strict=True))
                )
            sd[key] = f"{median(errors):.4g}/{max(errors):.4g}" if errors else "—"
        param = median(row["max_parameter_error_in_nist_sd"] for row in passed)
        print(f"{method} | {param:.4g} | {sd['gn_sd']} | {sd['native_sd']}")

    levels = [
        abs(level - 1)
        for row in profile_rows
        for level in row.get("independent_levels", [])
        if level is not None
    ]
    n_valid = sum(all(row.get("valid", [False])) for row in profile_rows)
    print(
        f"\nNative MINOS: {n_valid}/{len(profile_rows)} complete, max independent level error {max(levels):.4g}"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fits", type=Path)
    parser.add_argument("profiles", type=Path)
    args = parser.parse_args()
    meta, *rows = records(args.fits)
    print(meta["environment"])
    summarize(rows, records(args.profiles))


if __name__ == "__main__":
    main()
