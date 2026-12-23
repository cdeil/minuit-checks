#!/usr/bin/env python3
"""Tables from the outputs of run.sh: tables.py <out directory>"""
import csv, math, pathlib, sys

out = pathlib.Path(sys.argv[1])


def load(name):
    with open(out / name) as f:
        return [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f, delimiter="\t")]


def distance(r):
    """Distance from the true minimum in errors: sqrt(2 (f - fmin) / Up), exact for a parabola."""
    return math.sqrt(2 * max(r["above_min"], 0.))


def new_valid(base, rows):
    return [a for b, a in zip(base, rows) if b["valid"] != 1 and a["valid"] == 1]


CONFIGS = [("float", "1e-7", 4, "single precision, 1e-7"), ("noise", "1e-7", 4, "noise of 1e-7, 1e-7"), ("float", "1e-10", 4, "single precision, 1e-10"),
           ("exact", "8.88e-16", 8, "double, default, up to 1e8"), ("exact", "8.88e-16", 10, "double, default, up to 1e10"),
           ("exact", "8.88e-16", 12, "double, default, up to 1e12")]

print("MIGRAD alone\n")
print("| Function, precision | Strategy | Valid on `master` | farthest | Accept: newly valid | beyond 0.3 | farthest | Continue: newly valid | beyond 0.3 | farthest | calls |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
total = {"accept": [], "continue": []}
unchanged = checked = 0
for mode, eps, omax, label in CONFIGS:
    for s in (0, 1, 2):
        name = f"{mode}-{eps}-o{omax}-s{s}-only.tsv"
        base, acc, con = load("master." + name), load("accept." + name), load("continue." + name)
        ok = [r for r in base if r["valid"] == 1]
        da, dc = [distance(r) for r in new_valid(base, acc)], [distance(r) for r in new_valid(base, con)]
        total["accept"] += da
        total["continue"] += dc
        checked += len(ok)
        unchanged += sum(a == b for a, b in zip(base, con) if a["valid"] == 1)
        calls = sum(r["nfcn"] for r in con) / sum(r["nfcn"] for r in base) - 1
        print(f"| {label} | {s} | {len(ok)} | {max(map(distance, ok)):.2f} | {len(da)} | {sum(x > .3 for x in da)} | {max(da, default=0):.2f} | "
              f"{len(dc)} | {sum(x > .3 for x in dc)} | {max(dc, default=0):.2f} | {100 * calls:+.2f}% |")
print()
for v, d in total.items():
    print(f"{v}: {len(d)} newly valid, beyond 0.3 errors: {sum(x > .3 for x in d)}, beyond 1: {sum(x > 1 for x in d)}, farthest {max(d):.2f}")
print(f"fits valid on master: {checked}, with the same output line for continue: {unchanged}")

ref = load("reference.tsv")
print("\nMINOS and contours\n")
print("| Function, precision | Minuit2 | Valid fits | MINOS valid | Contour complete | MINOS error off by more than 10% | largest |")
print("|---|---|---|---|---|---|---|")
for mode, label in (("float", "single precision"), ("noise", "noise")):
    for eps in ("1e-7", "1e-10"):
        for b, name in (("master", "`master`"), ("accept", "`master`, accept"), ("continue", "`master`, continue"), ("keep", "#24774"),
                        ("keep-accept", "#24774, accept"), ("keep-continue", "#24774, continue")):
            rows = load(f"{b}.{mode}-{eps}-o4-s1-follow.tsv")
            dev = [max(abs(a["lower"] / r["lower"] - 1), abs(a["upper"] / r["upper"] - 1)) for a, r in zip(rows, ref) if a["minos"] == 1 and r["minos"] == 1]
            print(f"| {label}, {eps} | {name} | {sum(r['valid'] == 1 for r in rows)} | {sum(r['minos'] == 1 for r in rows)} | {sum(r['contour'] == 1 for r in rows)} | "
                  f"{sum(x > .1 for x in dev)} | {100 * max(dev):.1f}% |")


def valley(name):
    rows = []
    for line in open(out / name):
        par, status, edm, calls, values, errors = line.rstrip("\n").split("\t")
        offset, a, c = map(float, par.split()[:3])
        x, y = map(float, values.split())
        rows.append({"offset": offset, "valid": status.split()[0] == "1", "calls": int(calls),
                     "distance": math.sqrt(2 * (a * x * x + c * (y - x * x) ** 2)), "line": line})
    return rows


print("\nValley\n")
print("| Precision | Function value | Strategy | Valid on `master` | farthest | Continue: newly valid | beyond 0.3 | farthest | still invalid | calls |")
print("|---|---|---|---|---|---|---|---|---|---|")
for eps in ("1e-7", "default"):
    for s in (1, 2):
        base, con = valley(f"master.valley-{eps}-s{s}.txt"), valley(f"continue.valley-{eps}-s{s}.txt")
        assert all(a["line"] == b["line"] for a, b in zip(base, con) if a["valid"])
        for off in sorted({r["offset"] for r in base}):
            bb, cc = [r for r in base if r["offset"] == off], [r for r in con if r["offset"] == off]
            ok = [r["distance"] for r in bb if r["valid"]]
            new = [c["distance"] for b, c in zip(bb, cc) if not b["valid"] and c["valid"]]
            calls = sum(r["calls"] for r in cc) / sum(r["calls"] for r in bb) - 1
            print(f"| {eps} | {off:g} | {s} | {len(ok)} | {max(ok):.2f} | {len(new)} | {sum(x > .3 for x in new)} | {max(new, default=0):.2f} | "
                  f"{sum(not r['valid'] for r in cc)} | {100 * calls:+.1f}% |")
