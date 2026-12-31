import csv
import sys
from collections import Counter
from pathlib import Path


def load(path):
    with open(path) as stream:
        data = {}
        for r in csv.DictReader(stream, delimiter=" "):
            key = int(r["id"])
            if key in data:
                raise ValueError(f"{path} duplicate {key}")
            data[key] = {k: float(v) for k, v in r.items()}
        if not data:
            raise ValueError(f"{path} empty sample")
        return data


def scenario(q):
    return f"#{int(q['id'])} strat={int(q['strat'])} offset={int(q['offset'])} bound={int(q['bound'])} up={q['up']:.5g} scale={int(q['unit'])}"


def valid(q, side):
    return bool(q["valid_" + side])


def err(q, side, use_true=False):
    return abs(q[side] - q[("true_" if use_true else "fit_") + side]) / abs(
        q[("true_" if use_true else "fit_") + side]
    )


def compare(base, candidate, oracle):
    print("Run", next(iter(base.values()))["single"])
    delta = {what: Counter() for what in ("all", "strat", "offset", "bound", "unit")}
    worst_side, worst_cont = [], []
    examples = []
    for i, b in base.items():
        p = candidate[i]
        o = oracle[i]
        assert all(b[k] == p[k] for k in ("valid", "cov", "gap", "x0"))
        d = Counter()
        d["fit"] = int(b["valid"])
        d["accurate_fit"] = int(b["valid"] and b["gap"] < 0.005)
        d["mismatch_init_calls"] = int(p["calls_minos"] != p["count_minos"])
        d["mismatch_contour_calls"] = int(
            p["all_contour_calls"] != p["min_contour_calls"]
        )
        d["mismatch_contour_calls_base"] = int(
            b["all_contour_calls"] != b["min_contour_calls"]
        )
        if d["fit"]:
            d["interval0"] = int(valid(b, "lo") and valid(b, "hi"))
            d["interval1"] = int(valid(p, "lo") and valid(p, "hi"))
            d["interval_regression"] = d["interval0"] and not d["interval1"]
            d["interval_improvement"] = d["interval1"] and not d["interval0"]
            d["calls_minos0"] += b["calls_minos"]
            d["calls_minos1"] += p["calls_minos"]
            for side in ("lo", "hi"):
                d["side0"] += valid(b, side)
                d["side1"] += valid(p, side)
                d["lost_side"] += valid(b, side) and not valid(p, side)
                d["won_side"] += valid(p, side) and not valid(b, side)
                if valid(b, side) and err(b, side) < 0.03 and not valid(p, side):
                    d["lost_good_side"] += 1
                    examples.append(
                        (i, side, err(b, side), b["calls_minos"], p["calls_minos"])
                    )
                d["bad0"] += valid(b, side) and err(b, side) > 0.03
                d["bad1"] += valid(p, side) and err(p, side) > 0.03
                newly_bad = (
                    valid(p, side)
                    and err(p, side) > 0.03
                    and not (valid(b, side) and err(b, side) > 0.03)
                )
                d["badnew"] += newly_bad
                if newly_bad:
                    worst_side.append(
                        (
                            err(p, side),
                            side,
                            p[side],
                            p["fit_" + side],
                            p["gap"],
                            b["valid_" + side],
                            p["calls_minos"],
                            b["calls_minos"],
                            scenario(p),
                        )
                    )
                if (
                    valid(p, side)
                    and valid(o, side)
                    and abs(o[side] - p[side]) / abs(o[side]) > 0.03
                ):
                    d["double_bad1"] += 1
                    d["double_bad1_lowgap"] += p["gap"] < 0.005
            d["contour0"] = int(b["size"] == 8)
            d["contour1"] = int(p["size"] == 8)
            d["calls_contour0"] += b["all_contour_calls"]
            d["calls_contour1"] += p["all_contour_calls"]
            d["contour_bad0"] = d["contour0"] and b["level"] > 0.03
            d["contour_bad1"] = d["contour1"] and p["level"] > 0.03
            d["contour_bad_new"] = d["contour_bad1"] and not d["contour_bad0"]
            if d["contour_bad_new"]:
                worst_cont.append((p["level"], b["level"], b["size"], scenario(p)))
            d["contour_lost"] = d["contour0"] and not d["contour1"]
            d["contour_good_lost"] = d["contour_lost"] and not d["contour_bad0"]
            d["contour_won"] = d["contour1"] and not d["contour0"]
        delta["all"].update(d)
        for k in ("strat", "offset", "bound", "unit"):
            for key, n in d.items():
                delta[k][p[k], key] += n
    for group, d in delta.items():
        levels = sorted({k[0] for k in d} if group != "all" else {""})
        cols = (
            "fit",
            "accurate_fit",
            "interval0",
            "interval1",
            "interval_improvement",
            "interval_regression",
            "side0",
            "side1",
            "won_side",
            "lost_side",
            "lost_good_side",
            "bad0",
            "bad1",
            "badnew",
            "double_bad1",
            "double_bad1_lowgap",
            "contour0",
            "contour1",
            "contour_won",
            "contour_lost",
            "contour_good_lost",
            "contour_bad0",
            "contour_bad1",
            "contour_bad_new",
            "calls_minos0",
            "calls_minos1",
            "calls_contour0",
            "calls_contour1",
            "mismatch_init_calls",
            "mismatch_contour_calls_base",
            "mismatch_contour_calls",
        )
        if group == "all":
            print(" ".join(f"{k}={int(d[k])}" for k in cols))
        else:
            print(group, " ".join(cols))
            for level in levels:
                print(level, " ".join(str(int(d[level, k])) for k in cols))
        if "--short" in sys.argv:
            break
    print("Worst newly bad sides", *sorted(worst_side, reverse=True)[:12], sep="\n")
    print("Worst newly bad contours", *sorted(worst_cont, reverse=True)[:12], sep="\n")
    print("Good sides lost", *examples[:40], sep="\n")
    print()


if __name__ == "__main__":
    base, candidate, oracle = (load(Path(p)) for p in sys.argv[1:4])
    compare(base, candidate, oracle)
