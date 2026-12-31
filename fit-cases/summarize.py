"""Audit callback counts and produce paired descriptive comparisons from run.py JSON Lines."""

import argparse
import csv
import json
import math
from pathlib import Path
from statistics import median


def index(records):
    output = {}
    for r in records:
        key = r["policy"], r["case"]
        if key in output:
            raise ValueError(f"Duplicated case and policy {key!r}")
        output[key] = r
        for field in ("nfcn", "ngrad", "nonfinite", "outside", "nresidual"):
            assert r[field] == sum(a[field] for a in r["attempts"]), (key, field)
        assert r["nresidual"] <= r["nfcn"] and calls(r) <= r["budget"], key
        for a in r["attempts"]:
            if a["method"] not in ("least-squares", "lbfgsb") and "native_nfcn" in a:
                assert a["nfcn"] == a["native_nfcn"], key
                assert a["ngrad"] == a["native_ngrad"], key
        assert r["success"] == (r["valid"] and r["reached"]), key
        if r["selected"] is None:
            assert not r["valid"] and not r["reached"], key
        else:
            assert not r["attempts"][r["selected"]].get("seed_only"), key
        if r["reached"]:
            assert abs(r["score"] - r["target"]) <= r["atol"], key
        if r["score"] is not None and r["score"] < r["target"] - r["atol"]:
            raise ValueError(f"Check the objective and reference for {key}")
    if not output:
        raise ValueError("No data")
    return output


def read(path):
    with path.open() as stream:
        return index(json.loads(line) for line in stream)


def calls(r):
    return r["nfcn"] + r["ngrad"]


def group(data, policy, subset=lambda case: True):
    return {name: r for (p, name), r in data.items() if p == policy and subset(name)}


def policies(data):
    return list(dict.fromkeys(p for p, _ in data))


def table(header, rows):
    print("| " + " | ".join(header) + " |")
    print("|---|" + "---:|" * (len(header) - 1))
    for row in rows:
        print("| " + " | ".join(str(x) for x in row) + " |")
    print()


def compare(before, after):
    both = before.keys() & after.keys()
    good1 = {k for k in both if before[k]["success"]}
    good2 = {k for k in both if after[k]["success"]}
    good = good1 & good2
    ratios = [calls(after[k]) / calls(before[k]) for k in good]
    return (
        len(good2 - good1),
        len(good1 - good2),
        len(good),
        f"{median(ratios):.2f}" if ratios else "—",
    )


def results(data, subset=lambda name: True):
    reference = group(data, "once", subset)
    rows = []
    for p in policies(data):
        sample = group(data, p, subset)
        if not sample:
            continue

        def total(k, sample=sample):
            return sum(r[k] for r in sample.values())

        rows.append(
            (
                p,
                len(sample),
                total("valid"),
                total("success"),
                total("exhausted"),
                total("nfcn"),
                total("ngrad"),
                *compare(reference, sample),
            )
        )
    table(
        [
            "Method",
            "Cases",
            "Valid",
            "Pass",
            "Cap",
            "FCN",
            "Grad",
            "Gain",
            "Loss",
            "Both",
            "Ratio",
        ],
        rows,
    )


def compact(data, path):
    fields = (
        "case",
        "npar",
        "nfree",
        "policy",
        "valid",
        "reached",
        "exhausted",
        "nfcn",
        "ngrad",
        "nresidual",
        "nonfinite",
        "outside",
        "validation_calls",
    )
    with path.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        for key in sorted(data, key=lambda x: (x[1], x[0])):
            writer.writerow(
                [
                    int(v) if type(v) is bool else v
                    for v in (data[key][k] for k in fields)
                ]
            )


def comparisons(data, others):
    rows = []
    for name, other in others.items():
        assert data.keys() == other.keys()
        for policy in policies(data):
            a, b = group(data, policy), group(other, policy)
            assert all(
                math.isclose(a[k]["target"], b[k]["target"], rel_tol=2e-14)
                and all(
                    a[k][key] == b[k][key]
                    for key in ("atol", "budget", "seed", "restarts", "nfree", "npar")
                )
                for k in a
            )
            gain, loss, same, _ = compare(a, b)
            rows.append(
                (
                    name + " / " + policy,
                    same + gain,
                    gain,
                    loss,
                    sum(calls(a[k]) != calls(b[k]) for k in a),
                )
            )
    table(["Comparison", "Pass", "Gain", "Loss", "Count differs"], rows)


def repeats(folder, data):
    samples = [read(folder / f"starts-{i}.jsonl") for i in range(1, 13)]
    baseline = group(data, "once")
    reference = group(data, "starts")
    sets = [group(sample, "starts") for sample in samples]
    assert sets[6] == reference
    assert all(v.keys() == baseline.keys() for v in sets)
    print("## Restart sensitivity\n")
    print(
        "The initial point is fixed. Each row uses four extra stratified starts. All attempts count.\n"
    )
    rows = []
    for i, sample in enumerate(sets, 1):
        gain, loss, common, ratio = compare(baseline, sample)
        rows.append(
            (i, gain + common, gain, loss, sum(map(calls, sample.values())), ratio)
        )
    table(["Restart seed", "Pass", "Gain", "Loss", "FCN", "Ratio"], rows)
    sensitive = {k: sum(v[k]["success"] for v in sets) for k in baseline}
    items = sorted((k, n) for k, n in sensitive.items() if 0 < n < len(sets))
    print("Only the following cases changed outcome across these 12 restart seeds.\n")
    table(["Case", "Passing seeds out of 12"], items)


def report(folder, linux=None, upstream=None):
    main = read(folder / "main.jsonl")
    print("# How often did each method reach the reference?\n")
    print(
        "These are [standalone fit cases](README.md) with a 10,000-call budget unless indicated. "
        "Pass requires both a valid result and an independently rescored point within tolerance. "
        "A solver can be valid and miss a strict target. Cap counts interrupted attempts, even if an earlier result was retained. "
        "FCN includes full residual-vector evaluations. Grad counts separate analytical gradient calls. "
        "The totals include all attempts and exclude one independent score check per returned feasible point.\n"
    )
    print(
        "Gain and loss compare with a single MIGRAD pass on the same supported cases. "
        "Both counts the cases passed by both methods. Ratio is the median paired ratio of total calls (FCN + Grad) on that intersection. "
        "A ratio below one means fewer calls. Callback costs vary, so this is not a timing comparison.\n"
    )
    print("## Main sample\n")
    results(main)
    print("## NIST starts\n")
    results(main, lambda name: name.startswith("nist/"))
    print("## Held-out generated samples\n")
    print(
        "Four new problem seeds (7, 17, 73, 123) for each size and generated family. The restart seed remains 7.\n"
    )
    results(read(folder / "heldout.jsonl"))
    print("## Budget sensitivity\n\n### All cases at 1,000 calls\n")
    results(read(folder / "small.jsonl"))
    print("### 100 parameters at 10,000 calls\n")
    names = {r["case"] for r in main.values() if r["npar"] == 100}
    results(main, names.__contains__)
    print("### Same cases at 50,000 calls\n")
    large = read(folder / "large.jsonl")
    assert set(group(large, "once")) == names
    results(large)
    repeats(folder, main)
    if linux or upstream:
        print("## Replays of the main sample\n")
        print(
            "Compare each method with its own macOS arm64 result using iminuit 2.34.0. "
            "Count differs records a change in FCN + Grad. The generated inputs can differ in floating-point rounding across platforms.\n"
        )
        others = {}
        if linux:
            others["Linux x86-64"] = read(linux / "main.jsonl")
        if upstream:
            others["ROOT master"] = read(upstream)
        comparisons(main, others)
    return main


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--linux", type=Path)
    parser.add_argument("--upstream", type=Path)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    data = report(args.folder, args.linux, args.upstream)
    if args.csv:
        compact(data, args.csv)


if __name__ == "__main__":
    main()
