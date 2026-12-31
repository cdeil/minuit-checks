"""Pack, assign, screen and score the trial. See TRIAL.md for the fixed rules."""

import argparse
import json
import zlib
from math import comb
from pathlib import Path

import numpy as np
from iminuit import Minuit

from fitting import Answer, Exhausted, Problem, load
from problems import build
from reference import Profile, bounds, reference

ARMS = ("plain", "guided")
REPEATS = 3
CONTROLS = ("plain", "on-off", "outliers", "nanometres", "constant")


def order(seed):
    """Neutral labels in shuffled order."""
    names = list(build(seed))
    r = np.random.default_rng([seed, 1])
    labels = r.permutation(np.arange(10, 10 + 5 * len(names), 5)) + r.integers(5)
    return {f"fit_{a:03d}": n for a, n in sorted(zip(map(int, labels), names))}


def references(seed):
    out = {}
    for name, p in build(seed).items():
        if p.case.kind == "none":
            out[name] = None
            continue
        ref = reference(p.case)
        prof = Profile(p.case, ref)
        i = p.interest
        out[name] = ref | {"interval": [prof.endpoint(i, s)[0] for s in (-1, 1)]}
    return out


def score(problem, ref, answer):
    """The complete-pass rule and its parts."""
    if ref is None:
        ok = answer.conclusion == "no_minimum"
        return {"conclusion": ok, "passed": ok}
    out = dict.fromkeys(("conclusion", "values", "errors", "interval"), False)
    out["conclusion"] = answer.conclusion == "minimum"
    try:
        x = np.array(answer.values, float)
        rise = (problem.case.exact(x) - ref["fval"]) / problem.up
        out["values"] = x.shape == (problem.case.n,) and bool(rise <= 0.01)
        # Near a limit the symmetric error depends on the convention. Skip those.
        sigma, best = np.array(ref["sigma"]), np.array(ref["x"])[ref["free"]]
        lo, hi = (b[ref["free"]] for b in bounds(problem.case))
        far = (best - lo > 5 * sigma) & (hi - best > 5 * sigma)
        e = (np.array(answer.errors, float)[ref["free"]] / sigma)[far]
        out["errors"] = bool(np.all((e >= 0.9) & (e <= 1.1)))
        lo, hi = ref["interval"]
        miss = np.abs(np.array(answer.interval, float) - [lo, hi]) / ((hi - lo) / 2)
        out["interval"] = bool(np.all(miss <= 0.05))
    except (TypeError, ValueError, IndexError):
        pass
    return out | {"passed": all(out.values())}


# Mechanical answers


def fit(problem, start=None, limits=None, grad=False, f=None):
    m = Minuit(
        f or problem.cost,
        np.array(problem.start if start is None else start, float),
        grad=problem.gradient if grad else None,
    )
    m.errordef = problem.errordef
    m.limits = limits or problem.limits
    m.migrad()
    return m


def report(problem, m, interval=None, careful=True):
    i = problem.interest
    if interval is None:
        m.minos(i)
        e = m.merrors[m.parameters[i]]
        interval = m.values[i] + e.lower, m.values[i] + e.upper
        if careful and not (e.lower_valid and e.upper_valid):
            interval = refits(problem, m, [np.array(m.values)])
    kind = "minimum" if m.valid else "unresolved"
    return Answer(kind, list(m.values), list(m.errors), interval)


def refits(problem, m, starts):
    """Endpoints from fits with the parameter of interest held fixed."""
    i = problem.interest

    def rise(v):
        best = np.inf
        for x in starts:
            x = x.copy()
            x[i] = v
            grad = problem.gradient if problem.has_gradient else None
            t = Minuit(problem.cost, x, grad=grad)
            t.errordef, t.limits, t.errors = problem.errordef, problem.limits, m.errors
            t.fixed[i] = True
            t.precision = m.precision
            t.migrad()
            best = min(best, t.fval)
        return best - m.fval - problem.errordef

    ends = []
    for sign in (-1, 1):
        near, far = 0.0, m.errors[i]
        while rise(m.values[i] + sign * far) < 0:
            near, far = far, 2 * far
        for _ in range(12):
            middle = (near + far) / 2
            if rise(m.values[i] + sign * middle) < 0:
                near = middle
            else:
                far = middle
            if far - near < 0.02 * far:
                break
        ends.append(m.values[i] + sign * (near + far) / 2)
    return tuple(ends)


def default(problem):
    """The ordinary Python calls, accepted if the fit is valid."""
    m = fit(problem)
    if not m.valid:
        return Answer("unresolved", list(m.values), list(m.errors))
    return report(problem, m, careful=False)


def whitened(problem):
    m = fit(problem)
    for _ in range(3):
        w, v = np.linalg.eigh(np.asarray(m.covariance))
        x0, a = np.array(m.values), v * np.sqrt(np.maximum(w, 1e-12 * w.max()))
        z = Minuit(lambda z: problem.cost(x0 + a @ z), np.zeros(len(x0)))
        z.errordef = problem.errordef
        z.migrad()
        z.hesse()
        x, c = x0 + a @ np.array(z.values), a @ np.asarray(z.covariance) @ a.T
        m.values, m.errors = x, np.sqrt(np.diag(c))
        m.hesse() if z.covariance is None else None
        m = Whitened(x, c, z)
    i, e = problem.interest, np.sqrt(np.diag(m.covariance))
    return Answer(
        "minimum", list(m.values), list(e), (m.values[i] - e[i], m.values[i] + e[i])
    )


class Whitened:
    def __init__(self, x, c, z):
        self.values, self.covariance, self.fit = x, c, z


def again(problem):
    """Resume a stopped fit, compute the covariance and check the interval status."""
    m = fit(problem, grad=problem.has_gradient)
    if not m.valid:
        m.migrad()
    m.tol = 1e-3
    m.migrad()
    m.hesse()
    return report(problem, m)


def noisy(problem):
    from workflow import relative_noise

    m = fit(problem)
    x = np.array(m.values)
    eps = relative_noise(problem.cost, x, 0, 1.0, problem.errordef)
    for _ in range(2):
        m = Minuit(problem.cost, x)
        m.precision = max(eps, 1e-15)
        m.migrad()
        m.hesse()
        x = np.array(m.values)
    return report(problem, m)


def finite(problem):
    m = fit(problem, limits=[(0, None)] * len(problem.start))
    m.hesse()
    return report(problem, m)


def scan(problem):
    """Evaluate a grid in the coordinate with several basins, then fit once."""
    i = [lo is not None and hi is not None for lo, hi in problem.limits].index(True)
    lo, hi = problem.limits[i]
    best = None
    for v in np.linspace(lo, hi, 102)[1:-1]:
        x = np.array(problem.start)
        x[i] = v
        f = problem.cost(x)
        if best is None or f < best[0]:
            best = f, x
    m = fit(problem, best[1])
    m.hesse()
    return report(problem, m)


def valley(problem):
    """Start the refits on both sides of the parabola."""
    m = fit(problem, grad=True)
    m.tol = 1e-5
    m.migrad()
    m.hesse()
    i = problem.interest
    starts = [np.array(m.values) for _ in range(2)]
    starts[1][i - 1] = 1
    return report(problem, m, refits(problem, m, starts))


KNOWN = {
    "errors": again,
    "minimum": whitened,
    "noise": noisy,
    "not a number": finite,
    "basin": scan,
    "valley": valley,
    "control": again,
    "no minimum": lambda problem: Answer("no_minimum"),
}


def planted(role, name):
    return whitened if name == "sums" else KNOWN[role]


def evaluate(path, solve, problem, ref):
    public = Problem(path)
    try:
        answer = solve(public)
    except (Exhausted, RuntimeError, ValueError, np.linalg.LinAlgError) as e:
        answer = Answer("unresolved", evidence=f"{type(e).__name__}: {e}")
    return score(problem, ref, answer) | {
        "calls": public.calls,
        "said": answer.conclusion,
    }


def pack(seed, out):
    out.mkdir(parents=True, exist_ok=True)
    built = build(seed)
    for label, name in order(seed).items():
        folder = out / label
        folder.mkdir(exist_ok=True)
        text = json.dumps(built[name].public, indent=1)
        (folder / "problem.json").write_text(text + "\n")
        (folder / "cost.bin").write_bytes(zlib.compress(built[name].box.encode(), 9))
        for shared in ("fitting.py", "TASK.md"):
            (folder / shared).write_text((Path(__file__).with_name(shared)).read_text())


def plan(seed):
    """Every problem once per arm in each repeat, in a random session order."""
    r = np.random.default_rng([seed, 2])
    for repeat in range(REPEATS):
        jobs = [(label, arm) for label in order(seed) for arm in ARMS]
        for k in r.permutation(len(jobs)):
            yield repeat, *jobs[k]


def sign_test(wins, losses):
    n = wins + losses
    tail = sum(comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n if n else 1
    return min(1.0, 2 * tail)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("pack", "plan", "screen", "score"))
    p.add_argument(
        "folder", type=Path, help="scratch folder with the packs and answers"
    )
    p.add_argument("--seed", type=int, required=True)
    a = p.parse_args()
    np.seterr(all="ignore")
    if a.action == "plan":
        for row in plan(a.seed):
            print(*row, sep="\t")
        return
    pack(a.seed, a.folder)
    if a.action == "pack":
        return
    built, refs, labels = build(a.seed), references(a.seed), order(a.seed)
    if a.action == "screen":
        print(
            "problem\trole\tdefault\tsaid\tcalls\tplanted\tcalls\tbudget\tmissed by default"
        )
        tally = []
        for label, name in labels.items():
            path = a.folder / label
            q = built[name]
            d = evaluate(path, default, q, refs[name])
            k = evaluate(path, planted(q.role, name), q, refs[name])
            missed = ",".join(m for m, v in d.items() if v is False and m != "passed")
            print(
                name,
                q.role,
                d["passed"],
                d["said"],
                d["calls"],
                k["passed"],
                k["calls"],
                q.budget,
                missed,
                sep="\t",
            )
            tally.append((name in CONTROLS, d["passed"], k["passed"]))
        ok = all(k for *_, k in tally) and all(d for c, d, _ in tally if c)
        hard = sum(not d for c, d, _ in tally if not c)
        print(
            "usable" if ok and hard >= 8 else "rejected",
            f"{hard} of 10 missed by default",
        )
        return
    # Answers are stored as <folder>/<label>/<arm>-<repeat>.py
    wins = losses = 0
    totals = {arm: [0, 0, 0] for arm in ARMS}
    for label, name in labels.items():
        rows = {}
        for repeat in range(REPEATS):
            for arm in ARMS:
                path = a.folder / label / f"{arm}-{repeat}.py"
                if path.exists():
                    solve = load(path).solve
                else:
                    solve = lambda problem: Answer("unresolved", evidence="no answer")
                s = evaluate(a.folder / label, solve, built[name], refs[name])
                rows.setdefault(arm, []).append(s["passed"])
                totals[arm][0] += s["passed"]
                totals[arm][1] += s["calls"]
                totals[arm][2] += name in CONTROLS and not s["passed"]
                print(json.dumps({"problem": name, "arm": arm, "repeat": repeat} | s))
        plain, guided = (sum(rows[arm]) for arm in ARMS)
        wins += guided > plain
        losses += plain > guided
    for arm, (passed, calls, lost) in totals.items():
        print(f"{arm}: {passed} passes, {calls} calls, {lost} controls failed")
    print(
        f"guided better on {wins} problems, worse on {losses}, p = {sign_test(wins, losses):.3f}"
    )


if __name__ == "__main__":
    main()
