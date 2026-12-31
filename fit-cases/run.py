# /// script
# requires-python = ">=3.12"
# dependencies = ["iminuit==2.34.0", "numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Replay compact fits. Write one JSON record per case and policy to standard output."""

import argparse
import fnmatch
import json
import platform
import sys
import warnings
from contextlib import nullcontext
from dataclasses import dataclass
from pathlib import Path

import iminuit
import numpy as np
import scipy
from scipy.optimize import least_squares, minimize

from cases import Case, suite

POLICIES = (
    "once",
    "default",
    "tight",
    "tight-gradient",
    "simplex-only",
    "simplex",
    "repair",
    "ls-seed",
    "starts",
    "gradient",
    "least-squares",
    "lbfgsb",
)


class BudgetExhausted(Exception):
    pass


@dataclass
class Counter:
    budget: int
    nfcn: int = 0
    ngrad: int = 0
    nresidual: int = 0
    nonfinite: int = 0
    outside: int = 0

    def snapshot(self):
        # A residual-vector call is one full objective evaluation in nfcn.
        return {
            "nfcn": self.nfcn,
            "ngrad": self.ngrad,
            "nresidual": self.nresidual,
            "nonfinite": self.nonfinite,
            "outside": self.outside,
        }

    def wrap(self, case, fun, kind):
        def measured(x):
            if self.nfcn + self.ngrad >= self.budget:
                raise BudgetExhausted
            if kind == "grad":
                self.ngrad += 1
            else:
                self.nfcn += 1
                self.nresidual += kind == "residual"
            if not case.inside(x):
                self.outside += 1
            y = fun(x)
            self.nonfinite += int(not np.all(np.isfinite(y)))
            return y

        return measured


def finite(x):
    return float(x) if np.isfinite(x) else None


def starts(case, seed, restarts):
    """The first start is always the supplied one. Stratify the rest, preserving the domain."""
    yield case.start
    rng = np.random.default_rng(seed)
    x = np.tile(np.array(case.start, dtype=float), (restarts, 1))
    for j, (v, step) in enumerate(zip(case.start, case.step, strict=True)):
        if j in case.fixed:
            continue
        lo, hi = case.bounds[j] if case.bounds else (None, None)
        span = max(abs(v), 10 * step)
        lo = v - span if lo is None else lo
        hi = v + span if hi is None else hi
        x[:, j] = (
            lo
            + (hi - lo) * (rng.permutation(restarts) + rng.random(restarts)) / restarts
        )
    yield from x.tolist()


def minuit_fit(case, policy, start, count):
    grad = (
        count.wrap(case, case.grad, "grad")
        if policy in ("gradient", "tight-gradient")
        else None
    )
    m = iminuit.Minuit(count.wrap(case, case.f, "value"), start, grad=grad)
    m.errordef = case.up
    m.errors[:] = case.step
    if case.bounds:
        m.limits[:] = case.bounds
    for index in case.fixed:
        m.fixed[index] = True
    if case.precision is not None:
        m.precision = case.precision
    if policy in ("tight", "tight-gradient"):
        m.tol = 1e-8
    # Leave the native per-attempt limits alone. The external guard is shared by every stage.
    if policy in ("simplex", "simplex-only"):
        m.simplex()
    if policy == "default":
        m.migrad()
    elif policy != "simplex-only":
        m.migrad(iterate=1, use_simplex=False)
    fm = m.fmin
    return {
        "x": [finite(v) for v in m.values],
        "fval": finite(m.fval),
        "valid": bool(m.valid),
        "accurate": bool(m.accurate),
        "at_limit": bool(fm.has_parameters_at_limit),
        "forced": bool(fm.has_made_posdef_covar),
        "edm": finite(fm.edm),
        "goal": finite(fm.edm_goal),
        "above_edm": bool(fm.is_above_max_edm),
        "call_limit": bool(fm.has_reached_call_limit),
        "native_nfcn": m.nfcn,
        "native_ngrad": m.ngrad,
    }


def scipy_fit(case, policy, start, count):
    free = np.array([i for i in range(len(start)) if i not in case.fixed])

    def expand(z):
        x = np.array(start, dtype=float)
        x[free] = z
        return x

    lo, hi = [], []
    for i in free:
        a, b = case.bounds[i] if case.bounds else (None, None)
        lo.append(-np.inf if a is None else a)
        hi.append(np.inf if b is None else b)
    x0 = np.asarray(start)[free]
    if policy == "least-squares":
        residual = count.wrap(case, case.residual, "residual")
        # No 1/2 in the score and no double-counted evaluation to recover it.
        res = least_squares(lambda z: residual(expand(z)), x0, bounds=(lo, hi))
        score = 2 * res.cost
    else:
        objective = count.wrap(case, case.f, "value")
        res = minimize(
            lambda z: objective(expand(z)),
            x0,
            bounds=list(zip(lo, hi)),
            method="L-BFGS-B",
        )
        score = res.fun
    return {
        "x": [finite(v) for v in expand(res.x)],
        "fval": finite(score),
        "valid": bool(res.success),
        "scipy_status": int(res.status),
        "native_nfcn": int(res.nfev),
        "native_njev": int(res.njev) if res.njev is not None else None,
    }


def attempt(case, policy, start, count):
    before = count.snapshot()
    try:
        method = scipy_fit if policy in ("least-squares", "lbfgsb") else minuit_fit
        result = method(case, policy, start, count)
    except BudgetExhausted:
        result = {"valid": False, "stopped": "budget"}
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as e:
        # Keep a solver refusal visible. Tests reject unknown exceptions on the frozen set.
        result = {"valid": False, "stopped": type(e).__name__, "detail": str(e)}
    result["method"] = policy
    result["start"] = list(map(float, start))
    result.update({k: v - before[k] for k, v in count.snapshot().items()})
    return result


def choose(attempts):
    # No reference values enter this decision.
    viable = [
        i
        for i, r in enumerate(attempts)
        if r.get("fval") is not None and None not in r["x"] and not r.get("seed_only")
    ]
    return min(
        viable,
        key=lambda i: (not attempts[i]["valid"], attempts[i]["fval"]),
        default=None,
    )


def run(case: Case, policy: str, budget=10000, seed=7, restarts=4):
    if policy not in POLICIES or budget < 1 or restarts < 0:
        raise ValueError("Invalid policy, budget or restart count")
    if (policy in ("gradient", "tight-gradient") and case.grad is None) or (
        policy in ("least-squares", "ls-seed") and case.residual is None
    ):
        return None
    count, history = Counter(budget), []
    with np.errstate(all="ignore"), warnings.catch_warnings(record=True) as messages:
        warnings.simplefilter("always")

        def try_fit(method, point):
            result = attempt(case, method, point, count)
            history.append(result)
            return result

        def from_residuals():
            seed_fit = try_fit("least-squares", case.start)
            seed_fit["seed_only"] = True
            if (
                seed_fit.get("x")
                and None not in seed_fit["x"]
                and case.inside(seed_fit["x"])
            ):
                try_fit("once", seed_fit["x"])

        if policy == "ls-seed":
            from_residuals()
        elif policy == "repair":
            first = try_fit("once", case.start)
            if not first["valid"] and count.nfcn + count.ngrad < budget:
                if case.residual is not None:
                    from_residuals()
                else:
                    try_fit("simplex", case.start)
        elif policy == "starts":
            for initial in starts(case, seed, restarts):
                if count.nfcn + count.ngrad >= budget:
                    break
                try_fit("once", initial)
        else:
            try_fit(policy, case.start)
    return score_history(case, policy, count, history, messages, seed, restarts)


def score_history(case, policy, count, history, messages, seed=None, restarts=0):
    """Select by fit status and cost before consulting any independent target."""
    budget = count.budget
    best = choose(history)
    result = {} if best is None else history[best]
    # Score the *returned* point using an independent check outside the optimizer budget.
    # This catches a stale fval or an out-of-domain result. The score is never fed back.
    x = np.asarray(result.get("x", []))
    score = None
    checked = best is not None and bool(case.inside(x))
    if checked:
        with np.errstate(all="ignore"):
            score = finite(case.f(x))
    reached = score is not None and bool(case.reached(x, score))
    valid = result.get("valid", False)
    return dict(
        case=case.name,
        npar=len(case.start),
        nfree=len(case.start) - len(case.fixed),
        policy=policy,
        budget=budget,
        seed=seed,
        restarts=restarts if policy == "starts" else 0,
        attempts=history,
        selected=best,
        valid=valid,
        reached=reached,
        success=valid and reached,
        identifiable=case.identifiable,
        score=score,
        validation_calls=int(checked),
        target=float(case.target),
        atol=float(case.atol),
        exhausted=history[-1].get("stopped") == "budget",
        warnings=sorted({str(m.message) for m in messages}),
        **count.snapshot(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cases", nargs="+", default=["*"], help="case names or shell patterns"
    )
    parser.add_argument("--policies", nargs="+", choices=POLICIES, default=POLICIES)
    parser.add_argument(
        "--seeds",
        type=int,
        nargs="+",
        default=[42],
        help="problem seeds, only for generated families",
    )
    parser.add_argument("--seed", type=int, default=7, help="restart seed")
    parser.add_argument("--restarts", type=int, default=4)
    parser.add_argument(
        "--budget",
        type=int,
        default=10000,
        help="total objective and gradient calls per problem and policy",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write JSON Lines here, separate from native diagnostics",
    )
    args = parser.parse_args()
    if args.restarts < 0 or args.budget < 1:
        parser.error("Use non-negative restarts and a positive budget")
    if min([args.seed, *args.seeds]) < 0:
        parser.error("Use non-negative random seeds")
    print(
        "Python",
        platform.python_version(),
        "iminuit",
        iminuit.__version__,
        "NumPy",
        np.__version__,
        "SciPy",
        scipy.__version__,
        platform.system(),
        platform.machine(),
        file=sys.stderr,
    )
    with (
        args.output.open("w", encoding="utf-8")
        if args.output
        else nullcontext(sys.stdout) as stream
    ):
        if not emit(args, stream):
            parser.error("No applicable cases")


def emit(args, stream):
    n = 0
    for case in suite(tuple(dict.fromkeys(args.seeds))):
        if not any(fnmatch.fnmatchcase(case.name, p) for p in args.cases):
            continue
        for policy in dict.fromkeys(args.policies):
            row = run(case, policy, args.budget, args.seed, args.restarts)
            if row:
                n += 1
                print(
                    json.dumps(row, allow_nan=False, separators=(",", ":")),
                    file=stream,
                    flush=True,
                )
    return n


if __name__ == "__main__":
    main()
