# /// script
# requires-python = ">=3.12"
# dependencies = ["iminuit==2.34.0", "numpy==2.5.5"]
# ///
"""Compare SIMPLEX decisions on exact unconstrained quadratics."""

import argparse
import json
import math
import platform
from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise
from pathlib import Path
from statistics import median

import iminuit
import numpy as np

DIMENSIONS = (1, 2, 3, 10, 20, 100)
TARGET = 0.01
# Each tuple gives the initial step, tolerance, gradient supply, and solver calls.
METHODS = {
    "simplex": (1e-4, 0.1, False, ("simplex",)),
    "tight": (1e-4, 0.001, False, ("simplex",)),
    "step": (0.5, 0.1, False, ("simplex",)),
    "step-tight": (0.5, 0.001, False, ("simplex",)),
    "units-tight": ("width", 0.001, False, ("simplex",)),
    "probe-tight": ("probe", 0.001, False, ("simplex",)),
    "retry": (1e-4, 0.1, False, ("simplex", "simplex")),
    "retry-step": (1e-4, 0.1, False, ("simplex", "reset-step")),
    "polish": (1e-4, 0.1, False, ("simplex", "migrad")),
    "polish-grad": (1e-4, 0.1, True, ("simplex", "migrad")),
    "migrad": (1e-4, 0.1, False, ("migrad",)),
    "migrad-grad": (1e-4, 0.1, True, ("migrad",)),
    "migrad-grad-s0": (1e-4, 0.1, True, ("migrad-s0",)),
    "migrad-default": (1e-4, 0.1, False, ("default",)),
}


@dataclass(frozen=True)
class Quadratic:
    center: np.ndarray
    width: np.ndarray
    start: np.ndarray
    rho: float = 0.0
    up: float = 1.0

    def objective(self, x):
        r = (x - self.center) / self.width
        return float(self.up * (r @ r + 2 * self.rho * (r[:-1] @ r[1:])))

    def gradient(self, x):
        r = (x - self.center) / self.width
        g = r.copy()
        g[:-1] += self.rho * r[1:]
        g[1:] += self.rho * r[:-1]
        return 2 * self.up * g / self.width

    def gap(self, x):
        """Independent sum-of-squares score in units of errordef."""
        r = [
            float((v - c) / w)
            for v, c, w in zip(x, self.center, self.width, strict=True)
        ]
        squares = math.fsum(v**2 for v in r)
        adjacent = math.fsum((a + b) ** 2 for a, b in pairwise(r))
        return (1 - 2 * self.rho) * squares + self.rho * (
            adjacent + r[0] ** 2 + r[-1] ** 2
        )


def draw(size, trial, decades):
    rng = np.random.default_rng(np.random.SeedSequence([2341, size, trial]))
    center = rng.uniform(-1, 1, size)
    width = 10 ** rng.uniform(-decades / 2, decades / 2, size)
    start = center + width * rng.uniform(-3, 3, size)
    return Quadratic(center, width, start, 0.45 if trial % 2 and size > 1 else 0)


class WorkLimit(Exception):
    pass


def finite(value):
    return float(value) if math.isfinite(value) else None


def axis_steps(start, up, objective):
    """Estimate half-widths by probing the supplied start in coordinate units."""
    h = 0.5
    point = start.copy()
    base = objective(point)
    steps = np.full(len(start), h)
    for i, x in enumerate(start):
        point[i] = x + h
        right = objective(point)
        point[i] = x - h
        left = objective(point)
        point[i] = x
        curvature = ((right - base) + (left - base)) / (2 * h**2 * up)
        if math.isfinite(curvature) and curvature > 0:
            steps[i] = 0.5 / math.sqrt(curvature)
    return steps


def fit(case, method, budget):
    step, tol, use_gradient, actions = METHODS[method]
    nfcn = ngrad = 0

    def check_budget():
        if nfcn + ngrad >= budget:
            raise WorkLimit

    def objective(x):
        nonlocal nfcn
        check_budget()
        nfcn += 1
        return case.objective(x)

    def gradient(x):
        nonlocal ngrad
        check_budget()
        ngrad += 1
        return case.gradient(x)

    m = iminuit.Minuit(objective, case.start, grad=gradient if use_gradient else None)
    m.errordef = case.up
    m.tol = tol
    if step == "width":
        m.errors[:] = 0.5 * case.width
    elif step == "probe":
        m.errors[:] = 0.5
        if 2 * len(case.start) + 1 < budget:
            m.errors[:] = axis_steps(case.start, case.up, objective)
    else:
        m.errors[:] = step
    setup_nfcn = nfcn
    stages = []
    for index, action in enumerate(actions):
        remaining = budget - nfcn - ngrad
        if remaining <= 0:
            break
        # Reserve half the request for a second stage; the guard owns the total.
        ncall = max(1, remaining // 2) if index + 1 < len(actions) else remaining
        stage = {"action": action, "ncall": ncall}
        stages.append(stage)
        before_fcn, before_grad = nfcn, ngrad
        before_native_fcn, before_native_grad = m.nfcn, m.ngrad
        try:
            if action == "reset-step":
                m.errors[:] = 0.5
            if action in ("simplex", "reset-step"):
                m.simplex(ncall=ncall)
            elif action == "default":
                m.migrad(ncall=ncall)
            else:
                if action == "migrad-s0":
                    m.strategy = 0
                m.migrad(ncall=ncall, iterate=1, use_simplex=False)
        except WorkLimit:
            stage["interrupted"] = True
        else:
            stage.update(
                valid=bool(m.valid),
                accurate_covariance=bool(m.accurate),
                call_limit=m.fmin.has_reached_call_limit,
                x=[finite(v) for v in m.values],
                fval=finite(m.fval),
                edm_over_up=finite(m.fmin.edm / case.up),
            )
        stage.update(
            nfcn=nfcn - before_fcn,
            ngrad=ngrad - before_grad,
            native_nfcn=m.nfcn - before_native_fcn,
            native_ngrad=m.ngrad - before_native_grad,
        )
        if stage.get("interrupted") or None in stage["x"] or stage["fval"] is None:
            break

    # Select on solver status and observed objective before looking up the exact gap.
    eligible = [
        i
        for i, stage in enumerate(stages)
        if stage.get("fval") is not None and None not in stage["x"]
    ]
    chosen = min(
        eligible,
        key=lambda i: (not stages[i]["valid"], stages[i]["fval"]),
        default=None,
    )
    best = stages[chosen] if chosen is not None else None
    gap = case.gap(best["x"]) if best else None
    valid = bool(best and best["valid"])
    if best and not math.isclose(
        best["fval"] / case.up, gap, rel_tol=1e-11, abs_tol=1e-12
    ):
        raise ValueError(
            f"Result and independent score disagree: {best['fval']}, {gap}"
        )
    return {
        "budget": budget,
        "method": method,
        "stages": stages,
        "chosen": chosen,
        "nfcn": nfcn,
        "ngrad": ngrad,
        "setup_nfcn": setup_nfcn,
        "valid": valid,
        "gap": gap,
        "high": valid and gap > 1,
        "passed": valid and gap <= TARGET,
    }


def display(results):
    groups = defaultdict(list)
    for row in results:
        groups[row["decades"], row["size"], row["method"]].append(row)
    print(
        "| Width decades | Dim. | Method | Valid | Gap > 1 among valid | Pass | "
        "Median FCN | Median grad | Native FCN overruns | Hard interruptions |"
    )
    print("|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|")
    for (decades, size, method), rows in groups.items():
        valid = sum(r["valid"] for r in rows)
        high = sum(r["high"] for r in rows)
        passed = sum(r["passed"] for r in rows)
        fcn = median(r["nfcn"] for r in rows)
        grad = median(r["ngrad"] for r in rows)
        overruns = sum(any(s["nfcn"] > s["ncall"] for s in r["stages"]) for r in rows)
        interrupted = sum(any(s.get("interrupted") for s in r["stages"]) for r in rows)
        print(
            f"| {decades} | {size} | {method} | {valid} | {high} | "
            f"{passed}/{len(rows)} | {fcn:g} | {grad:g} | {overruns} | {interrupted} |"
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dimensions", nargs="+", type=int, default=DIMENSIONS)
    parser.add_argument("--decades", nargs="+", type=int, default=(1, 6))
    parser.add_argument("--methods", nargs="+", choices=tuple(METHODS), default=METHODS)
    parser.add_argument("--trials", type=int, default=24)
    parser.add_argument("--work-per-coordinate", type=int, default=40)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if min(*args.dimensions, args.trials, args.work_per_coordinate) < 1:
        parser.error("Dimensions, trials and work per coordinate must be positive.")
    if min(args.decades) < 0:
        parser.error("Width decades cannot be negative.")

    print(
        f"Python {platform.python_version()}, NumPy {np.__version__}, "
        f"iminuit {iminuit.__version__}, {platform.system()} {platform.machine()}"
    )
    results = []
    for decades in args.decades:
        for size in args.dimensions:
            for trial in range(args.trials):
                case = draw(size, trial, decades)
                budget = 200 + args.work_per_coordinate * size
                for method in args.methods:
                    row = fit(case, method, budget)
                    row.update(size=size, decades=decades, trial=trial, rho=case.rho)
                    results.append(row)
    if args.output:
        with args.output.open("w") as out:
            for row in results:
                print(json.dumps(row, allow_nan=False), file=out)
    display(results)


if __name__ == "__main__":
    main()
