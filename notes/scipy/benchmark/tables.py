"""tables.py DIR [PART...]: print the tables of the benchmark as Markdown."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(sys.argv[1])
ORDER = [
    "migrad0", "migrad1", "migrad2", "simplex", "simplex+migrad", "BFGS", "L-BFGS-B", "SLSQP", "trust-constr", "CG", "TNC",
    "Nelder-Mead", "Powell", "COBYQA", "COBYLA", "Newton-CG:h", "trust-constr:h", "dogleg:h", "trust-ncg:h", "trust-krylov:h", "trust-exact:h",
    "lm", "trf", "trf-scaled", "dogbox", "lmfit",
]  # fmt: skip
NAMES = {"migrad0": "MIGRAD, strategy 0", "migrad1": "MIGRAD, strategy 1", "migrad2": "MIGRAD, strategy 2", "simplex": "SIMPLEX", "simplex+migrad": "SIMPLEX, then MIGRAD"}
NAMES |= {"lm": "`least_squares` lm", "trf": "`least_squares` trf", "trf-scaled": "`least_squares` trf, `x_scale=\"jac\"`", "dogbox": "`least_squares` dogbox"}


def name(s):
    wrap = ""
    if s[:3] in ("M0:", "M1:"):
        wrap, s = f"`Minuit.scipy`, strategy {s[1]}: ", s[3:]
    s, _, v = s.partition("/")
    v = {"": "", "x0": ", divided by start", "eps": ", noise known", "step": ", good steps"}[v]
    return wrap + NAMES.get(s, s.replace(":h", " with Hessian")) + v


def load(part, keys):
    path = HERE / f"{part}.jsonl"
    rows = [json.loads(line) for line in open(path)] if path.exists() else []
    fits = defaultdict(list)
    for r in rows:
        r["key"] = tuple(r.get(k) for k in keys)
        hidden = ("start", "i", "mode", "noise", "where", *(() if part == "box" else ("decades",)))
        r["problem_key"] = tuple(r.get(k) for k in keys if k not in hidden or k == "where" and r.get(k) == "minimum at limit")
        fits[r["problem_key"]].append(r)
    better = 0
    for f in fits.values():
        best = min(r["fval"] for r in f)
        goal = f[0].get("goal", 0.01)
        better += best < f[0]["ref"] - goal
        for r in f:
            r["ref"] = min(r["ref"], best)
            gap = r["fval"] - r["ref"]
            r["ok"] = bool(abs(gap) < goal)
            r["early"] = r["claim"] and not r["ok"] and r.get("drop", 0) > goal
            r["other"] = r["claim"] and not r["ok"] and not r["early"]
            r["missed"] = r["ok"] and not r["claim"]
    print(f"\n<!-- {part}: {len(rows)} runs, {len({r['key'] for r in rows})} fits, reference lowered for {better} problems -->")
    return rows


def group(rows, *keys):
    d = defaultdict(list)
    for r in rows:
        d[tuple(r.get(k) for k in keys)].append(r)
    return d


def short(v):
    """Two digits, without exponents for the numbers that occur here."""
    return f"{v:.0f}" if v >= 99.5 else f"{v:.2g}"


def pct(rows, key):
    return f"{100 * np.mean([r[key] for r in rows]):.0f} %" if rows else ""


def ratio(rows, base, value):
    """Geometric mean of value relative to the base solver, for fits that both solve."""
    b = {r["key"]: value(r) for r in base if r["ok"]}
    q = [value(r) / b[r["key"]] for r in rows if r["ok"] and b.get(r["key"]) and value(r)]
    return short(np.exp(np.mean(np.log(q)))) if len(q) > 4 else ""


def calls(r):
    return r["calls"] + r["grads"]


def reached(r):
    return sum(r["reached"]["fit"]) if "fit" in r["reached"] else None


def table(head, lines):
    print("\n| " + " | ".join(head) + " |\n|---|" + "---:|" * (len(head) - 1))
    for line in lines:
        print("| " + " | ".join(str(v) for v in line) + " |")


def error(rows):
    e = [np.max(np.abs(np.array(r["err"]) - 1)) for r in rows if r["ok"] and r.get("err")]
    if not e:
        return "none", "", ""
    e = np.nan_to_num(e, nan=np.inf)
    good = lambda v: f"{short(100 * v)} %" if v < 1 else f"factor {short(1 + v)}"  # noqa: E731
    return good(np.median(e)), good(np.quantile(e, 0.9)), len(e)


def part_corpus():
    rows = load("corpus", ("problem", "limits", "start", "i"))
    lsq = {r["key"] for r in rows if r["solver"] == "trf"}
    d = [r for r in rows if r["setting"] == "default"]
    for limits in (False, True):
        for squares in (True, False):
            sub = [r for r in d if r["limits"] == limits and (not squares or r["key"] in lsq)]
            if not sub:
                continue
            g = {k[0]: v for k, v in group(sub, "solver").items()}
            base = g["migrad1"]
            print(f"\n**{'With' if limits else 'Without'} limits, {'fits that least-squares methods can do' if squares else 'all fits'}: {len(base)} fits**")
            table(
                ["Method", "Solved", "Stopped early", "Other minimum", "Solved, but says no", "Calls", "Calls to get there", "Time"],
                [[name(s), pct(g[s], "ok"), pct(g[s], "early"), pct(g[s], "other"), pct(g[s], "missed"), ratio(g[s], base, calls), ratio(g[s], base, reached), ratio(g[s], base, lambda r: r["ms"])] for s in ORDER if s in g],
            )  # fmt: skip
    print("\n**Solved by kind of start and source**")
    g = group(d, "solver", "start")
    starts = [k for k in ("near", "middle", "far") if any(q[1] == k for q in g)]
    table(["Method", *starts], [[name(s), *(pct(g[s, k], "ok") for k in starts)] for s in ORDER if (s, "near") in g])
    print("\n**Sensitivity to the stopping tolerance**: solved / stopped early / calls relative to MIGRAD with strategy 1 and default tolerance")
    g = group([r for r in rows if r["key"] in lsq], "solver", "setting")
    base = g["migrad1", "default"]
    settings = ("default", "matched", "tight", "own")
    table(["Method", *settings], [[name(s), *(f"{pct(g[s, k], 'ok')} / {pct(g[s, k], 'early')} / {ratio(g[s, k], base, calls)}" for k in settings)] for s in ORDER if (s, "default") in g])
    print("\n**Direct against `Minuit.scipy`** (default tolerance)")
    lines = []
    for s in ORDER:
        if ("M1:" + s, "default") in (q := group(rows, "solver", "setting")):
            a, b, c, e = q[s, "default"], q["M0:" + s, "default"], q["M1:" + s, "default"], q["M1:" + s, "own"]
            wrong = lambda v: f"{100 * np.mean([r['claim'] and not r['ok'] for r in v]):.0f} %"  # noqa: E731
            same = {r["key"]: r["ok"] for r in a}
            lost = sum(same[r["key"]] and not r["ok"] for r in b), sum(not same[r["key"]] and r["ok"] for r in b)
            lines.append([s, pct(a, "ok"), pct(c, "ok"), pct(e, "ok"), f"{lost[0]} / {lost[1]}", *(pct(v, "early") for v in (a, b, c)), *(wrong(v) for v in (a, c)), *(pct(v, "missed") for v in (a, b, c))])
    table(["Method", "Solved: direct", "wrapper", "wrapper, own call limit", "lost / won", "Early: direct", "strategy 0", "strategy 1", "Wrong claim: direct", "strategy 1", "Solved but no: direct", "strategy 0", "strategy 1"], lines)
    errors([r for r in rows if r["setting"] == "default"])
    print("\n**Accuracy of the parameters**: largest distance from the minimum in units of the error, fits that are solved: median / 90 %")
    g = group(d, "solver")
    table(["Method", "median", "90 %"], [[name(s), *(f"{v:.1g}" for v in np.quantile([r["dx"] for r in g[(s,)] if r["ok"] and "dx" in r and r["dx"] < 1e3], (0.5, 0.9)))] for s in ORDER if (s,) in g])


def errors(rows):
    print("\n**Errors**: largest deviation from the reference in a fit, median and 90 % quantile, fits that are solved")
    g = group(rows, "solver")
    more = [p + s for p in ("M0:", "M1:") for s in ORDER]
    table(["Method", "median", "90 %", "fits"], [[name(s), *error(g[(s,)])] for s in ORDER + more if (s,) in g and error(g[(s,)])[0] != "none"])


# concave functions in a box have a minimum in each corner, the others have lower minima than the known ones
LEFT_OUT = ("NCVXBQP", "DIAGIQ", "LUKSAN12", "LUKSAN22", "FREURONE")


def collections():
    """Least squares on the scale of a chi-square, other functions scaled to 1000 between start and minimum."""
    keys = ("problem", "source", "seed", "mode")
    rows = [r for r in load("collections", keys) if r["kind"] == "least squares"] + load("general", keys)
    # above 24 parameters half of the fits without a gradient end at the time limit
    return [r for r in rows if not r["problem"].startswith(LEFT_OUT) and r["n"] < 25]


def part_collections():
    rows = collections()
    kinds = [("least squares", False), ("least squares", True), ("general", False), ("general", True)]
    for mode in ("numerical", "analytical"):
        sub = [r for r in rows if r["mode"] == mode]
        for kind, lim in kinds:
            part = [r for r in sub if r["kind"] == kind and r["limits"] == lim]
            if not part:
                continue
            g = {k[0]: v for k, v in group(part, "solver").items()}
            base = g["migrad1"]
            print(f"\n**{mode} gradient, {kind}, {'with' if lim else 'without'} limits**: {len({r['problem'] for r in base})} problems, {len(base)} fits")
            table(
                ["Method", "Solved", "Stopped early", "Other minimum", "Solved, but says no", "Calls", "Calls to get there"],
                [[name(s), pct(g[s], "ok"), pct(g[s], "early"), pct(g[s], "other"), pct(g[s], "missed"), ratio(g[s], base, calls), ratio(g[s], base, reached)] for s in ORDER if s in g],
            )  # fmt: skip
    print("\n**Solved by collection, numerical gradient**")
    g = group([r for r in rows if r["mode"] == "numerical"], "solver", "source")
    sources = list(dict.fromkeys(r["source"] for r in rows))
    table(["Method", *sources], [[name(s), *(pct(g[s, k], "ok") for k in sources)] for s in ORDER if any((s, k) in g for k in sources)])


def part_box():
    rows = load("box", ("problem", "seed", "decades", "mode"))
    for mode in ("numerical", "analytical"):
        matrix([r for r in rows if r["mode"] == mode], "decades", (1, 3, 5), f"Convex quadratic function in a box, {mode} gradient", ["condition 10", "1e3", "1e5"], extra=["M1:" + s for s in ORDER])


def part_size():
    rows = load("size", ("problem", "n", "seed", "start", "mode"))
    for mode in ("numerical", "analytical"):
        for fits in (True, False):
            sub = [r for r in rows if r["mode"] == mode and (r["problem"] != "valley") == fits]
            for r in sub:
                r["size"] = {4: 5, 19: 20, 49: 50}.get(r["n"], r["n"])
            g = group(sub, "solver", "size")
            sizes = sorted({r["size"] for r in sub})
            print(f"\n**{mode} gradient, {'fits' if fits else 'curved valley'}**: solved, median number of calls (values + gradients), median ms. Fits per size: {[len(g['migrad1', k]) for k in sizes]}")
            med = lambda v, f: f"{np.median([f(r) for r in v if r['ok']]):.0f}" if any(r["ok"] for r in v) else "-"  # noqa: E731
            table(["Method", *(f"{k}" for k in sizes)], [[name(s), *(f"{pct(g[s, k], 'ok')}, {med(g[s, k], calls)}, {med(g[s, k], lambda r: r['ms'])} ms" if g[s, k] else "" for k in sizes)] for s in ORDER if any((s, k) in g for k in sizes)])
    print("\nErrors against the exact Hessian, numerical gradient")
    errors([r for r in rows if r["mode"] == "numerical" and r["problem"] != "valley"])
    print("\nErrors against the exact Hessian, analytical gradient")
    errors([r for r in rows if r["mode"] == "analytical" and r["problem"] != "valley"])


def matrix(rows, key, values, title, labels=None, extra=()):
    g = group(rows, "solver", key)
    print(f"\n**{title}**: solved / claims success but is wrong. Fits per column: {[len(g['migrad1', v]) for v in values]}")
    wrong = lambda v: f"{100 * np.mean([r['claim'] and not r['ok'] for r in v]):.0f} %"  # noqa: E731
    solvers = [s + e for s in ORDER + list(extra) for e in ("", "/x0", "/eps", "/step") if any((s + e, v) in g for v in values)]
    table(["Method", *(labels or map(str, values))], [[name(s), *(f"{pct(g[s, v], 'ok')} / {wrong(g[s, v])}" if g[s, v] else "" for v in values)] for s in solvers])


def part_limits():
    rows = load("limits", ("problem", "n", "seed", "where"))
    where = ("minimum inside", "start near limit", "start on limit", "minimum at limit")
    matrix(rows, "where", where, "Limits", extra=["M1:" + s for s in ORDER])
    out = defaultdict(int)
    for r in rows:
        out[r["solver"]] += r.get("outside", 0) > 0
    print("\nResults outside of the limits:", dict((k, v) for k, v in out.items() if v))
    g = group([r for r in rows if r["where"] == "minimum at limit"], "solver")
    print("calls relative to MIGRAD, minimum at limit:", {k[0]: ratio(v, g[("migrad1",)], calls) for k, v in g.items()})


def part_scale():
    rows = load("scale", ("problem", "n", "seed", "decades"))
    matrix(rows, "decades", (0, 2, 4, 6), "Largest ratio of the units of two parameters", ["1", "100", "10,000", "1,000,000"])
    g = group(rows, "solver", "decades")
    print("\ncalls relative to MIGRAD at 1e6:", {k[0]: ratio(v, g["migrad1", 6], calls) for k, v in g.items() if k[1] == 6})


def part_noise():
    rows = load("noise", ("problem", "n", "seed", "start", "noise"))
    matrix(rows, "noise", (0, 1e-10, 1e-6), "Relative noise of the function", ["0", "1e-10", "1e-6"])


def part_typical():
    rows = load("typical", ("problem", "seed", "limits"))
    for limits in (False, True):
        sub = [r for r in rows if r["limits"] == limits]
        g = group(sub, "solver", "problem")
        cases = list(dict.fromkeys(r["problem"] for r in rows))
        cases.sort(key=lambda c: (c.split()[0] != "least", c.split()[0], int(c.split()[-1])))
        print(f"\n**{'With' if limits else 'Without'} limits**: solved, median calls, median ms")
        med = lambda v, k: f"{np.median([r[k] for r in v]):.3g}"  # noqa: E731
        solvers = ORDER + ["M1:" + s for s in ORDER]
        table(["Method", *cases], [[name(s), *(f"{pct(g[s, c], 'ok')}, {med(g[s, c], 'calls')}, {med(g[s, c], 'ms')}" if g[s, c] else "" for c in cases)] for s in solvers if any((s, c) in g for c in cases)])
    errors(rows)


def part_overhead():
    rows = load("overhead", ("n",))
    g = group(rows, "solver", "n")
    print("\n**Microseconds spent in the solver per call of the function**")
    table(["Method", "2", "10", "50"], [[name(s), *(f"{min(r['us'] for r in g[s, n]):.3g}" for n in (2, 10, 50))] for s in ORDER if (s, 2) in g])


for part in sys.argv[2:] or ("corpus", "collections", "box", "size", "limits", "scale", "noise", "typical", "overhead"):
    print(f"\n## {part}")
    globals()["part_" + part]()
