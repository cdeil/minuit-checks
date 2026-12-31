# /// script
# requires-python = ">=3.12"
# dependencies = ["iminuit==2.34.0", "numpy==2.5.5", "scipy==1.18.1"]
# ///
"""Evaluate a trusted local recovery policy against hidden targets. See skills/evaluation/policy.md."""

import argparse
import json
import runpy
import warnings
from copy import deepcopy
from dataclasses import dataclass
from fnmatch import fnmatchcase
from numbers import Integral
from pathlib import Path

import numpy as np

from cases import suite
from run import Counter, attempt, run, score_history

METHODS = frozenset(
    (
        "once",
        "default",
        "tight",
        "gradient",
        "tight-gradient",
        "simplex",
        "least-squares",
        "lbfgsb",
    )
)
BUDGETS = (300, 1500, 10000)
SEEDS = (11, 97, 101)


@dataclass(frozen=True)
class Problem:
    start: tuple
    step: tuple
    bounds: tuple
    fixed: tuple
    gradient: bool
    residual: bool
    precision: float | None
    up: float
    fit: object
    _count: Counter

    @property
    def remaining(self):
        return self._count.budget - self._count.nfcn - self._count.ngrad


def drive(case, policy, solve, budget):
    """Replay the same callbacks as the standard policies. Load only trusted policy files."""
    history = []
    count = Counter(budget)

    def fit(method, start=None, limit=None):
        if method not in METHODS:
            raise ValueError(f"Unknown method {method}")
        if method.endswith("gradient") and case.grad is None:
            raise ValueError("No gradient")
        if method == "least-squares" and case.residual is None:
            raise ValueError("No residual")
        point = np.asarray(case.start if start is None else start, dtype=float)
        if point.shape != (len(case.start),) or not case.inside(point):
            raise ValueError("Infeasible start")
        if not history and not np.array_equal(point, case.start):
            raise ValueError("The first fit must use the supplied start")
        if p.remaining < 1:
            raise ValueError("Budget already spent")
        if limit is not None and (not isinstance(limit, Integral) or limit < 1):
            raise ValueError("Invalid attempt limit")
        local = Counter(
            min(p.remaining, int(limit)) if limit is not None else p.remaining
        )
        candidate = attempt(case, method, point, local)
        for key, value in local.snapshot().items():
            setattr(count, key, getattr(count, key) + value)
        if method in ("least-squares", "lbfgsb"):
            candidate["seed_only"] = True
        history.append(candidate)
        return deepcopy(candidate)

    p = Problem(
        tuple(case.start),
        tuple(case.step),
        tuple(map(tuple, case.bounds or [(None, None)] * len(case.start))),
        tuple(case.fixed),
        case.grad is not None,
        case.residual is not None,
        case.precision,
        case.up,
        fit,
        count,
    )
    with np.errstate(all="ignore"), warnings.catch_warnings(record=True) as messages:
        warnings.simplefilter("always")
        solve(p)
    if not history:
        raise ValueError("No attempt")
    row = score_history(case, policy, count, history, messages)
    row["exhausted"] = any(r.get("stopped") == "budget" for r in history)
    assert 0 <= p.remaining <= budget and count.nfcn + count.ngrad <= budget
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "policies", nargs="*", type=Path, help="Local *.py files defining solve(p)"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--budgets", type=int, nargs="+", default=BUDGETS)
    parser.add_argument(
        "--cases", nargs="+", default=["*"], help="Case names or shell patterns"
    )
    parser.add_argument("--seeds", type=int, nargs="+")
    parser.add_argument(
        "--suite", choices=["main", "holdout", "classic", "bounded"], default="main"
    )
    args = parser.parse_args()
    if min(args.budgets) <= 0 or len(set(args.budgets)) != len(args.budgets):
        parser.error("Provide distinct positive budgets")
    if args.seeds and (min(args.seeds) < 0 or len(set(args.seeds)) != len(args.seeds)):
        parser.error("Provide distinct nonnegative seeds")
    solvers = {path.stem: runpy.run_path(str(path))["solve"] for path in args.policies}
    if len(solvers) != len(args.policies) or "once" in solvers:
        parser.error(
            "Choose distinct policy file names and reserve 'once' for the baseline"
        )
    if args.suite != "main":
        if args.seeds is not None:
            parser.error(f"The {args.suite} suite has fixed inputs")
        if args.suite == "holdout":
            from holdout.fixtures import suite as fixed_suite
        elif args.suite == "bounded":
            from bounded.fixtures import suite as fixed_suite
        else:
            from classic.fixtures import suite as fixed_suite

        cases = fixed_suite()
    else:
        cases = suite(tuple(args.seeds or SEEDS))
    cases = [c for c in cases if any(fnmatchcase(c.name, p) for p in args.cases)]
    if not cases:
        parser.error("No matching cases")
    with args.output.open("w") as out:
        for case in cases:
            for budget in args.budgets:
                row = run(case, "once", budget)
                print(json.dumps(row, allow_nan=False), file=out)
                for name, solve in solvers.items():
                    try:
                        row = drive(case, name, solve, budget)
                    except Exception as exc:
                        raise RuntimeError(
                            f"{name} on {case.name} at budget {budget}"
                        ) from exc
                    print(json.dumps(row, allow_nan=False), file=out)


if __name__ == "__main__":
    main()
