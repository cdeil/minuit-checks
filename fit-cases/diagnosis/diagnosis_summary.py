"""Summarize blind-trial or baseline rows, including paired costs on successful cases."""

from argparse import ArgumentParser
from collections import defaultdict
from json import loads
from pathlib import Path

FIELDS = ("fcn", "gradient", "model", "jacobian")


def totals(rows):
    return [sum(r["counts"].get(name, 0) for r in rows) for name in FIELDS]


def summary(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["policy"], row["split"]].append(row)
        groups[row["policy"], "all"].append(row)
    print(
        "| Policy | Split | Faults diagnosed | False positives on controls | Controls edited | "
        "Numerical passes | Complete passes | FCN + grad | Model + Jacobian |"
    )
    print("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    policies = list(dict.fromkeys(r["policy"] for r in rows))
    splits = ("open", "holdout", "all")
    for policy, split in [(p, s) for p in policies for s in splits if (p, s) in groups]:
        group = groups[policy, split]
        bad = [r for r in group if r["expected"]]
        clean = [r for r in group if not r["expected"]]
        fcn, grad, model, jac = totals(group)
        fields = (
            policy,
            split,
            f"{sum(r['diagnosis'] for r in bad)}/{len(bad)}",
            f"{sum(r['false_positive'] for r in clean)}/{len(clean)}",
            f"{sum(r['clean_edit'] for r in clean)}/{len(clean)}",
            f"{sum(r['score']['numeric'] for r in group)}/{len(group)}",
            f"{sum(r['success'] for r in group)}/{len(group)}",
            f"{fcn} + {grad}",
            f"{model} + {jac}",
        )
        print("| " + " | ".join(fields) + " |")


def pair(rows, one, two):
    by_policy = {
        p: {(r["split"], r["case"]): r for r in rows if r["policy"] == p}
        for p in (one, two)
    }
    left, right = by_policy.values()
    shared = [
        case
        for case in left.keys() & right.keys()
        if left[case]["success"] and right[case]["success"]
    ]
    print(f"\nPaired totals across {len(shared)} cases that both policies passed.\n")
    print("| Policy | FCN | Gradient | Model | Jacobian |")
    print("|---|---:|---:|---:|---:|")
    for name in (one, two):
        fcn, grad, model, jac = totals([by_policy[name][case] for case in shared])
        print(f"| {name} | {fcn} | {grad} | {model} | {jac} |")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--pair", nargs=2, action="append", default=[])
    args = parser.parse_args()
    rows = [
        loads(line)
        for path in args.inputs
        for line in path.read_text().splitlines()
        if line.strip()
    ]
    summary(rows)
    for one, two in args.pair:
        pair(rows, one, two)


if __name__ == "__main__":
    main()
