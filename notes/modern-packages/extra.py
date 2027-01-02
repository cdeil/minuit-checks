"""extra.py: parameters divided by the start values, times without a process for each fit, runs ended by the clock."""
import json, sys
from collections import Counter, defaultdict
import numpy as np
import tables as t
from summary import NEW
d = [r for r in t.load("corpus", ("problem", "limits", "start", "i")) if r["setting"] == "default"]
g = {k[0]: v for k, v in t.group(d, "solver").items()}
F = {}
for l in open("results/features-corpus.jsonl"):
    r = json.loads(l); F[r["key"]] = r
full = lambda r: f"corpus/{r['problem']}/{r['limits']}/{r['i']}"
bad = lambda r: F[full(r)].get("scaling", 0) >= 1e3
print("\nDivided by start values: solved free / limits / scaling >= 1e3 / calls")
lines = []
for s in ["migrad1"] + [x for n in ["L-BFGS-B", "COBYQA"] + NEW for x in (n, n + "/x0")]:
    if s in g and (s == "migrad1" or s.split("/")[0] + "/x0" in g):
        v = g[s]; p = lambda q: f"{sum(r['ok'] for r in q)} of {len(q)}"
        lines.append([t.name(s), p([r for r in v if not r["limits"]]), p([r for r in v if r["limits"]]), p([r for r in v if bad(r)]), t.ratio(v, g["migrad1"], t.calls), t.pct(v, "early")])
t.table(["Method", "no limits", "with limits", "scaling >= 1e3", "calls", "stopped early"], lines)
print("\nTime, CPU, no process per fit, every 4th fit: median ms, ms in the solver per call, geometric mean relative to MIGRAD")
lines = []
for name in ("time", "timepdfo"):
    rows = [json.loads(l) for l in open(f"results/{name}-corpus.jsonl")]
    ok = lambda r: r["fval"] - r["ref"] < 0.01
    h = defaultdict(dict)
    for r in rows: h[r["solver"]][r["key"]] = r
    m = h["migrad1"]
    for s in h:
        k = [i for i in h[s] if i in m and ok(m[i]) and ok(h[s][i]) and h[s][i]["calls"]]
        q = [h[s][i]["ms"] / m[i]["ms"] for i in k]
        lines.append([f"{s} ({name})", len(k), t.short(np.median([m[i]["ms"] for i in k])), t.short(np.median([h[s][i]["ms"] for i in k])), t.short(np.exp(np.mean(np.log(q)))), t.short(np.median([1e3 * (h[s][i]["ms"] - h[s][i]["model_ms"]) / h[s][i]["calls"] for i in k]))])
t.table(["Method", "fits", "MIGRAD ms", "ms", "relative", "us in the solver per call"], lines)
print("\nEnded by the clock, not by the number of calls: corpus; published numerical; analytical")
for s in ["migrad1", "L-BFGS-B", "trf-scaled"] + NEW:
    c = Counter()
    for part in ("corpus", "collections", "general"):
        for l in open(f"merged/{part}.jsonl"):
            if f'"solver": "{s}"' not in l: continue
            r = json.loads(l)
            if r["setting"] == "default" and r["message"] == "budget" and r["calls"] <= 2000 + 1000 * r["n"]: c[part, r["gradient"]] += 1
    print("-", s, dict(c))
print("\nErrors: median, 90 %"); t.errors(d)
