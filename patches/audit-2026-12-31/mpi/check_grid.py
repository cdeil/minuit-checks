"""Check every case within and between communicator sizes, including incomplete grids."""

import argparse
import math
from pathlib import Path

from compare import INTEGER_FIELDS, NUMERIC_FIELDS, load


def examine(root, grid, ranks):
    reference = load(root / f"{grid}-1.csv")
    if len(reference) != 960:
        raise ValueError(f"{grid} expected 960 baseline rows")
    for n in ranks:
        rows = load(root / f"{grid}-{n}.csv")
        if rows.keys() != reference.keys():
            raise ValueError(f"Different case keys at {n} ranks")
        diff = {k: 0.0 for k in NUMERIC_FIELDS}
        changed = 0
        for key, row in rows.items():
            ref = reference[key]
            if (
                int(row["ranks"]) != n
                or row["equal"] != "1"
                or row["nfcn_low"] != row["nfcn_high"]
                or row["nfcn_low"] != row["nfcn"]
            ):
                raise ValueError(f"Rank disagreement for {key} at {n} ranks")
            if any(row[k] != ref[k] for k in INTEGER_FIELDS):
                raise ValueError(f"Different count, status or validity for {key}")
            diffs = {k: abs(float(row[k]) - float(ref[k])) for k in NUMERIC_FIELDS}
            if not all(map(math.isfinite, diffs.values())):
                raise ValueError(f"Nonfinite comparison for {key}")
            changed += any(diffs.values())
            for k, delta in diffs.items():
                diff[k] = max(diff[k], delta)
        valid = sum(int(r["valid"]) for r in rows.values())
        limit = sum(int(r["call_limit"]) for r in rows.values())
        print(grid, n, "ranks", len(rows), "fits", valid, "valid", limit, "at limit")
        print(changed, "numerical differences, maximum absolute changes", diff)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--ranks", nargs="+", type=int, default=[1, 2, 4])
    args = parser.parse_args()
    for grid in ("grid", "budget-grid"):
        examine(args.directory, grid, args.ranks)
