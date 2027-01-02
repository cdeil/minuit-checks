"""compare.py DIR DIR [PART...]: where do two sets of runs (platforms, SciPy versions) differ?"""

import json
import sys
from collections import defaultdict
from pathlib import Path

KEYS = ("problem", "n", "limits", "start", "i", "seed", "mode", "where", "decades", "noise", "solver", "setting")
one, two, *parts = sys.argv[1:]
for part in parts or ("corpus", "limits", "scale", "noise", "size", "typical", "collections"):
    runs = []
    for d in (one, two):
        path = Path(d) / f"{part}.jsonl"
        runs.append({tuple(str(r.get(k)) for k in KEYS): r for r in map(json.loads, open(path))} if path.exists() else {})
    common = [k for k in runs[0] if k in runs[1]]
    if not common:
        continue
    print(f"\n{part}: {len(common)} runs in both\n\n| Method | runs | identical result | solved in both | only {one} | only {two} |\n|---|---:|---:|---:|---:|---:|")
    c = defaultdict(lambda: [0] * 5)
    for k in common:
        a, b = runs[0][k], runs[1][k]
        ok = [abs(r["fval"] - r["ref"]) < r.get("goal", 0.01) for r in (a, b)]
        t = c[a["solver"]]
        t[0] += 1
        t[1] += a["fval"] == b["fval"] and a["calls"] == b["calls"]
        t[2] += all(ok)
        t[3] += ok[0] and not ok[1]
        t[4] += ok[1] and not ok[0]
    for s, t in c.items():
        print(f"| {s} | " + " | ".join(map(str, t)) + " |")
