"""summary.py merged: the two tables of the README with the new rows, messages, NaN, wins and losses."""
import sys
from collections import Counter, defaultdict
import numpy as np
import tables as t

NEW = ["fides-BFGS", "fides-SR1", "fides-BFGS-rel", "Py-BOBYQA", "BOBYQA", "LINCOA", "NEWUOA", "UOBYQA", "galahad-trb", "fides-FX", "DFO-LS", "ceres", "ceres-qr", "ceres-tight", "galahad-bnls"]
CHECK = ["migrad0", "migrad1", "migrad2", "L-BFGS-B", "COBYQA", "SLSQP", "trust-constr", "BFGS", "lm", "trf", "trf-scaled", "lmfit"]

def both(a, b): return f"{t.pct(a, 'ok')} ({sum(r['ok'] for r in a)} of {len(a)})" if a else "not supported"

def corpus():
    d = [r for r in t.load("corpus", ("problem", "limits", "start", "i")) if r["setting"] == "default"]
    g = {k[0]: v for k, v in t.group(d, "solver").items()}
    lsq = {r["key"] for r in g["trf"]}
    def line(s, rows, base):
        free, lim = [[r for r in rows if r["limits"] == q] for q in (False, True)]
        return [t.name(s), both(free, 0), both(lim, 0), *(t.pct(rows, k) for k in ("early", "other", "missed")), t.ratio(rows, base, t.calls), t.ratio(rows, base, t.reached), t.ratio(rows, base, lambda r: r["ms"])]
    head = ["Method", "Solved, no limits", "with limits", "Stopped early", "Other minimum", "Solved, but says no", "Calls", "Calls to get there", "Time"]
    print("\n### Corpus"); t.table(head, [line(s, g[s], g["migrad1"]) for s in CHECK + NEW if s in g])
    print("\nOnly the sums of squares"); t.table(head, [line(s, [r for r in g[s] if r["key"] in lsq], g["migrad1"]) for s in CHECK + NEW if s in g])
    return {(s): {r["key"]: r for r in g[s]} for s in g}, d

def published():
    rows = t.collections()
    for mode in ("numerical", "analytical"):
        out, head = defaultdict(list), ["Method"]
        full = defaultdict(list)
        for kind, lim in [("least squares", False), ("least squares", True), ("general", False), ("general", True)]:
            part = [r for r in rows if r["mode"] == mode and r["kind"] == kind and r["limits"] == lim]
            g = {k[0]: v for k, v in t.group(part, "solver").items()}
            head.append(f"{kind}, {'limits' if lim else 'no limits'} ({len(g['migrad1'])} fits)")
            for s in CHECK + NEW:
                v = g.get(s)
                wrong = lambda v: f"{100 * np.mean([r['claim'] and not r['ok'] for r in v]):.0f} %"
                out[s].append(f"{t.pct(v, 'ok')} / {wrong(v)} / {t.ratio(v, g['migrad1'], t.calls)}" if v else "")
                full[s].append(f"{t.pct(v, 'early')} / {t.pct(v, 'missed')}" if v else "")
        print(f"\n### Published, {mode}: solved / success reported but wrong / calls"); t.table(head, [[t.name(s), *out[s]] for s in CHECK + NEW if any(out[s])])
        print("\nstopped early / solved, but says no"); t.table(head, [[t.name(s), *full[s]] for s in CHECK + NEW if any(full[s])])
    return rows

if __name__ == "__main__":
    _, c = corpus(); p = published()
    for title, rows in (("corpus", c), ("published", [r for r in p if r["mode"] == "numerical"])):
        print(f"\n### Why it stopped, {title}: runs / of these solved")
        for s in NEW:
            v = [r for r in rows if r["solver"] == s]
            if not v: continue
            n, ok = Counter(), Counter()
            for r in v:
                m = r["message"].split("|cost")[0].split("Relative step")[0].split("Gradient max")[0][:75]
                n[m, r["claim"]] += 1; ok[m, r["claim"]] += r["ok"]
            print(f"- {s}:"); [print(f"    {k[1]!s:5s} {c} / {ok[k]}  {k[0]}") for k, c in n.most_common(12)]
        print(f"\n### NaN or infinity from the function, {title}")
        lines = []
        for s in ["migrad1", "L-BFGS-B", "trf-scaled"] + NEW:
            v = [r for r in rows if r["solver"] == s]; b = [r for r in v if r.get("bad")]
            if v: lines.append([t.name(s), len(b), sum(r["ok"] for r in b), sum(r["claim"] and not r["ok"] for r in b), sum(r.get("bad_x", 0) > 0 for r in v), sum(r["message"].startswith("crash") or r["message"].startswith("no answer") for r in v), sum(r.get("outside", 0) > 0 for r in v)])
        t.table(["Method", "fits with NaN/inf", "solved", "success but wrong", "fits called at NaN point", "crashed or hung", "result outside limits"], lines)
        g = {k[0]: v for k, v in t.group(rows, "solver").items()}
        m = {r["key"]: r["ok"] for r in g["migrad1"]}
        print(f"\n### Against MIGRAD, {title}: only new solved / only MIGRAD solved")
        for s in ["trf-scaled", "L-BFGS-B"] + NEW:
            if s in g: print("-", s, sum(r["ok"] and not m[r["key"]] for r in g[s]), "/", sum(m[r["key"]] and not r["ok"] for r in g[s]), "of", len(g[s]))
