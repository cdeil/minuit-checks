#!/usr/bin/env python3
"""Tables from the outputs of run.sh: tables.py <out directory>"""
import csv, math, pathlib, sys

out = pathlib.Path(sys.argv[1])
STATES = [("before", "before #24774"), ("master", "`master`"), ("continue", "continue"), ("minos", "continue, minos"),
          ("anycov", "continue, minos-any-covariance"), ("unbounded", "continue, minos-unbounded"), ("contours", "continue, minos-contours")]
CONFIGS = [("float", "1e-7", 4, "single precision, 1e-7"), ("noise", "1e-7", 4, "noise of 1e-7, 1e-7"), ("float", "1e-10", 4, "single precision, 1e-10"),
           ("noise", "1e-10", 4, "noise of 1e-10, 1e-10"), ("exact", "8.88e-16", 8, "double, default, up to 1e8"),
           ("exact", "8.88e-16", 10, "double, default, up to 1e10"), ("exact", "8.88e-16", 12, "double, default, up to 1e12")]
OFF = 0.21  # a point 10 % farther from the minimum than the contour has a function value that is 0.21 Up higher


def num(v):
    try:
        return float(v)
    except ValueError:
        return v


def load(name):
    with open(out / name) as f:
        return [{k: num(v) for k, v in row.items()} for row in csv.DictReader(f, delimiter="\t")]


def distance(r):
    """Distance from the true minimum in errors: sqrt(2 (f - fmin) / Up), exact for a parabola."""
    return math.sqrt(2 * max(r["above_min"], 0.))


def new_valid(base, rows):
    return [a for b, a in zip(base, rows) if b["valid"] != 1 and a["valid"] == 1]


def count(v, limit=0.1):
    return f"{sum(x > limit for x in v)} | {100 * max(v, default=0):.1f}%"


print("MIGRAD alone\n")
print("| Function, precision | Strategy | Valid on `master` | farthest | Accept: newly valid | beyond 0.3 | farthest | Continue: newly valid | beyond 0.3 | farthest | calls |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
total = {"accept": [], "continue": []}
unchanged = checked = 0
for mode, eps, omax, label in CONFIGS:
    if (mode, eps) == ("noise", "1e-10"):
        continue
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


def ends(a, r):
    """How far the ends of the MINOS interval are from the exact ones, in units of the exact errors."""
    return max(abs(a["value0"] + a["lower"] - r["value0"] - r["lower"]) / abs(r["lower"]),
               abs(a["value0"] + a["upper"] - r["value0"] - r["upper"]) / abs(r["upper"]))


def points(text):
    return sorted(float(x) for x in text.split(",")) if text not in ("-", "") else []


def minos_stats(rows, ref):
    err, end, contours = [], [], []
    for a, r in zip(rows, ref):
        if a["minos"] == 1 and r["minos"] == 1:
            err.append(max(abs(a["lower"] / r["lower"] - 1), abs(a["upper"] / r["upper"] - 1)))
            end.append(ends(a, r))
        pa, pr = points(a["contour_points"]), points(r["contour_points"])
        if len(pa) == 8 and len(pr) == 8:
            contours.append(max(abs(x - y) for x, y in zip(pa, pr)))
    return err, end, contours


print("\nMINOS and contours, main fit at strategy 1\n")
print("| Function, precision | Minuit2 | Valid fits | MINOS valid | Contour complete | MINOS error off by more than 10% | largest | "
      "End of the interval off by more than 10% | largest | Contours with a point off by more than 10% |")
print("|---|---|---|---|---|---|---|---|---|---|")
worst = {}
for s in (1, 0, 2):
    for mode, eps, omax, label in CONFIGS:
        ref = load(f"zero.zero-0-o{omax}-s{s}-follow.tsv")
        for tag, name in STATES:
            rows = load(f"{tag}.{mode}-{eps}-o{omax}-s{s}-follow.tsv")
            err, end, contours = minos_stats(rows, ref)
            w = worst.setdefault((s, tag), dict(minos=0, contour=0, err=[], end=[], contours=[]))
            w["minos"] += sum(r["minos"] == 1 for r in rows)
            w["contour"] += sum(r["contour"] == 1 for r in rows)
            w["err"] += err
            w["end"] += end
            w["contours"] += contours
            if s == 1:
                print(f"| {label} | {name} | {sum(r['valid'] == 1 for r in rows)} | {sum(r['minos'] == 1 for r in rows)} | {sum(r['contour'] == 1 for r in rows)} | "
                      f"{count(err)} | {count(end)} | {sum(x > OFF for x in contours)} of {len(contours)} |")

print("\nMINOS and contours, all seven rows together\n")
print("| Strategy of the main fit | Minuit2 | MINOS valid | Contour complete | MINOS error off by more than 10% | largest | "
      "End of the interval off by more than 10% | largest | Contours with a point off by more than 10% |")
print("|---|---|---|---|---|---|---|---|---|")
for s in (0, 1, 2):
    for tag, name in STATES:
        w = worst[(s, tag)]
        print(f"| {s} | {name} | {w['minos']} | {w['contour']} | {count(w['err'])} | {count(w['end'])} | {sum(x > OFF for x in w['contours'])} of {len(w['contours'])} |")


def valley(name):
    rows = []
    for line in open(out / name):
        g = line.rstrip("\n").split("\t")
        offset, a, c = map(float, g[0].split()[:3])
        x, y = map(float, g[4].split())
        r = {"offset": offset, "a": a, "c": c, "valid": g[1].split()[0] == "1", "calls": int(g[3]), "x": x, "y": y,
             "distance": math.sqrt(2 * (a * x * x + c * (y - x * x) ** 2)), "line": line, "follow": None}
        if len(g) > 6:
            f = g[6].split()
            r["follow"] = dict(x=(f[0] == "1", float(f[1]), float(f[2])), y=(f[3] == "1", float(f[4]), float(f[5])), contour=f[6] == "1",
                               points=[] if f[7] == "-" else [float(v) for v in f[7].split(",")])
        rows.append(r)
    return rows


print("\nValley, MIGRAD alone\n")
print("| Precision | Function value | Strategy | Valid on `master` | farthest | Continue: newly valid | beyond 0.3 | farthest | still invalid | calls |")
print("|---|---|---|---|---|---|---|---|---|---|")
for eps in ("1e-7", "default"):
    for s in (1, 2):
        base, con = valley(f"master.valley-{eps}-s{s}-only.txt"), valley(f"continue.valley-{eps}-s{s}-only.txt")
        assert all(a["line"] == b["line"] for a, b in zip(base, con) if a["valid"])
        for off in sorted({r["offset"] for r in base}):
            bb, cc = [r for r in base if r["offset"] == off], [r for r in con if r["offset"] == off]
            ok = [r["distance"] for r in bb if r["valid"]]
            new = [c["distance"] for b, c in zip(bb, cc) if not b["valid"] and c["valid"]]
            calls = sum(r["calls"] for r in cc) / sum(r["calls"] for r in bb) - 1
            print(f"| {eps} | {off:g} | {s} | {len(ok)} | {max(ok):.2f} | {len(new)} | {sum(x > .3 for x in new)} | {max(new, default=0):.2f} | "
                  f"{sum(not r['valid'] for r in cc)} | {100 * calls:+.1f}% |")


def exact_interval(r, par):
    a, c = r["a"], r["c"]
    if par == "x":
        return -1 / math.sqrt(a), 1 / math.sqrt(a)
    return -1 / math.sqrt(c), (1 / a + a / (4 * c) if c > a * a / 4 else 1 / math.sqrt(c))


def valley_stats(rows):
    res = {"valid": sum(r["valid"] for r in rows), "contour": 0, "saddle": 0, "other": 0}
    for par in "xy":
        dev = []
        for r in rows:
            if r["follow"] and r["follow"][par][0]:
                lo, up = exact_interval(r, par)
                dev.append(max(abs(r[par] + r["follow"][par][1] - lo) / abs(lo), abs(r[par] + r["follow"][par][2] - up) / up))
        res[par] = dev
    for r in rows:
        if not (r["follow"] and r["follow"]["contour"]):
            continue
        res["contour"] += 1
        # MnContours minimizes in x at the upper end of y from x = 0, a saddle point, and can stay there: also without any change
        saddle = r["c"] * exact_interval(r, "y")[1] ** 2
        bad = [v for v in r["follow"]["points"] if abs(v - 1) > OFF]
        if bad:
            res["other" if any(abs(v - saddle) > 0.1 * saddle for v in bad) else "saddle"] += 1
    return res


print("\nValley, MINOS and contours\n")
print("| Precision, function values | Strategy | Minuit2 | Valid fits | MINOS of x valid | end off by more than 10% | largest | MINOS of y valid | end off by more than 10% | largest | "
      "Contour complete | with the saddle point | with another point off by more than 10% |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for s, mode in ((1, "follow"), (2, "follow"), (0, "follow"), (0, "hesse")):
    for eps, label in (("zero", "default, no offset"), ("1e-7", "1e-7, 100 to 1e5"), ("default", "default, 1e6 to 1e9")):
        for tag, name in STATES:
            f = out / f"{tag}.valley-{eps}-s{s}-{mode}.txt"
            if not f.exists():
                continue
            st = valley_stats(valley(f.name))
            print(f"| {label} | {s}{', then HESSE' if mode == 'hesse' else ''} | {name} | {st['valid']} | {len(st['x'])} | {count(st['x'])} | {len(st['y'])} | {count(st['y'])} | "
                  f"{st['contour']} | {st['saddle']} | {st['other']} |")
