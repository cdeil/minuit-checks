#!/usr/bin/env python3
"""Summarise the output of fits.cxx: fits.py <output with the goal> [<output of a build without the goal>]"""
import collections, statistics, sys

FIELDS = ("valid", "above", "limit", "error_valid", "accurate", "edm", "nfcn", "dcovar")

def read(path):
    rows = []
    for line in open(path):
        if line.startswith("#"):
            continue
        blocks = [b.split() for b in line.split("|")]
        head = blocks[0]
        row = dict(id=int(head[0]), kind=head[1], n=int(head[2]), strategy=int(head[3]), maxfcn=int(head[4]),
                   edm_goal=float(head[5]), dtrue=float(head[6]))
        for name, b in zip(("migrad", "nogoal", "goal", "default", "iminuit"), blocks[1:]):
            row[name] = dict(zip(FIELDS, [int(x) for x in b[:5]] + [float(b[5]), int(b[6]), float(b[7])]))
        rows.append(row)
    return rows

def pct(a, b):
    return f"{a} of {b} ({100 * a / b:.1f}%)" if b else f"{a} of {b}"

def quantiles(values):
    if not values:
        return "-"
    v = sorted(values)
    q = lambda f: v[min(len(v) - 1, int(f * len(v)))]
    return f"median {q(0.5):.1e}, 90% below {q(0.9):.1e}"

def summary(rows, title):
    print(f"\n## {title}: {len(rows)} fits")
    mig = collections.Counter()
    for r in rows:
        m = r["migrad"]
        mig["valid" if m["valid"] else "call limit" if m["limit"] else "above max EDM" if m["above"] else "other invalid"] += 1
    print("after MIGRAD:", dict(mig))
    groups = collections.defaultdict(list)
    for r in rows:
        a, b = r["nogoal"], r["goal"]
        groups[(a["valid"], b["valid"])].append(r)
    names = {(1, 1): "valid, stays valid", (1, 0): "valid -> invalid", (0, 1): "invalid -> valid", (0, 0): "invalid, stays invalid"}
    n_valid = len(groups[(1, 1)]) + len(groups[(1, 0)])
    # invalid without the goal because of the EDM flag, with a HESSE that worked
    flagged = [r for r in groups[(0, 0)] + groups[(0, 1)] if r["nogoal"]["above"] and not r["nogoal"]["limit"] and r["nogoal"]["error_valid"]]
    print("valid -> invalid:", pct(len(groups[(1, 0)]), n_valid), "of the minima that are valid after HESSE without the goal")
    print("invalid -> valid:", pct(len(groups[(0, 1)]), len(flagged)), "of the minima above the maximum EDM (HESSE worked)")
    for key in ((1, 1), (1, 0), (0, 1), (0, 0)):
        g = groups[key]
        if key == (0, 0):
            g = [r for r in g if r in flagged]
        far = sum(r["dtrue"] > 10 * r["edm_goal"] / (1 if r["kind"] != "gauss_nll" else 0.5) for r in g)
        label = names[key] + (" (above max EDM, HESSE worked)" if key == (0, 0) else "")
        print(f"  {label:55s} n={len(g):6d}  true distance/Up: {quantiles([r['dtrue'] for r in g])};"
              f" beyond the maximum EDM: {pct(far, len(g))}")
    return groups

def by(rows, key):
    out = collections.defaultdict(list)
    for r in rows:
        out[r[key]].append(r)
    return out

rows = read(sys.argv[1])
if len(sys.argv) > 2:
    base = read(sys.argv[2])
    same = sum(a["nogoal"] == b["nogoal"] and a["migrad"] == b["migrad"] and b["goal"] == b["nogoal"] for a, b in zip(rows, base))
    print(f"HESSE without the goal gives the same as the base build in {same} of {len(rows)} fits")
summary(rows, "all")
for s, g in sorted(by(rows, "strategy").items()):
    summary(g, f"strategy {s}")
for k, g in by(rows, "kind").items():
    summary(g, f"kind {k}")

GROUP = {"quadratic": "smooth", "quartic": "smooth", "rosenbrock": "smooth", "gauss_nll": "smooth",
         "noise": "noisy", "single": "noisy", "kink": "kink"}
far = lambda r: r["dtrue"] > 10 * r["edm_goal"] / (1 if r["kind"] != "gauss_nll" else 0.5)
print("\n## changed minima by kind of function and strategy")
print("| functions | strategy | fits | valid after MIGRAD and HESSE | valid -> invalid | of these beyond the maximum EDM | above max EDM | invalid -> valid | of these within the maximum EDM |")
print("|---|---|---|---|---|---|---|---|---|")
for group in ("smooth", "noisy", "kink"):
    for strategy in (0, 1, 2, "all"):
        g = [r for r in rows if GROUP[r["kind"]] == group and strategy in (r["strategy"], "all")]
        valid = [r for r in g if r["nogoal"]["valid"]]
        v2i = [r for r in valid if not r["goal"]["valid"]]
        flagged = [r for r in g if not r["nogoal"]["valid"] and r["nogoal"]["above"] and not r["nogoal"]["limit"] and r["nogoal"]["error_valid"]]
        i2v = [r for r in flagged if r["goal"]["valid"]]
        print(f"| {group} | {strategy} | {len(g)} | {len(valid)} | {pct(len(v2i), len(valid))} | {pct(sum(map(far, v2i)), len(v2i))} | {len(flagged)} | {pct(len(i2v), len(flagged))} | {pct(sum(not far(r) for r in i2v), len(i2v))} |")

v2i = [r for r in rows if r["nogoal"]["valid"] and not r["goal"]["valid"]]
own = [r for r in v2i if r["migrad"]["dcovar"] == 0]
print(f"\nvalid -> invalid: {len(v2i)}; MIGRAD had ended with its own HESSE in {len(own)} of them, of these beyond the maximum EDM: {pct(sum(map(far, own)), len(own))}")
rest = [r for r in v2i if r["migrad"]["dcovar"] != 0]
print(f"   MIGRAD had ended without HESSE in {len(rest)}, of these beyond the maximum EDM: {pct(sum(map(far, rest)), len(rest))}")
ratio = sorted(r["goal"]["edm"] / (10 * r["edm_goal"]) for r in own)
if ratio:
    print(f"   EDM / maximum EDM after the second HESSE, where MIGRAD ended with its own: median {ratio[len(ratio) // 2]:.2f}, 90% below {ratio[int(0.9 * len(ratio))]:.1f}")

lim = [r for r in rows if r["migrad"]["limit"]]
ok = [r for r in lim if r["goal"]["error_valid"] and r["goal"]["edm"] <= 10 * r["edm_goal"]]
print(f"\n## MIGRAD at the call limit: {len(lim)} fits; HESSE works and its EDM is within the maximum in {pct(len(ok), len(lim))}")
print(f"   these stay invalid with the goal ({sum(r['goal']['valid'] for r in ok)} valid) and are valid in iminuit ({sum(r['iminuit']['valid'] for r in ok)} valid)")
print(f"   true distance/Up of these: {quantiles([r['dtrue'] for r in ok])}; beyond the maximum EDM: {pct(sum(map(far, ok)), len(ok))}")
other = [r for r in lim if r not in ok]
print(f"   the other {len(other)}: true distance/Up {quantiles([r['dtrue'] for r in other])}; beyond the maximum EDM: {pct(sum(map(far, other)), len(other))}")

print("\n## iminuit's update_fmin against the overload with the goal")
for variant, text in (("goal", "call limit of HESSE counted from the calls of MIGRAD plus the default"), ("default", "default call limit (0)")):
    reasons = collections.Counter()
    for r in rows:
        a, b = r[variant], r["iminuit"]
        if (a["valid"], a["above"], a["limit"]) == (b["valid"], b["above"], b["limit"]):
            continue
        if r["migrad"]["limit"]:
            reasons["MIGRAD at the call limit" + (", valid in iminuit" if b["valid"] else "")] += 1
        elif a["error_valid"] != b["error_valid"]:
            reasons["HESSE out of calls in one of the two"] += 1
        elif not a["error_valid"]:
            reasons["HESSE failed in both, flags differ" + (", validity too" if a["valid"] != b["valid"] else "")] += 1
        else:
            reasons["other" + (", validity differs" if a["valid"] != b["valid"] else "")] += 1
    print(f"  {text}: differ in {sum(reasons.values())} of {len(rows)}: {dict(reasons)}")
nfcn = sum(r["goal"]["nfcn"] != r["iminuit"]["nfcn"] for r in rows)
print(f"  number of calls in the last state differs in {nfcn} of {len(rows)} fits (iminuit counts from 0)")
