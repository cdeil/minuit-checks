import csv
import sys


def load(path):
    with open(path) as stream:
        return [{key: float(value) for key, value in row.items()}
                for row in csv.DictReader(stream, delimiter=" ", skipinitialspace=True)]


a, b = map(load, sys.argv[1:])
assert len(a) == len(b)
rows = list(zip(a, b))
for x, y in rows:
    assert all(x[key] == y[key] for key in list(x)[:26])
fit_rows = [(x, y) for x, y in rows if x["fit"] and x["min"] <= 1e-4 *
            (1 - 2 * x["flat"])]
unbounded = [(x, y) for x, y in fit_rows if x["mode"] not in (2, 5, 9, 11)]
changed = [(x, y) for x, y in fit_rows if
           any(x[key] != y[key] for key in ("points", "worst", "radius", "reversed", "gap", "winding"))
           and x["points"] + y["points"] > 0]


def complete(r):
    return r["points"] == r["count"]


def reliable(r, threshold):
    return complete(r) and abs(r["worst"]) <= threshold


def summary(label, predicate, collection=fit_rows):
    safe = [(x, y) for x, y in collection if predicate(x) and not predicate(y)]
    gains = [(x, y) for x, y in collection if predicate(y) and not predicate(x)]
    print(label, sum(predicate(x) for x, _ in collection), sum(predicate(y) for _, y in collection),
          "gains", len(gains), "losses", len(safe))
    return safe


def case(x, y):
    print(int(x["id"]), "mode", int(x["mode"]), "shape", int(x["shape"]), "strategy", int(x["strategy"]),
          "points", (x["points"], y["points"]), "worst", (x["worst"], y["worst"]),
          "radius", (x["radius"], y["radius"]), "reverse", (x["reversed"], y["reversed"]),
          "gap", (x["gap"], y["gap"]), "winding", (x["winding"], y["winding"]),
          "calls", (x["actual"], y["actual"]), "reports", (x["calls"], y["calls"]))


print("qualified", len(fit_rows), "unbounded", len(unbounded), "changed coordinates", len(changed))
print("calls", *(sum(pair[i]["actual"] for pair in fit_rows) for i in range(2)))
print("mismatches", *(sum(pair[i]["actual"] != pair[i]["calls"] for pair in fit_rows) for i in range(2)))
fails = summary("complete", complete)
for threshold in (0.01, 0.02, 0.03, 0.05, 0.1):
    lost = summary(f"complete {threshold}", lambda r: reliable(r, threshold))
    for x, y in sorted(lost, key=lambda pair: pair[1]["points"] - pair[0]["points"])[:6]:
        case(x, y)
for threshold in (0.01, 0.02, 0.05, 0.1):
    lost = summary(f"radial {threshold}", lambda r: complete(r) and r["radius"] <= threshold, unbounded)
    for x, y in sorted(lost, key=lambda pair: pair[1]["points"] - pair[0]["points"])[:6]:
        case(x, y)
lost = summary("coverage", lambda r: complete(r) and r["reversed"] < .01 and r["gap"] < .35 and
               abs(r["winding"] - 1.) < .001 and r["radius"] < .05, unbounded)
for x, y in sorted(lost, key=lambda pair: pair[1]["points"] - pair[0]["points"])[:12]:
    case(x, y)
print("lowest base absolute level error among count losses")
for x, y in sorted(fails, key=lambda pair: abs(pair[0]["worst"]))[:12]:
    case(x, y)
