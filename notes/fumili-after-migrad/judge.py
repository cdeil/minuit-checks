"""judge.py RUN FIXED BASE OLD [MORE...]: methods of RUN against MIGRAD of the first run (FIXED). Tables for the rules."""

import json
import math
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

RUN, FIXED, BASE, OLD, *MORE = map(Path, sys.argv[1:])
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
    for folder in (FIXED, BASE, RUN, *MORE):
        for r in read(folder / f"{part}.jsonl"):
            lower((r["suite"], r["problem"], r["limits"]), r)

fits = defaultdict(dict)
for folder, keep in ((FIXED, ("M", "M>M")), (RUN, None)):
    for part in ("corpus", "collections"):
        for r in read(folder / f"{part}.jsonl"):
            if r["side"] or (keep and r["method"] not in keep):
                continue
            r["solved"] = abs(r["fval"] - best[r["suite"], r["problem"], r["limits"]]) < 0.01
            fits[r["suite"], r["key"]][r["method"]] = r
methods = sorted({m for v in fits.values() for m in v} - {"M"})
print(f"fits {len(fits)}, MIGRAD solves {sum(v['M']['solved'] for v in fits.values())}, valid but not solved {sum(bool(v['M']['valid']) and not v['M']['solved'] for v in fits.values())}\n")


def sign_test(better, worse):
    n, k = better + worse, min(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2**n) if n else 1.0


total = sum(v["M"]["calls"] for v in fits.values())
print("| Method | Fits | Solved | Gained | Lost | Problems better / worse | p | Valid, not solved | Calls, sum relative to MIGRAD | Second stage ran | Kept |")
print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
for m in methods:
    have = [v for v in fits.values() if m in v]
    gained = sum(v[m]["solved"] and not v["M"]["solved"] for v in have)
    lost = sum(v["M"]["solved"] and not v[m]["solved"] for v in have)
    per = Counter()
    for v in have:
        per[v[m]["problem"]] += (v[m]["solved"] and not v["M"]["solved"]) - (v["M"]["solved"] and not v[m]["solved"])
    b, w = sum(x > 0 for x in per.values()), sum(x < 0 for x in per.values())
    wrong = sum(bool(v[m]["valid"]) and not v[m]["solved"] for v in have)
    ran = sum(len(v[m]["stages"]) > 1 for v in have)
    kept = sum(len(v[m]["stages"]) > 1 and bool(v[m]["stages"][-1].get("kept", m == "M>M")) for v in have)
    calls = sum(v[m]["calls"] for v in have) / sum(v["M"]["calls"] for v in have)
    print(f"| {m} | {len(have)} | {sum(v[m]['solved'] for v in have)} | {gained} | {lost} | {b} / {w} | {sign_test(b, w):.2g} | {wrong} | {calls:.3f} | {ran} | {kept} |")

print("\nWhat the second stage changes, by the class of the MIGRAD fit (right, early, other minimum, not valid):")
for m in methods:
    if m == "M>M":
        continue
    c = Counter()
    for v in fits.values():
        if m not in v or len(v[m]["stages"]) < 2:
            continue
        a, b = v["M"], v[m]
        kind = "not valid" if not a["valid"] else "right" if a["solved"] else "early" if a.get("drop", 0) > 0.01 else "other"
        c[kind, "ran"] += 1
        c[kind, "lower by 0.01"] += b["fval"] < a["fval"] - 0.01
        c[kind, "solved now"] += b["solved"] and not a["solved"]
        c[kind, "valid and accurate now"] += bool(b["valid"]) and bool(b["stages"][-1].get("accurate")) and bool(b["stages"][-1].get("kept"))
        c[kind, "valid before, not valid now"] += bool(a["valid"]) and not b["valid"]
        if "lowest" in b["stages"][-1]:
            c[kind, "has a negative direction"] += b["stages"][-1]["lowest"] < -1e-3
            c[kind, "lowest eigenvalue within 1e-3 of zero"] += abs(b["stages"][-1]["lowest"]) <= 1e-3
        for flag in ("made_posdef", "hesse_failed"):
            if flag in b["stages"][0]:
                c[kind, flag] += b["stages"][0][flag]
    cols = sorted({k for _, k in c})
    print(f"\n{m}\n| Class | " + " | ".join(cols) + " |\n|---|" + "---:|" * len(cols))
    for kind in ("right", "early", "other", "not valid"):
        print(f"| {kind} | " + " | ".join(str(c[kind, k]) for k in cols) + " |")
