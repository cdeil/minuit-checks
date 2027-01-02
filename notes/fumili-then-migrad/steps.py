"""steps.py OLD: FUMILI alone with the patches added one by one. Folders base, c1, c2, c3, fixed next to this file."""
import json, sys, math
from collections import defaultdict, Counter
from pathlib import Path
here, old = Path(__file__).parent, Path(sys.argv[1])
names = ["base", "c1", "c2", "c3", "fixed"]
label = {"base": "none", "c1": "+ limit-curvature", "c2": "+ nan-step", "c3": "+ degenerate-parameters", "fixed": "+ stop"}
best = defaultdict(lambda: math.inf)
def upd(k, r):
    for v in (r["fval"], r["ref"]):
        if v is not None and v == v: best[k] = min(best[k], v)
for part in ("corpus", "collections"):
    for l in open(old / f"{part}.jsonl"):
        r = json.loads(l)
        if part == "collections" and (r["mode"] != "numerical" or r["n"] > 24 or r["kind"] != "least squares"): continue
        upd((part, r["problem"], r["limits"]), r)
data = {}
for n in names:
    rows = [json.loads(l) for part in ("corpus", "collections") for l in open(here / n / f"{part}.jsonl")]
    for r in rows: upd((r["suite"], r["problem"], r["limits"]), r)
    data[n] = rows
lowered = 0
for m in ("F1", "F0"):
    print(f"\n## {m}\n")
    print("| Patches | Fits | Solved | Valid | Valid, not solved | Solved, not valid | Gained | Lost | Not valid before, valid and wrong now | Calls, sum (M) |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    prev = None
    for n in names:
        cur = {}
        for r in data[n]:
            if r["side"] or r["method"] != m: continue
            f = r["fval"]; k = (r["suite"], r["problem"], r["limits"])
            cur[r["suite"], r["key"]] = (f is not None and f == f and abs(f - best[k]) < 0.01, bool(r["valid"]), r["calls"], r["limits"])
        s = sum(v[0] for v in cur.values()); va = sum(v[1] for v in cur.values())
        vns = sum(v[1] and not v[0] for v in cur.values()); snv = sum(v[0] and not v[1] for v in cur.values())
        if prev is None: g = l = nw = ""
        else:
            common = cur.keys() & prev.keys()
            g = sum(cur[k][0] and not prev[k][0] for k in common); l = sum(prev[k][0] and not cur[k][0] for k in common)
            nw = sum(cur[k][1] and not cur[k][0] and not prev[k][1] for k in common)
            wl = sum(cur[k][1] and not cur[k][0] and not prev[k][1] and cur[k][3] for k in common)
            nw = f"{nw} ({wl} with limits)"
        print(f"| {label[n]} | {len(cur)} | {s} | {va} | {vns} | {snv} | {g} | {l} | {nw} | {sum(v[2] for v in cur.values())/1e6:.2f} |")
        prev = cur
