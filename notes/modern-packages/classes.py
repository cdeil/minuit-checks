"""classes.py merged: where a new solver wins against MIGRAD with strategy 1, and where it loses."""
import json, os, sys
from collections import Counter
import numpy as np
import tables as t
from summary import NEW
SHOW = ["trf-scaled", "L-BFGS-B", *NEW]
parts = {}
for p in ("corpus", "collections", "general"):
    for line in open(f"results/features-{p}.jsonl"):
        r = json.loads(line); parts[r["key"]] = r
CLASSES = {
    "all": lambda f: True,
    "1 parameter at a limit": lambda f: f.get("active", 0) == 1,
    "2 or more at a limit": lambda f: f.get("active", 0) > 1,
    "scaling >= 1e3": lambda f: f.get("scaling", 0) >= 1e3,
    "far start >= 100": lambda f: f.get("far", 0) >= 100,
    "flat: condition >= 1e4 or no curvature": lambda f: f.get("cond", 0) >= 1e4 or f.get("flat_axes", 0) > 0,
    "none of these": lambda f: not f.get("active") and f.get("scaling", 0) < 1e3 and f.get("far", 0) < 100 and f.get("cond", 0) < 1e4 and not f.get("flat_axes"),
}
def how(r):
    return "other minimum" if r["other"] else "stopped early" if r["early"] else "failed, says so"
def show(rows, title):
    g = {}
    for r in rows: g.setdefault(r["solver"], {})[r["id"]] = r
    m = g["migrad1"]
    print(f"\n## {title}: {len(m)} fits\n\nEntries: solved by MIGRAD -> solved by the other, of the fits of this class | wins / losses")
    lines = []
    for s in SHOW:
        if s not in g: continue
        line = [t.name(s)]
        for f in CLASSES.values():
            k = [i for i in g[s] if f(parts[m[i]["full"]])]
            a, b = [m[i]["ok"] for i in k], [g[s][i]["ok"] for i in k]
            line.append(f"{sum(a)} -> {sum(b)} of {len(k)}; +{sum(y and not x for x, y in zip(a, b))} / -{sum(x and not y for x, y in zip(a, b))}" if k else "")
        lines.append(line)
    t.table(["Method", *CLASSES], lines)
    print("\nWhat the loser did:")
    for s in SHOW:
        if s not in g: continue
        w = Counter(how(m[i]) for i, r in g[s].items() if r["ok"] and not m[i]["ok"]); l = Counter(how(r) for i, r in g[s].items() if m[i]["ok"] and not r["ok"])
        wp = Counter(m[i]["problem"] for i, r in g[s].items() if r["ok"] and not m[i]["ok"]); lp = Counter(m[i]["problem"] for i, r in g[s].items() if m[i]["ok"] and not r["ok"])
        print(f"- {s}: wins, MIGRAD: {dict(w)}; losses, {s}: {dict(l)}\n    wins: {wp.most_common(8)}\n    losses: {lp.most_common(8)}")
d = [r for r in t.load("corpus", ("problem", "limits", "start", "i")) if r["setting"] == "default"]
for r in d: r["id"] = r["key"]; r["full"] = f"corpus/{r['problem']}/{r['limits']}/{r['i']}"
for lim in (False, True): show([r for r in d if r["limits"] == lim], f"Corpus, {'with' if lim else 'without'} limits")
rows = [r for r in t.collections() if r["mode"] == "numerical"]
for r in rows: r["id"] = r["key"]; r["full"] = f"collections/{r['problem']}/{r['seed']}" + ("/True" if r["kind"] == "general" else "")
for kind in ("least squares", "general"):
    for lim in (False, True): show([r for r in rows if r["kind"] == kind and r["limits"] == lim], f"Published, {kind}, {'with' if lim else 'without'} limits")
