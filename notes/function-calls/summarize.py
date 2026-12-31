"""Summarize the output of matrix.cxx.

summarize.py counts BUILD.tsv...   wrong rows and cells per operation and counter
summarize.py detail BUILD.tsv OP [COUNTER]   configurations with a wrong count
summarize.py limits BUILD.tsv      calls beyond the limit, and how often this is reported
"""

import csv
import sys
from collections import defaultdict
from pathlib import Path

CELL = ("objective", "deriv", "strategy", "limits", "fixed", "budget")


def rows(path):
    with open(path) as f:
        yield from csv.DictReader(f, delimiter="\t")


def counts(paths):
    table = defaultdict(dict)
    for path in paths:
        total = defaultdict(set)
        wrong = defaultdict(set)
        diff = defaultdict(int)
        n = defaultdict(lambda: [0, 0])
        for r in rows(path):
            key = r["op"].removesuffix(" again"), r["counter"]
            cell = tuple(r[c] for c in CELL)
            total[key].add(cell)
            n[key][0] += 1
            if r["ok"] == "0":
                wrong[key].add(cell)
                n[key][1] += 1
                diff[key] = max(diff[key], abs(int(r["fcn"]) - int(r["reported"])))
        for key in total:
            table[key][path] = (len(wrong[key]), len(total[key]), n[key][1], n[key][0])
    print("| Operation | Counter |", " | ".join(Path(p).stem for p in paths), "|")
    print("|---|---|" + "---:|" * len(paths))
    sums = {p: [0, 0, 0, 0] for p in paths}
    for (op, counter), values in table.items():
        cells = []
        for p in paths:
            v = values.get(p)
            if v:
                sums[p] = [a + b for a, b in zip(sums[p], v)]
            cells.append(f"{v[0]:,} of {v[1]:,}" if v else "")
        print(f"| {op} | `{counter}` | {' | '.join(cells)} |")
    print("| **All** | |", " | ".join(f"**{s[0]:,} of {s[1]:,}** ({s[2]:,} of {s[3]:,} runs)" for s in sums.values()), "|")


def detail(path, op, counter=None):
    group = defaultdict(int)
    example = {}
    for r in rows(path):
        if r["op"].removesuffix(" again") != op or r["ok"] == "1":
            continue
        if counter and r["counter"] != counter:
            continue
        key = tuple(r[c] for c in ("counter", "objective", "deriv", "fixed"))
        group[key] += 1
        example.setdefault(key, r)
    for key, n in sorted(group.items(), key=lambda kv: -kv[1])[:25]:
        r = example[key]
        print(n, *key, "| e.g.", " ".join(f"{c}={r[c]}" for c in ("op", "n", "strategy", "limits", "budget", "fcn", "reported", "valid", "limit_flag", "result")))


def limits(path):
    group = defaultdict(lambda: [0, 0, 0, 0, 0.0, 0])
    seen = set()
    for r in rows(path):
        b = int(r["budget"])
        if b == 0:
            continue
        key = r["op"].removesuffix(" again")
        config = (r["op"], r["n"], *(r[c] for c in CELL))
        if config in seen:
            continue
        seen.add(config)
        g = group[key]
        n = int(r["fcn"])
        g[0] += 1
        if n > b:
            g[1] += 1
            flagged = r["limit_flag"] == "1"
            g[2] += flagged
            g[3] += not flagged and r["valid"] == "1"
            if b == 40:
                g[5] = max(g[5], n)
    print("| Operation | Runs | More calls than the limit | Of these reported | Silent and valid | Most calls at limit 40 |")
    print("|---|---:|---:|---:|---:|---:|")
    for op, g in group.items():
        print(f"| {op} | {g[0]:,} | {g[1]:,} | {g[2]:,} | {g[3]:,} | {g[5]:,} |")


if __name__ == "__main__":
    match sys.argv[1]:
        case "counts":
            counts(sys.argv[2:])
        case "detail":
            detail(*sys.argv[2:])
        case "limits":
            limits(sys.argv[2])
