"""lists.py DIR DIR: gained and lost fits of A and B by problem, and each fit with its end, for REPORT.md."""
import collections
import json
import sys

rows = [[json.loads(line) for p in ("corpus", "collections") for line in open(f"{d}/{p}.jsonl")] for d in sys.argv[1:3]]
best = {}
for r in rows[0] + rows[1]:
    k = r["suite"], r["problem"], r["limits"]
    best[k] = min(best.get(k, 1e300), r["fval"], r["ref"])
d = collections.defaultdict(dict)
for r in rows[0]:
    if not r["side"]:
        r["ok"] = r["fval"] - best[r["suite"], r["problem"], r["limits"]] < 0.01
        d[r["method"]][r["suite"], r["key"]] = r
for m in ("F0>M", "F1?M"):
    for what, sign in (("lost", -1), ("gained", 1)):
        sel = [k for k, r in d[m].items() if r["ok"] - d["M"][k]["ok"] == sign]
        c = collections.Counter(d[m][k]["problem"] for k in sel)
        print(f"{m} {what}: {len(sel)} fits, {len(c)} names:", ", ".join(f"{p} {n}" for p, n in c.most_common()))
    for k, r in d[m].items():
        q = d["M"][k]
        if r["ok"] != q["ok"]:
            f = lambda x: " ".join(f"{v:.4g}" for v in x)  # noqa: E731
            print("  ", m, "gained" if r["ok"] else "lost", k[1], "| best", f"{best[r['suite'], r['problem'], r['limits']]:.6g}", "| sequence", f"{r['fval']:.6g}", r["valid"], "x", f(r["x"]), "| MIGRAD", f"{q['fval']:.6g}", q["valid"], "x", f(q["x"]))
