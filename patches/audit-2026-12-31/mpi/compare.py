#!/usr/bin/env python3
import argparse
import csv

KEY_FIELDS = ("operation", "n", "maxcalls", "strategy", "seed", "sparse", "nonlinear")
INTEGER_FIELDS = ("valid", "call_limit", "covariance", "nfcn")
NUMERIC_FIELDS = ("fval", "edm", "distance", "hesse_error")


def load(path):
    with open(path, newline="") as stream:
        rows = list(csv.DictReader(stream))
    result = {tuple(row[key] for key in KEY_FIELDS): row for row in rows}
    if not result or len(result) != len(rows):
        raise ValueError(f"{path} has no fit records or contains repeated keys")
    return result


def compare(baseline, trial):
    keys = sorted(baseline.keys() & trial.keys())
    if not keys:
        raise ValueError("the two files share no fit cases")
    print(f"Compared {len(keys)} cases ({len(baseline)} baseline, {len(trial)} trial)")
    for label, rows in (("Baseline", baseline), ("Trial", trial)):
        valid = sum(rows[key]["valid"] == "1" for key in keys)
        rank_mismatches = sum(rows[key]["equal"] != "1" for key in keys)
        ncall_mismatches = sum(
            rows[key]["nfcn_low"] != rows[key]["nfcn_high"] for key in keys
        )
        print(
            f"{label} {valid} valid, {rank_mismatches} different per-rank results, "
            f"{ncall_mismatches} different per-rank NFcn"
        )
    gained = sum(
        baseline[key]["valid"] == "0" and trial[key]["valid"] == "1" for key in keys
    )
    lost = sum(
        baseline[key]["valid"] == "1" and trial[key]["valid"] == "0" for key in keys
    )
    print(f"Gained {gained}, lost {lost} valid fits")
    for field in INTEGER_FIELDS + NUMERIC_FIELDS:
        differences = [
            abs(float(baseline[key][field]) - float(trial[key][field]))
            for key in keys
            if baseline[key][field] != trial[key][field]
        ]
        print(
            f"{field:12s} {len(differences):4d} changed, max abs difference {max(differences, default=0):.6g}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compare Minuit2 MPI probe CSV files on the cases they share."
    )
    parser.add_argument("baseline")
    parser.add_argument("trial")
    args = parser.parse_args()
    compare(load(args.baseline), load(args.trial))
