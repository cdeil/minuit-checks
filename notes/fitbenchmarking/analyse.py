"""All tables and figures of README.md from results.csv. usage: analyse.py results.csv [folder for figures]"""
import sys
import numpy as np
import pandas as pd

d = pd.read_csv(sys.argv[1])
d["cost"] = d["cost"].fillna(np.inf)
OK = d["flag"].isin([0, 1, 2])  # 3 exception, 4 limits not supported, 5 outside the limits, 6 time, 7 invalid option
d.loc[~OK, "cost"] = np.inf
d = d[~((d.software == "bumps") & (d.minimizer == "scipy-leastsq"))]  # name unknown to bumps 1.1
best = d.groupby(["set", "problem"])["cost"].transform("min")
d["best"] = best
d["r"] = np.where(np.isfinite(d.cost), (d.cost + 1e-300) / (best + 1e-300), np.inf)
ndf = (d.points - d.parameters).clip(lower=1)
# distance in units of the chi2 change of one standard error, errors scaled so that chi2/ndf = 1
scale = np.where(d.set == "Poisson-cost", 0.5, best / ndf)
d["delta"] = np.where(np.isfinite(d.cost), (d.cost - best) / np.maximum(scale, 1e-300), np.inf)
d["valid"] = d.flag == 0
NAME = {("minuit", "shipped", "migrad"): "MIGRAD as shipped", ("minuit", "shipped", "simplex"): "SIMPLEX as shipped",
 ("minuit", "steps-abs", "migrad"): "steps 0.1 abs(start), 0.1 for zero", ("minuit", "steps-default", "migrad"): "steps of iminuit",
 ("minuit", "tol", "migrad"): "tol = 1e-7", ("minuit", "scale", "migrad"): "errordef = cost/ndf, 2nd MIGRAD",
 ("minuit", "scale-loop", "migrad"): "the same, repeated until stable", ("minuit", "grad", "migrad"): "analytic gradient",
 ("minuit", "abs-tol", "migrad"): "abs steps + tol = 1e-7", ("minuit", "abs-loop", "migrad"): "abs steps + errordef repeated",
 ("minuit", "best-tol", "migrad"): "abs steps + tol + gradient", ("minuit", "best-loop", "migrad"): "abs steps + errordef + gradient",
 ("minuit", "tol", "simplex"): "SIMPLEX, tol = 1e-7", ("minuit", "steps-abs", "simplex"): "SIMPLEX, abs steps",
 ("minuit", "abs-tol", "simplex"): "SIMPLEX, abs steps + tol",
 ("minuit", "leastsq", "migrad-ls"): "MIGRAD, LeastSquares", ("minuit", "leastsq", "migrad-ls-grad"): "MIGRAD, LeastSquares + gradient",
 ("minuit", "leastsq", "fumili"): "FUMILI", ("minuit", "leastsq", "fumili-grad"): "FUMILI + gradient",
 ("minuit", "leastsq-tol", "migrad-ls"): "MIGRAD, LeastSquares, tol", ("minuit", "leastsq-tol", "migrad-ls-grad"): "MIGRAD, LeastSquares + gradient, tol",
 ("minuit", "leastsq-tol", "fumili"): "FUMILI, tol = 1e-7", ("minuit", "leastsq-tol", "fumili-grad"): "FUMILI + gradient, tol = 1e-7",
 ("minuit", "strategy2", "migrad"): "abs steps + errordef, strategy 2", ("minuit", "more-calls", "migrad"): "abs steps + errordef, 20000 calls",
 ("minuit", "combo", "fumili"): "FUMILI, then MIGRAD if invalid", ("minuit", "combo", "fumili-grad"): "FUMILI, then MIGRAD, gradient",
 ("minuit", "fixed", "migrad-ls"): "MIGRAD with our patches, tol", ("minuit", "fixed", "migrad-ls-grad"): "MIGRAD with our patches, tol, gradient",
 ("minuit", "fixed", "fumili"): "FUMILI with our patches, tol", ("minuit", "fixed", "fumili-grad"): "FUMILI with our patches, tol, gradient",
 ("minuit", "fixed-trs", "fumili"): "FUMILI with our patches, scaled region, tol", ("minuit", "fixed-trs", "fumili-grad"): "FUMILI with our patches, scaled region, tol, gradient",
 ("minuit", "runs5", "migrad"): "MIGRAD as shipped, num_runs = 5"}
d["name"] = [NAME.get((s, v, m), f"{m} ({s})" + (", num_runs = 5" if v == "runs5" else "")) for s, v, m in zip(d.software, d.variant, d.minimizer)]
MINUIT = [n for n in NAME.values()]
pd.set_option("display.width", 250, "display.max_rows", 500, "display.max_colwidth", 60)

def table(q, names=None, n_min=None):
    fast = q[q.valid].groupby(["set", "problem"])["seconds"].min().rename("fast")
    q = q.join(fast, on=["set", "problem"])
    g = q.groupby("name")
    t = pd.DataFrame({"fits": g.size(), "1%": g.r.apply(lambda r: (r <= 1.01).sum()), "10%": g.r.apply(lambda r: (r <= 1.1).sum()),
        "solved": g.delta.apply(lambda x: (x <= 0.01).sum()), "valid": g.valid.sum(),
        "wrong_valid": g.apply(lambda x: ((x.r > 1.01) & x.valid).sum()), "failed": g.cost.apply(lambda c: np.isinf(c).sum()),
        "calls_med": g.model_calls.median().round(0).astype(int), "calls_sum": g.model_calls.sum(), "jac_med": g.jacobian_calls.median().round(0).astype(int),
        "time_rel": g.apply(lambda x: (x.seconds / x.fast)[np.isfinite(x.cost)].median()).round(1)})
    if names is not None: t = t.loc[[n for n in names if n in t.index]]
    else: t = t.sort_values(["1%", "10%"], ascending=False)
    return t

# sets in the main tables: Mantid sets with all digits and numerical derivatives
MAIN = [("NIST", "tool"), ("SAS_modelling", "tool"), ("Neutron", "exact"), ("Muon", "exact"), ("synthetic_data", "exact"),
        ("simple_tests", "exact"), ("MultiFit", "exact"), ("CrystalField", "exact"), ("Mantid_system_tests", "exact"),
        ("Poisson-cost", "exact"), ("Lattice_QCD", "tool"), ("HOGBEN_samples", "tool")]
MAIN = [k for k in MAIN if len(d[(d.set == k[0]) & (d["mode"] == k[1])])]

def matrix(keys, names, col="r", limit=1.01):
    out = {}
    for s, m in keys:
        q = d[(d.set == s) & (d["mode"] == m)]
        g = q.groupby("name")[col]
        out[f"{s} ({q.problem.nunique()})"] = g.apply(lambda r: (r <= limit).sum())
        n = g.size()
        out[f"{s} ({q.problem.nunique()})"][n < q.problem.nunique()] = np.nan  # not run on every fit
    t = pd.DataFrame(out).reindex([n for n in names if n in set(d.name)])
    t["all"] = t.sum(axis=1, skipna=False)
    return t

def md(t):
    f = lambda v: "" if pd.isna(v) else (f"{v:g}" if isinstance(v, float) else str(v))
    print("| |" + "|".join(t.columns) + "|\n|---|" + "---:|" * len(t.columns))
    for i, r in t.iterrows(): print(f"| {i} |" + "|".join(f(v) for v in r) + "|")

def causes(s, m):
    """Why is MIGRAD as shipped not within 1 % of the best cost?"""
    q = d[(d.set == s) & (d["mode"] == m) & (d.software == "minuit")]
    r = q.pivot_table(index="problem", columns="name", values="r", aggfunc="first")
    c = q.pivot_table(index="problem", columns="name", values="model_calls", aggfunc="first")
    if "MIGRAD as shipped" not in r: return None
    flag = q[q.name == "MIGRAD as shipped"].set_index("problem").flag
    rows = []
    good = lambda *n: [k for k in n if k in r.columns]
    r = r.loc[r.index.intersection(flag.index)]
    for p in r.index[r["MIGRAD as shipped"].fillna(np.inf) > 1.01]:
        x = r.loc[p]; ok = lambda *n: any(x[k] <= 1.01 for k in good(*n))
        tol = ok("tol = 1e-7", "errordef = cost/ndf, 2nd MIGRAD", "the same, repeated until stable")
        step = ok("steps 0.1 abs(start), 0.1 for zero", "steps of iminuit")
        if tol and step: cause = "1a tolerance or first step, each alone is enough"
        elif tol: cause = "1 tolerance"
        elif step: cause = "2 first step"
        elif ok("abs steps + tol = 1e-7", "abs steps + errordef repeated"): cause = "3 tolerance and first step"
        elif q[(q.name == "MIGRAD as shipped") & (q.problem == p)].eval("cost - best").iloc[0] < 2e-4: cause = "1c tolerance: less than the EDM goal 2e-4 above the best, not within 1 % with ours"
        elif min(x.get("tol = 1e-7", np.inf), x.get("the same, repeated until stable", np.inf)) < x["MIGRAD as shipped"] / 1.5: cause = "1b tolerance, better but not within 1 %"
        elif flag[p] == 3: cause = "4 NaN parameter"
        elif flag[p] == 6: cause = "5 time limit"
        elif flag[p] in (1, 2): cause = "6 call limit or invalid"
        elif abs(x.get("tol = 1e-7", np.nan) / x["MIGRAD as shipped"] - 1) < 0.01: cause = "7 another minimum or a flat region"
        else: cause = "8 other"
        rows.append((s, p, cause, flag[p], *(round(float(x.get(k, np.nan)), 4) for k in ("MIGRAD as shipped", "tol = 1e-7", "the same, repeated until stable", "steps 0.1 abs(start), 0.1 for zero", "steps of iminuit", "analytic gradient")), int(c.loc[p, "MIGRAD as shipped"])))
    return pd.DataFrame(rows, columns="set problem cause flag shipped tol loop abs default grad calls".split())

if __name__ == "__main__":
    for (s, m), q in d.groupby(["set", "mode"]):
        b = q.groupby("problem").best.first()
        p = q.groupby("problem").first()
        print(f"\n## {s} [{m}]: {len(b)} fits, parameters {p.parameters.min()}-{p.parameters.max()}, points {p.points.min()}-{p.points.max()}, "
              f"with a start <= 0: {(p.starts_le_0 > 0).sum()}, limits: {p.limits.sum()}, best cost < 2e-4: {(b < 2e-4).sum()}, analytic Jacobian: {(p.jacobian == 'analytic').sum()}")
        print(table(q).to_string())
    OTHER = ["lm-scipy (scipy_ls)", "trf (scipy_ls)", "dogbox (scipy_ls)", "leastsq (lmfit)", "least_squares (lmfit)", "lm-bumps (bumps)", "dfols (dfo)", "Levenberg-Marquardt (mantid)",
        "BFGS (scipy)", "L-BFGS-B (scipy)", "CG (scipy)", "TNC (scipy)", "SLSQP (scipy)", "trust-constr (scipy)", "Powell (scipy)", "Nelder-Mead (scipy)", "COBYLA (scipy)", "nelder (lmfit)", "amoeba (bumps)"]
    allq0 = d[[k in MAIN for k in zip(d.set, d["mode"])]]
    print("\n# within 1 %"); md(matrix(MAIN, MINUIT + OTHER))
    print("\n# within 10 %"); md(matrix(MAIN, MINUIT + OTHER, limit=1.1))
    print("\n# solved: less than 0.01 standard errors squared above the best"); md(matrix(MAIN, MINUIT + OTHER, "delta", 0.01))
    print("\n# valid"); d["neg"] = -d.valid.astype(int); md(matrix(MAIN, MINUIT + OTHER, "neg", -1))
    print("\n# within 1 %, Mantid sets as the tool evaluates them"); md(matrix([(s, "tool") for s, m in MAIN if m == "exact"], MINUIT + OTHER))
    duel = ["MIGRAD as shipped", "abs steps + errordef repeated", "FUMILI, tol = 1e-7", "FUMILI with our patches, scaled region, tol", "trf (scipy_ls)", "lm-scipy (scipy_ls)", "leastsq (lmfit)", "least_squares (lmfit)", "BFGS (scipy)", "L-BFGS-B (scipy)", "Powell (scipy)", "Nelder-Mead (scipy)"]
    q = d[[k in MAIN and k[0] not in ("Poisson-cost", "CrystalField") for k in zip(d.set, d["mode"])]]
    w = (q.pivot_table(index=["set", "problem"], columns="name", values="r", aggfunc="first")[duel].fillna(np.inf) <= 1.01)
    t = pd.DataFrame({b: {a: int((w[a] & ~w[b]).sum()) for a in duel} for b in duel})
    t.columns = [f"{i + 1}" for i in range(len(duel))]; t.index = [f"{i + 1} {n}" for i, n in enumerate(duel)]
    print(f"\n# {len(w)} least-squares fits: row within 1 %, column not"); md(t)
    lost = ~w["abs steps + errordef repeated"] & w[["trf (scipy_ls)", "lm-scipy (scipy_ls)", "leastsq (lmfit)"]].any(axis=1)
    lo = q[(q.name == "abs steps + errordef repeated")].set_index(["set", "problem"]).loc[w.index[lost]]
    more = q[q.name == "abs steps + errordef, 20000 calls"].set_index(["set", "problem"]).r.reindex(lo.index)
    g = np.select([(lo.cost - lo.best) < 2e-4, lo.flag == 3, lo.flag == 1, lo.flag == 2], ["A narrow valley, less than 2e-4 above the best", "C NaN parameter", "B call limit", "D invalid"], "E valid, flat region or another minimum")
    LOST = pd.DataFrame({"group": g, "ratio": lo.r.round(4), "calls": lo.model_calls, "ratio with 20000 calls": more.round(4)}, index=lo.index)
    lostf = ~w["FUMILI, tol = 1e-7"] & w[["trf (scipy_ls)", "lm-scipy (scipy_ls)", "leastsq (lmfit)"]].any(axis=1)
    print("\n# a least-squares method wins against MIGRAD (abs steps + errordef):", len(LOST)); print(LOST.groupby("group").size().to_string()); print(LOST.sort_values("group").to_string())
    print("\n# a least-squares method wins against FUMILI, tol:", lostf.groupby(level=0).sum().to_dict(), "scaled region and our patches solve", int((lostf & w["FUMILI with our patches, scaled region, tol"]).sum()), "MIGRAD solves", int((lostf & w["abs steps + errordef repeated"]).sum()))
    won = w["abs steps + errordef repeated"] & ~w[["trf (scipy_ls)", "lm-scipy (scipy_ls)"]].any(axis=1)
    print("\n# MIGRAD (abs steps + errordef) wins against both trf and lm:"); print([f"{i[0]}: {i[1]}" for i in w.index[won]])
    diff = w["lm-scipy (scipy_ls)"] != w["leastsq (lmfit)"]
    print("\n# lm of SciPy and leastsq of lmfit differ:"); print([f"{i[0]}: {i[1]}: " + ("SciPy" if w.loc[i, "lm-scipy (scipy_ls)"] else "lmfit") for i in w.index[diff]])
    acc = d[(d.set == "NIST") & (d.software == "minuit") & (d.valid) & (d.r > 1.01) & d.accurate.notna()]
    print("\n# NIST, valid but above 1 %, by Minuit.accurate"); print(acc.groupby(["name", "accurate"]).size().unstack(fill_value=0).to_string())
    s = d[(d.set == "SAS_modelling") & (d.name == "FUMILI, tol = 1e-7")]
    deg = ~s.problem.str.contains(" dab | line | lorentz ")
    print("\n# FUMILI on SAS_modelling: models with scale and contrast (degenerate)", f"{int((s.r[deg] <= 1.01).sum())} of {int(deg.sum())}, the others {int((s.r[~deg] <= 1.01).sum())} of {int((~deg).sum())}")
    first = allq0[allq0.starts_le_0 > 0]
    print("\n# fits with a start value <= 0 (" + str(first.groupby(["set", "problem"]).ngroups) + "), and the others, within 1 %:")
    print({n: (int((first.r[first.name == n] <= 1.01).sum()), int((allq0.r[(allq0.name == n) & (allq0.starts_le_0 == 0)] <= 1.01).sum())) for n in ("MIGRAD as shipped", "steps 0.1 abs(start), 0.1 for zero", "steps of iminuit")})
    print({n: int(allq0.model_calls[(allq0.name == n) & (allq0.starts_le_0 > 0)].median()) for n in ("MIGRAD as shipped", "steps 0.1 abs(start), 0.1 for zero", "steps of iminuit")}, "median calls")
    c = pd.concat([causes(*k) for k in MAIN])
    print("\n# causes"); print(c.groupby("cause").size().to_string()); print(c.groupby(["cause", "set"]).size().unstack(fill_value=0).to_string()); print(c.to_string())
    allq = d[[k in MAIN for k in zip(d.set, d["mode"])]]
    print("\n# all main sets together"); md(table(allq, MINUIT + OTHER))
    print("\n# all but the sets where MIGRAD has no analytic gradient"); md(table(allq[allq.jacobian == "analytic"], MINUIT))
    r5 = d[(d.variant == "runs5") & (d.software == "minuit") & np.isfinite(d.cost)]
    n5 = d[(d.set == "NIST") & (d.variant.isin(["shipped", "runs5"])) & np.isfinite(d.cost)]
    p5 = n5.pivot_table(index=["problem", "software", "minimizer"], columns="variant", values=["model_calls", "cost", "r"], aggfunc="first").dropna()
    print("\n# NIST: five runs against one (calls: ratio, 5 if each run starts again; better: fits with a cost lower by more than 1 %)")
    print(pd.DataFrame({"calls": (p5.model_calls.runs5 / p5.model_calls.shipped).groupby(level=[1, 2]).median().round(2), "better": (p5.r.runs5 * 1.01 < p5.r.shipped).groupby(level=[1, 2]).sum()}).to_string())
    print("\n# num_runs = 5: mean time of five runs / first run, median:", (r5.seconds_mean / r5.seconds).groupby(r5.set).median().round(2).to_dict())

    if len(sys.argv) > 2:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#999999", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666",
            "text.color": "#191919", "axes.spines.top": False, "axes.spines.right": False})
        groups = {"NIST": ["NIST"], "Small-angle scattering": ["SAS_modelling"], "Neutron and muon": ["Neutron", "Muon"],
                  "Other Mantid sets": ["synthetic_data", "simple_tests", "MultiFit", "CrystalField", "Mantid_system_tests"]}
        lines = [("MIGRAD as shipped", "#257de0", "-"), ("abs steps + errordef repeated", "#f47230", "-"), ("FUMILI", "#00b894", "-"), ("trf (scipy_ls)", "#191919", "--")]
        label = {"abs steps + errordef repeated": "MIGRAD, better steps and tolerance", "trf (scipy_ls)": "SciPy least_squares (trf)"}
        fig, ax = plt.subplots(1, 4, figsize=(11, 3.1), sharey=True, layout="constrained")
        for a, (title, sets) in zip(ax, groups.items()):
            q = allq[allq.set.isin(sets)]; n = q.groupby("set").problem.nunique().sum()
            for name, color, style in lines:
                r = np.sort(np.maximum(q[q.name == name].r - 1, 1e-6)); r = r[np.isfinite(r)]
                a.step(np.r_[1e-6, r, 1e3], np.r_[0, np.arange(1, len(r) + 1), len(r)] / n, where="post", color=color, ls=style, lw=2, label=label.get(name, name))
            a.set(xscale="log", xlim=(1e-6, 1e3), ylim=(0, 1.02), title=f"{title} ({n})", xlabel="cost / best cost - 1")
            a.axvline(0.01, color="#bbbbbb", lw=1, zorder=0); a.grid(axis="y", color="#eeeeee")
        ax[0].set_ylabel("share of the fits")
        fig.legend(*ax[0].get_legend_handles_labels(), loc="outside lower center", ncols=4, frameon=False)
        fig.savefig(f"{sys.argv[2]}/accuracy-profile.png", dpi=110)
        show = ["SIMPLEX as shipped", "MIGRAD as shipped", "steps 0.1 abs(start), 0.1 for zero", "tol = 1e-7", "the same, repeated until stable", "abs steps + errordef repeated", "FUMILI", "FUMILI, tol = 1e-7",
                "trf (scipy_ls)", "lm-scipy (scipy_ls)", "leastsq (lmfit)", "BFGS (scipy)", "L-BFGS-B (scipy)", "Nelder-Mead (scipy)"]
        t = table(allq[allq.set != "Poisson-cost"], show); t = t[::-1]; y = np.arange(len(t))
        fig, ax = plt.subplots(1, 2, figsize=(9, 4), sharey=True, layout="constrained")
        col = ["#257de0" if n in MINUIT else "#999999" for n in t.index]
        for a, v, fmt, x in ((ax[0], 100 * t["1%"] / t.fits, "{:.0f}", "fits within 1 % of the best cost (%)"), (ax[1], t.calls_med, "{:.0f}", "model calls, median")):
            a.barh(y, v, color=col, height=0.6); a.set(xlabel=x); a.grid(axis="x", color="#eeeeee"); a.set_axisbelow(True)
            for i, k in zip(y, v): a.text(k, i, " " + fmt.format(k), va="center")
        names = {"the same, repeated until stable": "errordef = cost/ndf, repeated", "steps 0.1 abs(start), 0.1 for zero": "steps 0.1 abs(start)"}
        ax[0].set_yticks(y, [names.get(n, n) for n in t.index]); ax[0].set_xlim(0, 105)
        fig.savefig(f"{sys.argv[2]}/share-and-calls.png", dpi=110)
