"""accurate.py TRACE FIXED BASE OLD: what the flag "covariance accurate" says about a valid MIGRAD fit, and what a second MIGRAD gains."""

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

TRACE, FIXED, BASE, OLD = map(Path, sys.argv[1:5])
best = defaultdict(lambda: math.inf)


def read(path):
    return [json.loads(line) for line in open(path)]


def lower(key, r):
    for v in (r["fval"], r["ref"]):
        if v is not None and v == v:
            best[key] = min(best[key], v)


for part in ("corpus", "collections"):
    for r in read(OLD / f"{part}.jsonl"):
        if part == "collections" and (r["mode"] != "numerical" or r["n"] > 24 or r["kind"] != "least squares"):
            continue
        lower((part, r["problem"], r["limits"]), r)
    for folder in (FIXED, BASE, TRACE):
        for r in read(folder / f"{part}.jsonl"):
            lower((r["suite"], r["problem"], r["limits"]), r)

c = Counter()
for part in ("corpus", "collections"):
    for r in read(TRACE / f"{part}.jsonl"):
        if r["side"] or not r["valid"]:
            continue
        gap = r["fval"] - best[r["suite"], r["problem"], r["limits"]]
        kind = "right" if abs(gap) < 0.01 else "early" if r.get("drop", 0) > 0.01 else "other"
        flag = "accurate" if r["stages"][-1]["accurate"] else "not accurate"
        c[kind, flag] += 1
        c[flag] += 1
print("| Valid fit | Fits | Right | Stopped early | Other minimum |\n|---|---:|---:|---:|---:|")
for flag in ("accurate", "not accurate"):
    print(f"| covariance {flag} | {c[flag]} | " + " | ".join(f"{c[k, flag]} ({100 * c[k, flag] / c[flag]:.1f} %)" for k in ("right", "early", "other")) + " |")

fits = defaultdict(dict)
for part in ("corpus", "collections"):
    for r in read(FIXED / f"{part}.jsonl"):
        if r["side"] or r["method"] not in ("M", "M>M"):
            continue
        r["solved"] = abs(r["fval"] - best[r["suite"], r["problem"], r["limits"]]) < 0.01
        fits[r["suite"], r["key"]][r["method"]] = r
c, calls = Counter(), Counter()
groups = ("valid, accurate", "valid, not accurate", "not valid")
for v in fits.values():
    a, b = v["M"], v["M>M"]
    accurate = bool(a["stages"]) and a["stages"][-1].get("accurate", False)
    g = "not valid" if not a["valid"] else groups[0] if accurate else groups[1]
    c[g, "fits"] += 1
    c[g, "solved"] += a["solved"]
    c[g, "gained"] += b["solved"] and not a["solved"]
    c[g, "lost"] += a["solved"] and not b["solved"]
    calls[g, 1] += a["calls"]
    calls[g, 2] += b["calls"] - a["calls"]
total = sum(calls[g, 1] for g in groups)
print("\n| After the first MIGRAD | Fits | Solved | Gained by a second MIGRAD | Lost | Calls of the second one, relative to all first calls |\n|---|---:|---:|---:|---:|---:|")
for g in groups:
    print(f"| {g} | {c[g, 'fits']} | {c[g, 'solved']} ({100 * c[g, 'solved'] / c[g, 'fits']:.1f} %) | {c[g, 'gained']} | {c[g, 'lost']} | {100 * calls[g, 2] / total:.1f} % |")
print(f"\nall first calls: {total}")
