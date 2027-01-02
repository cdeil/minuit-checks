import json, math, sys
from collections import Counter, defaultdict
best = defaultdict(lambda: math.inf)
def lower(k, r):
    for v in (r["fval"], r["ref"]):
        if v is not None and v == v: best[k] = min(best[k], v)
for part in ("corpus", "collections"):
    for l in open(f"../scipy-benchmark/out-linux/{part}.jsonl"):
        r = json.loads(l)
        if part == "collections" and (r["mode"] != "numerical" or r["n"] > 24 or r["kind"] != "least squares"): continue
        lower((part, r["problem"], r["limits"]), r)
    for d in ("base", "c1", "c2", "c3", "fixed"):
        for l in open(f"{d}/{part}.jsonl"):
            r = json.loads(l); lower((r["suite"], r["problem"], r["limits"]), r)
def load(d, m):
    out = {}
    for part in ("corpus", "collections"):
        for l in open(f"{d}/{part}.jsonl"):
            r = json.loads(l)
            if r["side"] or r["method"] != m: continue
            r["solved"] = abs(r["fval"] - best[r["suite"], r["problem"], r["limits"]]) < 0.01
            out[r["suite"], r["key"]] = r
    return out
M = load("fixed", "M")
for a, b, name in (("base", "c1", "limit-curvature"), ("c2", "c3", "degenerate-parameters")):
    A, B = load(a, "F1"), load(b, "F1")
    new = [k for k in B if B[k]["valid"] and not B[k]["solved"] and not A[k]["valid"]]
    c = Counter()
    for k in new:
        r, o, m = B[k], A[k], M[k]
        c["fits"] += 1
        c["could go lower (stopped early)"] += r.get("drop", 0) > 0.01
        c["covariance accurate"] += bool(r["stages"][-1].get("accurate"))
        c["value lower than before by 0.01"] += r["fval"] < o["fval"] - 0.01
        c["value the same within 0.01"] += abs(r["fval"] - o["fval"]) <= 0.01
        c["value higher than before"] += r["fval"] > o["fval"] + 0.01
        c["MIGRAD solves it"] += m["solved"]
        c["MIGRAD valid and wrong too"] += bool(m["valid"]) and not m["solved"]
        c["MIGRAD ends higher than this"] += m["fval"] > r["fval"] + 0.01
        c["before: at the call limit"] += bool(o["stages"] and o["stages"][-1].get("limit"))
    print(name, dict(c))
    print("  problems:", Counter(B[k]["problem"] for k in new).most_common(12))
