"""Merge the records of all runs into results.csv: one row per fit and solver setting.
usage: collect.py <folder with *.jsonl> <results.csv>"""
import csv, json, math, pathlib, sys

SHORT = {"Mantid_System_Test_Data": "Mantid_system_tests", "CCPTEP_lsqfit_samples": "Lattice_QCD", "SAS_part2": "SAS_modelling", "SAS_part3": "SAS_modelling"}
rows = []
for f in sorted(pathlib.Path(sys.argv[1]).glob("*.jsonl")):
    for v in ("shipped", "steps-abs", "steps-default", "tol", "scale", "scale-loop", "grad", "abs-tol",
              "abs-loop", "best-tol", "best-loop", "leastsq", "leastsq-tol", "runs5", "strategy2", "more-calls", "combo", "fixed", "fixed-trs"):
        if f.stem.endswith("-" + v):
            variant = v
    name = f.stem[: -len(variant) - 1]
    exact = name.endswith("+exact")
    name = name.removesuffix("+exact")
    for line in f.open():
        r = json.loads(line)
        if variant in ("combo", "fixed-trs") and r["minimizer"].startswith("migrad"):
            continue  # the same as in leastsq-tol
        if r["minimizer"].endswith("-grad") and not r["analytic"] or variant == "grad" and not r["analytic"]:
            continue  # no Jacobian in this set
        if exact and r["minimizer"].endswith("-grad"):
            continue  # the Jacobian of Mantid is wrong for peaks
        x, rng = r["start"], r["ranges"]
        cost = r["cost"] if math.isfinite(r["cost"]) else ""
        t = r["runtimes"]
        at = ""
        if rng and r["params"]:
            at = sum(min(abs(p - a), abs(b - p)) < 1e-3 * (b - a) for p, (a, b) in zip(r["params"], rng) if b - a < 1e300)
        rows.append([SHORT.get(name, name), "exact" if exact else "tool", r["problem"], len(x), r["ndata"],
            sum(v <= 0 for v in x), int(bool(rng)), at, r["software"], r["minimizer"], variant,
            "analytic" if r["analytic"] and not exact else "numerical",
            f"{cost:.10g}" if cost != "" else "", r["n_model"], r["n_jac"],
            r["func_evals"] if r["func_evals"] is not None else "",
            *((f"{t[0]:.4g}", f"{sum(t) / len(t):.4g}") if math.isfinite(t[0]) else ("", "")), r["flag"],
            {True: 1, False: 0}.get(r.get("accurate"), "")])
rows = list({(r[0], r[1], r[2], r[8], r[9], r[10]): r for r in rows}.values())  # one row per fit and setting
with open(sys.argv[2], "w", newline="") as f:
    w = csv.writer(f)
    w.writerow("set,mode,problem,parameters,points,starts_le_0,limits,at_limit,software,minimizer,variant,jacobian,cost,model_calls,jacobian_calls,reported_calls,seconds,seconds_mean,flag,accurate".split(","))
    w.writerows(rows)
print(len(rows), "rows")
