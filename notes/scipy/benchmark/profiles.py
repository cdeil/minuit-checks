"""profiles.py DIR OUT: performance profiles (Dolan and More 2002) and data profiles (More and Wild 2009).

A solver reaches accuracy t when it finds f <= fmin + t * (f(start) - fmin). The cost is the number of
function calls until then, including the calls for numerical gradients. All fits use numerical gradients.
"""

import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("svg")
import matplotlib.pyplot as plt  # noqa: E402

SHOWN = {
    "migrad1": ("MIGRAD", "#257de0", "-"), "BFGS": ("BFGS", "#f47230", "-"), "L-BFGS-B": ("L-BFGS-B", "#00b894", "-"),
    "SLSQP": ("SLSQP", "#f2a600", "-"), "trust-constr": ("trust-constr", "#ee7fac", "-"), "Nelder-Mead": ("Nelder-Mead", "#008a17", "--"),
    "COBYQA": ("COBYQA", "#6a4ce2", "--"), "Powell": ("Powell", "#ec4647", "--"),
}  # fmt: skip
MORE = {"migrad0": "MIGRAD, strategy 0", "migrad2": "MIGRAD, strategy 2", "simplex": "SIMPLEX", "simplex+migrad": "SIMPLEX, then MIGRAD", "CG": "CG", "TNC": "TNC", "COBYLA": "COBYLA"}
LEVELS = ("1e-3", "1e-5", "1e-7")
RATIOS, BUDGETS = (1, 2, 5, 10), (10, 30, 100, 300, 1000)


LEFT_OUT = ("NCVXBQP", "DIAGIQ", "LUKSAN12", "LUKSAN22", "FREURONE")  # see tables.py


def load(folder, parts, limits):
    """Fits without a gradient that all methods in the figure can do."""
    fits = defaultdict(dict)
    for part in parts:
        for line in open(Path(folder) / f"{part}.jsonl"):
            r = json.loads(line)
            has = bool(r.get("limits")) or part == "limits"
            if r["setting"] != "default" or r.get("mode") == "analytical" or has != limits or r["f0"] is None or not r["f0"] > r["ref"]:
                continue
            if r["problem"].startswith(LEFT_OUT) or part in ("collections", "general") and r["n"] > 24 or part == "collections" and r["kind"] != "least squares":
                continue  # the other kinds are in the part "general"
            key = part, *(str(r.get(k)) for k in ("problem", "n", "limits", "start", "i", "seed", "where"))
            fits[key][r["solver"]] = r
    shown = [s for s in SHOWN if s != "BFGS" or not limits]
    return [f for f in fits.values() if all(s in f for s in shown)], shown


def costs(fits, solvers, level):
    t = np.array([[sum(f[s]["reached"][level]) if s in f and level in f[s]["reached"] else np.inf for s in solvers] for f in fits])
    n = np.array([next(iter(f.values()))["n"] for f in fits])
    return t, n


def figure(curves, path, xlabel, ticks, title, shown):
    plt.rcParams |= {"font.family": "sans-serif", "font.size": 9, "svg.fonttype": "none", "text.color": "#191919", "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666"}
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.9), sharey=True)
    for ax, level in zip(axes, LEVELS):
        for s in shown:
            label, color, style = SHOWN[s]
            x, y = curves[level][s]
            ax.step(x, 100 * y, where="post", color=color, ls=style, lw=1.8, label=label)
        ax.set(xscale="log", xlim=(ticks[0], ticks[-1]), ylim=(0, 100), xlabel=xlabel)
        ax.set_xticks(ticks, [f"{t:g}" for t in ticks])
        ax.minorticks_off()
        ax.set_title(f"accuracy {level}", fontsize=9, color="#191919", loc="left")
        ax.grid(color="#e7e7e7", lw=0.6)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#c2c2c2")
    axes[0].set_ylabel("fits solved (%)")
    fig.suptitle(title, x=0.01, ha="left", fontsize=10.5)
    h, labels = axes[0].get_legend_handles_labels()
    fig.legend(h, labels, loc="lower center", ncols=8, frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    fig.savefig(path + ".svg")
    fig.savefig(path + ".png", dpi=130)


def profile(folder, out, name, parts, limits, what):
    fits, shown = load(folder, parts, limits)
    solvers = [*shown, *(m for m in MORE if m != "CG" or not limits)]
    names = {k: v[0] for k, v in SHOWN.items()} | MORE
    perf, data = defaultdict(dict), defaultdict(dict)
    print(f"\n## {what}\n\n{len(fits)} fits, {len({f['migrad1']['problem'] for f in fits})} problems")
    for level in LEVELS:
        t, n = costs(fits, solvers, level)
        best = np.min(t[:, : len(shown)], axis=1)  # among the methods in the figure
        r = np.where(np.isfinite(t), t / np.where(np.isfinite(best), best, 1)[:, None], np.inf)
        for i, s in enumerate(solvers):
            for values, store, top in ((r[:, i], perf, 100), (t[:, i] / (n + 1), data, 3000)):
                v = np.sort(values[np.isfinite(values)])
                x = np.concatenate(([0.1], v, [top]))
                y = np.concatenate(([0], np.arange(1, len(v) + 1), [len(v)])) / len(fits)
                store[level][s] = x, y
        at = lambda c, v: f"{100 * c[1][np.searchsorted(c[0], v, side='right') - 1]:.0f}"  # noqa: E731
        print(f"\n**Accuracy {level}**: percent of fits solved within a multiple of the calls of the best method, and within a number of calls divided by (parameters + 1)\n")
        print("| Method | " + " | ".join("best" if v == 1 else f"{v} times best" for v in RATIOS) + " | " + " | ".join(f"{v} calls" for v in BUDGETS) + " | ever |")
        print("|---|" + "---:|" * (len(RATIOS) + len(BUDGETS) + 1))
        for s in solvers:
            p, d = perf[level][s], data[level][s]
            print(f"| {names[s]} | " + " | ".join([*(at(p, v) for v in RATIOS), *(at(d, v) for v in BUDGETS), f"{100 * d[1][-1]:.0f}"]) + " |")
    figure(data, f"{out}/data-profile-{name}", "function calls / (parameters + 1)", (1, 10, 100, 1000), f"{what}: how many of {len(fits)} fits are solved with a given number of function calls?", shown)
    if name == "fits":
        figure(perf, f"{out}/performance-profile-{name}", "function calls / calls of the best method", (1, 2, 5, 10, 30, 100), f"{what}: how often is a method within a factor of the best one?", shown)


def main(folder, out):
    print("# Tables behind the profiles")
    profile(folder, out, "fits", ("corpus", "size"), False, "Our fits, no limits")
    profile(folder, out, "collections", ("collections", "general"), False, "Published problems, no limits")
    profile(folder, out, "limits", ("corpus", "limits", "collections", "general"), True, "All with limits")


if __name__ == "__main__":
    main(*sys.argv[1:])
