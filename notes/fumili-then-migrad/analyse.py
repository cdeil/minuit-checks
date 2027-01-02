"""analyse.py DIR_FIXED DIR_BASE DIR_OLD: tables and decision for REPORT.md. Needs only NumPy and SciPy."""

import json
import re
import sys
from collections import Counter, defaultdict
from math import comb
from pathlib import Path

import numpy as np

FIXED, BASE, OLD = map(Path, sys.argv[1:4])
NAMES = {
    "M": "MIGRAD", "F1": "FUMILI, strategy 1", "F0": "FUMILI, strategy 0", "F0>M": "A: FUMILI, then always MIGRAD", "F1?M": "B: FUMILI, MIGRAD if not valid",
    "M>M": "MIGRAD twice", "trf": "`least_squares` trf, scaled", "F1>M": "A with strategy 1", "F0?M": "B with strategy 0", "F0>Mcold": "A, only values passed on",
    "f0>M": "A, FUMILI with its default limit", "f1?M": "B, FUMILI with its default limit",
}  # fmt: skip


def read(path):
    return [json.loads(line) for line in open(path)]


def canonical(p, known=set()):
    s = re.sub(r"-far$", "", p).lower()
    s = re.sub(r"-\d+$", "", s) if not s.startswith(("paul", "watson", "osborne", "gauss", "unbinned", "sum", "peaks", "zero", "template", "fit-bench")) else s
    s = re.sub(r"[^a-z0-9]", "", s)
    s = {"rosenbr": "rosenbrock", "jennrichsampson": "jennrichsampson", "jensmp": "jennrichsampson", "helix": "helicalvalley", "helical": "helicalvalley", "kowosb": "kowalikosborne", "powellsg": "powellsingular",
         "freuroth": "freudensteinroth", "brownden": "browndennis", "brownal": "brownalmostlinear", "box3": "box3d", "osborne1": "osborne1", "osborneb": "osborne2", "osbornea": "osborne1", "meyer3": "meyer",
         "vardim": "variablydimensioned", "broydn3d": "broydentridiagonal", "watson6": "watson", "watson9": "watson"}.get(s, s)  # fmt: skip
    for end in ("ls", "ne"):
        if s.endswith(end) and len(s) > 4:
            s = s[:-2]
    return s


def load(folder):
    return [r for part in ("corpus", "collections") for r in read(folder / f"{part}.jsonl")]


rows, base = load(FIXED), load(BASE)
best = defaultdict(lambda: np.inf)
old = {}
for part in ("corpus", "collections"):
    for r in read(OLD / f"{part}.jsonl"):
        if part == "collections" and (r["mode"] != "numerical" or r["n"] > 24 or r["kind"] != "least squares"):
            continue
        k = (part, r["problem"], r["limits"])
        best[k] = min(best[k], r["fval"], r["ref"])
        if r["setting"] == "default" and r["solver"] in ("migrad1", "trf-scaled"):
            old[(part, r["problem"], r["limits"], r["i"] if part == "corpus" else r["seed"], r["solver"])] = r
for r in rows + base:
    k = (r["suite"], r["problem"], r["limits"])
    best[k] = min(best[k], r["fval"], r["ref"])
lowered = set()
for r in rows + base:
    k = (r["suite"], r["problem"], r["limits"])
    if best[k] < r["ref"] - 0.01:
        lowered.add(k)
    r["gap"] = r["fval"] - (r["ref"] if r["side"] else best[k])
    r["ok"] = bool(abs(r["gap"]) < 0.01)
    r["wrong"] = r["valid"] and not r["ok"]
    r["early"] = r["wrong"] and r.get("drop", 0) > 0.01
    r["missed"] = r["ok"] and not r["valid"]
    r["unit"] = canonical(r["problem"])
print("best known value lowered by more than 0.01 for", len(lowered), sorted(lowered))

# check against the existing benchmark
for s, o in (("M", "migrad1"), ("trf", "trf-scaled")):
    n = same = callsame = 0
    diff = []
    for r in rows:
        q = old.get((r["suite"], r["problem"], r["limits"], r["i"], o))
        if r["method"] == s and not r["shift"] and q and not r["side"]:
            n += 1
            okq = abs(q["fval"] - best[r["suite"], r["problem"], r["limits"]]) < 0.01
            same += okq == r["ok"] and q["claim"] == r["valid"]
            callsame += q["calls"] == r["calls"]
            if okq != r["ok"]:
                diff.append((r["key"], okq, r["ok"]))
    print(f"old benchmark, {o}: {n} fits, same solved and valid {same}, same calls {callsame}, solved differs {len(diff)}", diff[:12])

main = [r for r in rows if not r["side"]]


def by(rs):
    d = defaultdict(dict)
    for r in rs:
        d[r["method"]][r["key"]] = r
    return d


def table(title, rs, methods=tuple(NAMES)):
    d = by(rs)
    b = d["M"]
    if not b:
        return
    print(f"\n**{title}**: {len(b)} fits of {len({r['unit'] for r in b.values()})} problems\n")
    print("| Method | Solved | Valid, not solved | of these stopped early | Solved, not valid | Gained | Lost | Calls, median ratio | Calls, mean ratio | Time, mean ratio |\n|---|" + "---:|" * 9)
    for m in methods:
        v = d.get(m)
        if not v:
            continue
        both = [k for k in v if v[k]["ok"] and k in b and b[k]["ok"]]
        q = [v[k]["calls"] / b[k]["calls"] for k in both]
        t = [v[k]["ms"] / b[k]["ms"] for k in both]
        s = lambda key: sum(r[key] for r in v.values())  # noqa: E731
        gained, lost = sum(v[k]["ok"] and not b[k]["ok"] for k in v), sum(b[k]["ok"] and not v[k]["ok"] for k in v)
        g = lambda z: f"{np.exp(np.mean(np.log(z))):.2f}" if z else ""  # noqa: E731
        n = len(v)
        print(f"| {NAMES[m]} | {s('ok')} ({100 * s('ok') / n:.1f} %) | {s('wrong')} | {s('early')} | {s('missed')} | {gained} | {lost} | {np.median(q) if q else 0:.2f} | {g(q)} | {g(t)} |")


def sign(p, m):
    n = p + m
    return min(1.0, 2 * sum(comb(n, i) for i in range(min(p, m) + 1)) / 2**n) if n else 1.0


def rule(title, rs, methods=("F0>M", "F1?M", "M>M", "f0>M", "f1?M", "F1>M", "F0?M", "F0>Mcold", "F1", "F0", "trf")):
    d = by(rs)
    b = d["M"]
    print(f"\n**Rule on {title}**: MIGRAD solves {sum(r['ok'] for r in b.values())} of {len(b)}, valid but not solved {sum(r['wrong'] for r in b.values())}\n")
    print("| Method | Lost (limit 1 %) | Gained | Problems better / worse | p | Valid, not solved: change | Calls, median | 1 2 3 4 | Passes |\n|---|" + "---:|" * 8)
    for m in methods:
        v = d.get(m)
        if not v:
            continue
        net = Counter()
        gained = lost = 0
        for k in v:
            x = v[k]["ok"] - b[k]["ok"]
            net[v[k]["unit"]] += x
            gained += x > 0
            lost += x < 0
        up, down = sum(x > 0 for x in net.values()), sum(x < 0 for x in net.values())
        p = sign(up, down)
        solved = sum(b[k]["ok"] for k in v)
        dw = sum(v[k]["wrong"] - b[k]["wrong"] for k in v)
        med = np.median([v[k]["calls"] / b[k]["calls"] for k in v if v[k]["ok"] and b[k]["ok"]])
        c = [lost <= 0.01 * solved, gained > lost and up > down and p < 0.01, dw <= 0, med <= 1]
        print(f"| {NAMES[m]} | {lost} ({100 * lost / solved:.2f} %) | {gained} | {up} / {down} | {p:.2g} | {dw:+d} | {med:.3f} | {' '.join('yes' if x else 'no' for x in c)} | {'**yes**' if all(c) else 'no'} |")


bench_starts = [r for r in main if not r["shift"]]
shift = [r for r in main if r["shift"]]
print("\n# RULE")
rule("the pooled main set", main)
rule("the benchmark starts", bench_starts)
rule("the shifted starts", shift)
for s in ("corpus", "collections"):
    rule(f"{s}, all starts", [r for r in main if r["suite"] == s])

print("\n# SENSITIVITY: problems with the same name up to digits and a last letter count as one (PALMER1, PALMER1E, ...)")
own = {id(r): r["unit"] for r in main}
for r in main:
    r["unit"] = re.match(r"[a-z]{2,}", r["unit"])[0] if re.match(r"(palmer|lanczos|levymont|vesuvi|misra|gauss[0-9]|chwirut|rat4|enginx|evs|wish|errin|koebhel|peaks|zeroyield|xray|paul|fitbench|fittingdemo|unbinned|linearrank|mgh)", r["unit"]) else r["unit"]
    r["unit"] = re.sub(r"^(vesuvi|errin|koebhel|palmer|enginx|evs|wish).*", r"\1", r["unit"])
rule("the pooled main set, families as one", main, ("F0>M", "F1?M", "M>M", "trf"))
for r in main:
    r["unit"] = own[id(r)]

print("\n# TABLES")
SHORT = ("M", "F1", "F0", "F0>M", "F1?M", "M>M", "trf")
table("All, pooled", main)
for s in ("corpus", "collections"):
    for lab, rs in (("benchmark starts", bench_starts), ("shifted starts", shift)):
        table(f"{s}, {lab}", [r for r in rs if r["suite"] == s], SHORT)
for lim in (False, True):
    table(f"{'with' if lim else 'without'} limits", [r for r in main if r["limits"] == lim], SHORT)
for kind in ("least squares", "binned likelihood"):
    table(kind, [r for r in main if r["kind"] == kind], SHORT)
group = lambda r: "far" if "far" in r["start"] else "near" if "near" in r["start"] else r["start"]  # noqa: E731
for g in ("near", "middle", "far", "published", "moved"):
    table(f"start: {g}", [r for r in main if group(r) == g], SHORT)
for lo, hi in ((1, 2), (3, 3), (4, 6), (7, 10), (11, 24)):
    table(f"{lo} to {hi} parameters", [r for r in main if lo <= r["n"] <= hi], SHORT)
table("side set: unbinned likelihoods and templates", [r for r in rows if r["side"]])

print("\n# CHANCE: gained - lost in each set of shifted starts")
for m in ("F0>M", "F1?M", "M>M", "f0>M", "f1?M", "trf"):
    out = []
    for s in range(6):
        d = by([r for r in main if r["shift"] == s and r["start"] != "moved"])
        v, b = d[m], d["M"]
        out.append(f"+{sum(v[k]['ok'] > b[k]['ok'] for k in v)} -{sum(v[k]['ok'] < b[k]['ok'] for k in v)}")
    print(NAMES[m], out)


print("\n# HOW MUCH DOES MIGRAD ITSELF CHANGE between two sets of shifted starts of the same fits?")
b = by([r for r in main if r["start"] != "moved"])["M"]
for s in range(1, 6):
    u = s % 5 + 1
    other = lambda k: b.get(k.rsplit("/", 1)[0] + f"/{u}")  # noqa: E731
    pairs = [(r["ok"], other(k)["ok"]) for k, r in b.items() if r["shift"] == s and other(k)]
    print(f"shift {s} -> {u}: {len(pairs)} fits, solved {sum(x for x, _ in pairs)}, lost {sum(x and not y for x, y in pairs)} ({100 * sum(x and not y for x, y in pairs) / sum(x for x, _ in pairs):.1f} %), gained {sum(y and not x for x, y in pairs)}")


def ending(r):
    """Why a fit is not solved."""
    if r["valid"]:
        return "valid, stopped early" if r["early"] else "valid, in another minimum"
    if r["message"].startswith("budget"):
        return "not valid, harness limit in stage %d" % len(r["stages"]) + (" (seconds)" if "seconds" in r["message"] else "")
    if not r["stages"]:
        return "exception " + r["message"][:50]
    s = r["stages"][-1]
    return "not valid, " + ("call limit" if s["limit"] else "above edm goal" if s.get("above_edm") else "other reason")


print("\n# LOST AND GAINED")
d = by(main)
for m in ("F0>M", "F1?M", "M>M", "f0>M", "f1?M"):
    v, b = d[m], d["M"]
    lost = [v[k] for k in v if b[k]["ok"] and not v[k]["ok"]]
    gained = [b[k] for k in v if v[k]["ok"] and not b[k]["ok"]]
    print(f"\n## {NAMES[m]}: lost {len(lost)} fits of {len({r['unit'] for r in lost})} problems; how the sequence ends:", dict(Counter(map(ending, lost))))
    if m in ("F0>M", "F1?M", "f0>M"):
        print("   state after FUMILI in the lost fits:", dict(Counter("solved" if r["stages"] and r["stages"][0].get("fval", np.inf) < best[r["suite"], r["problem"], r["limits"]] + 0.01 else ("valid" if r["stages"] and r["stages"][0]["valid"] else "not valid") for r in lost)))
    far = [r for r in lost if np.any(np.abs(r["x"]) > 100 * np.maximum(np.abs(b[r["key"]]["x"]), 1))]
    print(f"   a parameter ended more than 100 times larger than in the fit of MIGRAD (and above 100): {len(far)}; ends where a prediction is negative (value not defined): {sum(not np.isfinite(r['gap']) for r in lost)}")
    t_ = [d["trf"][r["key"]] for r in lost if r["key"] in d["trf"]]
    peaks = {r["unit"] for r in lost if re.match(r"(peaks|multifit|fitting-demo|sum-of|peak-and|rene|xray|langaus|fit-bench|three-gauss|Gauss|GAUSS|VESUV|WISH|EVS|ENGINX|combined-fit|crystal|FBRAIN|paul|ENSO)", r["problem"])}
    print(f"   {sum(r['unit'] in peaks for r in lost)} of them are models with peaks ({len(peaks)} problems)")
    print(f"   trf also fails in {sum(not r['ok'] for r in t_)} of {len(t_)}; FUMILI alone fails in {sum(not d['F1'][r['key']]['ok'] for r in lost)}; by start:", dict(Counter(map(group, lost))), "; starts of all fits that MIGRAD solves:", dict(Counter(group(r) for r in b.values() if r["ok"])), "; kinds", dict(Counter(r["kind"] for r in lost)))
    for (p, l), n in Counter((r["problem"], r["limits"]) for r in lost).most_common(40):
        q = [r for r in lost if (r["problem"], r["limits"]) == (p, l)]
        print(f"   {p} {'limits' if l else 'free'} n={q[0]['n']}: {n} lost, gaps {min(r['gap'] for r in q):.3g} to {max(r['gap'] for r in q):.3g};", dict(Counter(map(ending, q))))
    print(f"   gained {len(gained)} fits of {len({r['unit'] for r in gained})} problems; how MIGRAD ended:", dict(Counter(map(ending, gained))))
    print("   gained by problem:", ", ".join(f"{p} {n}" for p, n in Counter(r["problem"] for r in gained).most_common(25)))
    new = [v[k] for k in v if v[k]["wrong"] and not b[k]["wrong"]]
    gone = [v[k] for k in v if b[k]["wrong"] and not v[k]["wrong"]]
    print(f"   valid but not solved: new {len(new)} ({sum(b[r['key']]['ok'] for r in new)} solved by MIGRAD, {len(new) - sum(b[r['key']]['ok'] for r in new)} not valid with MIGRAD), gone {len(gone)} ({sum(r['ok'] for r in gone)} now solved)")

print("\n# ERRORS: largest relative deviation in a fit from MIGRAD plus HESSE, fits that both solve")
print("| Method | Which errors | Fits | Median | 90 % | > 1 % | > 10 % | none |\n|---|---|" + "---:|" * 6)
for m in ("M", "F1", "F0", "F0>M", "F1?M", "M>M", "trf"):
    for which in ("native", "hesse"):
        dev, none = [], 0
        for k, r in d[m].items():
            b = d["M"][k]
            if not (r["ok"] and b["ok"] and b.get("hesse") and b.get("hesse_ok")):
                continue
            if not r.get(which) or which == "hesse" and not r.get("hesse_ok"):
                none += 1
                continue
            with np.errstate(all="ignore"):
                x = np.max(np.abs(np.array(r[which], float) / np.array(b["hesse"], float) - 1))
            dev.append(x if np.isfinite(x) else np.inf)
        dev = np.array(dev)
        if m == "M" and which == "hesse":
            continue
        print(f"| {NAMES[m]} | {'own' if which == 'native' else 'HESSE at the end'} | {len(dev)} | {100 * np.median(dev):.2g} % | {100 * np.quantile(dev, 0.9):.2g} % | {sum(dev > 0.01)} ({100 * np.mean(dev > 0.01):.1f} %) | {sum(dev > 0.1)} ({100 * np.mean(dev > 0.1):.1f} %) | {none} |")
c = Counter()
for m in ("F0>M", "F1?M", "M>M"):
    for k, r in d[m].items():
        b = d["M"][k]
        if r["ok"] and b["ok"] and r.get("hesse") and b.get("hesse") and r.get("hesse_ok") and b.get("hesse_ok"):
            x = np.max(np.abs(np.array(r["hesse"]) / np.array(b["hesse"]) - 1))
            if x > 0.1:
                c[m, r["problem"]] += 1
print("HESSE differs by more than 10 %, by problem:", {m: [(p, n) for (q, p), n in c.most_common() if q == m][:12] for m in ("F0>M", "F1?M", "M>M")})

for m in ("F0>M", "F1?M"):
    union = sum(d[m][k]["ok"] or d["M"][k]["ok"] for k in d["M"])
    q = np.median([(d[m][k]["calls"] + d["M"][k]["calls"]) / d["M"][k]["calls"] for k in d["M"]])
    print(f"Run MIGRAD and {NAMES[m]} from the same start and take the lower value: {union} solved of {len(d['M'])}, median calls {q:.2f}")
refs = json.load(open(Path(__file__).parent / "corpus" / "references.json"))
for m in ("F0>M", "F1?M", "M>M"):
    c = Counter()
    for k, r in d[m].items():
        b = d["M"][k]
        e = refs.get("/".join(k.split("/")[:2]), {}).get("errors") if r["suite"] == "corpus" else None
        if e and r["ok"] and b["ok"] and r.get("hesse_ok") and b.get("hesse_ok"):
            x, y, e = np.array(r["hesse"]), np.array(b["hesse"]), np.array(e)
            if np.max(np.abs(x / y - 1)) > 0.1:
                c["the method" if np.max(np.abs(x / e - 1)) < np.max(np.abs(y / e - 1)) else "MIGRAD plus HESSE"] += 1
    print("HESSE differs by more than 10 %, corpus: closer to the strict reference is", NAMES[m], dict(c))

print("\n# PATCHES: fixed against base")
f, g = by([r for r in rows if not r["side"]]), by([r for r in base if not r["side"]])
print("| Method | Solved without | with | Gained | Lost | Valid, not solved without | with | Solved, not valid without | with | Calls with / without, median | all calls with / without | fits with other calls or value |\n|---|" + "---:|" * 11)
for m in ("M", "F1", "F0", "F0>M", "F1?M", "f0>M", "f1?M"):
    a, b = f[m], g[m]
    ks = [k for k in a if k in b]
    s = lambda d, key: sum(d[k][key] for k in ks)  # noqa: E731
    both = [a[k]["calls"] / b[k]["calls"] for k in ks if a[k]["ok"] and b[k]["ok"]]
    print(f"| {NAMES[m]} | {s(b, 'ok')} | {s(a, 'ok')} | {sum(a[k]['ok'] > b[k]['ok'] for k in ks)} | {sum(a[k]['ok'] < b[k]['ok'] for k in ks)} | {s(b, 'wrong')} | {s(a, 'wrong')} | {s(b, 'missed')} | {s(a, 'missed')} | {np.median(both):.2f} | {s(a, 'calls') / s(b, 'calls'):.2f} | {sum(a[k]['calls'] != b[k]['calls'] or a[k]['fval'] != b[k]['fval'] for k in ks)} |")
for lim in (False, True):
    a, b = f["F1"], g["F1"]
    ks = [k for k in a if k in b and a[k]["limits"] == lim]
    print("FUMILI strategy 1", "limits" if lim else "free", len(ks), "solved and valid: without", sum(b[k]["ok"] and b[k]["valid"] for k in ks), "with", sum(a[k]["ok"] and a[k]["valid"] for k in ks), "; solved without", sum(b[k]["ok"] for k in ks), "with", sum(a[k]["ok"] for k in ks))
rule_rows = [dict(r) for r in base if not r["side"]]
rule("the pooled main set WITHOUT the patches", rule_rows, ("F0>M", "F1?M", "f0>M", "f1?M", "F1", "F0"))

print("\n# LIMITS HIT")
for m in NAMES:
    print(m, dict(Counter(re.sub(r"^budget: ", "", r["message"])[:60] for r in main if r["method"] == m and r["message"] and m != "trf" or r["method"] == m and r["message"].startswith("budget"))))
units = defaultdict(set)
for r in main:
    units[r["unit"]].add(r["problem"])
print("\n# PROBLEMS COUNTED AS ONE:", [sorted(v) for v in units.values() if len(v) > 1])
