"""Compare direct MIGRAD with exact elimination of linear least-squares parameters."""

import argparse
import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import numpy as np
from iminuit import Minuit

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import nist

NAMES = ("Misra1a", "Gauss1", "Gauss3", "MGH17", "Lanczos3", "ENSO")
METHODS = ("direct", "conditioned", "projected")
BUDGETS = (300, 1500, 10000)


def columns(name, x, z):
    if name == "Misra1a":
        return -np.expm1(-z[0] * x)[:, None]
    if name.startswith("Gauss"):
        rate, center1, width1, center2, width2 = z
        return np.column_stack(
            (
                np.exp(-rate * x),
                np.exp(-(((x - center1) / width1) ** 2)),
                np.exp(-(((x - center2) / width2) ** 2)),
            )
        )
    if name == "MGH17":
        return np.column_stack((np.ones_like(x), np.exp(-x[:, None] * z)))
    if name == "Lanczos3":
        return np.exp(-x[:, None] * z)
    if name == "ENSO":
        angle = 2 * np.pi * x[:, None] / np.r_[12, z]
        wave = np.stack((np.cos(angle), np.sin(angle)), axis=-1)
        return np.column_stack((np.ones_like(x), wave.reshape(len(x), -1)))
    raise KeyError(name)


@dataclass(frozen=True)
class Problem:
    name: str
    design: Callable
    reference: Callable
    y: np.ndarray
    linear: tuple
    nonlinear: tuple
    starts: list
    target: float
    atol: float
    limits: tuple | None = None

    def split(self, point):
        return point[list(self.linear)], point[list(self.nonlinear)]

    def join(self, coefficients, shape):
        point = np.empty(len(self.linear) + len(self.nonlinear))
        point[list(self.linear)] = coefficients
        point[list(self.nonlinear)] = shape
        return point

    def feasible(self, point):
        return np.all(np.isfinite(point)) and (
            self.limits is None
            or all(
                lo <= p <= hi for p, (lo, hi) in zip(point, self.limits, strict=True)
            )
        )

    def conditional(self, matrix):
        if self.limits is None:
            coefficients, _, rank, _ = np.linalg.lstsq(matrix, self.y, rcond=None)
            return coefficients, int(rank)
        # A scalar box admits exact clipping. Coupled coefficients need constrained LS.
        if len(self.linear) != 1:
            raise ValueError("This example only supports a box on one linear parameter")
        column = matrix[:, 0]
        norm2 = column @ column
        lo, hi = self.limits[self.linear[0]]
        value = (column @ self.y) / norm2 if norm2 else 0.0
        return np.array([np.clip(value, lo, hi)]), int(norm2 > 0)


def problems():
    entries = json.loads(nist.FIXTURE.read_text())
    linear_indices = {
        "Misra1a": (0,),
        "Gauss1": (0, 2, 5),
        "Gauss3": (0, 2, 5),
        "MGH17": (0, 1, 2),
        "Lanczos3": (0, 2, 4),
        "ENSO": (0, 1, 2, 4, 5, 7, 8),
    }
    for name in NAMES:
        entry = entries[name]
        y, x = np.array(entry["rows"]).T
        linear = linear_indices[name]
        nonlinear = tuple(i for i in range(len(entry["solution"])) if i not in linear)
        yield Problem(
            name,
            lambda z, name=name, x=x: columns(name, x, z),
            nist.residual(name, entry),
            y,
            linear,
            nonlinear,
            entry["starts"],
            entry["rss"],
            max(1e-20, entry["rss"] * 1e-5),
        )

    sample = np.linspace(0, 1, 41)

    def design(z):
        column = np.cos(2 * np.pi * z[0] * sample)
        return (column / np.linalg.norm(column))[:, None]

    def control(name, y, target):
        return Problem(
            name,
            design,
            lambda p: p[0] * design(p[1:])[:, 0] - y,
            y,
            (0,),
            (1,),
            [(0.25, 2.4), (0.75, 4.2)],
            target,
            1e-7,
            limits=((0.0, 1.5), (0.2, 7.0)),
        )

    yield control("bounded-wave", 2 * design([2.7])[:, 0], 0.25)
    yield control("zero-wave", np.zeros_like(sample), 0.0)


def start_sets(problem, rng):
    group = "published" if problem.name in NAMES else "control"
    for index, initial in enumerate(problem.starts, 1):
        start = np.array(initial, dtype=float)
        yield group, str(index), start
        if group == "published":
            # Draw from the supplied start alone, independently in each coordinate.
            for draw in range(1, 5):
                yield (
                    "holdout",
                    f"{index}.{draw}",
                    start * np.exp(rng.uniform(-np.log(2), np.log(2), size=start.size)),
                )


class BudgetExhausted(Exception):
    pass


@dataclass
class Counts:
    budget: int
    solve_weight: int
    fcn: int = 0
    models: int = 0
    solves: int = 0
    rank_deficient: int = 0
    nonfinite: int = 0

    @property
    def work(self):
        return self.models + self.solve_weight * self.solves

    def evaluate(self, problem, shape, *, coefficients=None, fcn=False):
        project = coefficients is None
        if self.work + 1 + self.solve_weight * project > self.budget:
            raise BudgetExhausted
        self.fcn += fcn
        self.models += 1
        matrix = problem.design(shape)
        rank = None
        if np.all(np.isfinite(matrix)):
            if project:
                self.solves += 1
                coefficients, rank = problem.conditional(matrix)
                self.rank_deficient += rank < len(problem.linear)
            residual = matrix @ coefficients - problem.y
            rss = float(residual @ residual)
        else:
            rss = np.inf
        self.nonfinite += not np.isfinite(rss)
        return rss, coefficients, rank


def fit(problem, start, method, budget, *, solve_weight=1, tol=1e-8):
    count = Counts(budget, solve_weight)
    row = {
        "case": problem.name,
        "method": method,
        "budget": budget,
        "solve_weight": solve_weight,
        "tol": tol,
        "start": start.tolist(),
        "valid": False,
        "passed": False,
        "scoring_models": 0,
    }
    _, shape = problem.split(start)
    steps = np.where(start != 0, 0.01 * np.abs(start), 0.1)
    indices = list(problem.nonlinear)
    projected = method == "projected"

    def fcn(point):
        coefficients, shape = (None, point) if projected else problem.split(point)
        return count.evaluate(problem, shape, coefficients=coefficients, fcn=True)[0]

    stage = "start"
    with np.errstate(all="ignore"):
        try:
            initial = start
            if method == "conditioned":
                _, coefficients, _ = count.evaluate(problem, shape)
                if coefficients is None or not np.all(np.isfinite(coefficients)):
                    raise FloatingPointError("Nonfinite conditional start")
                initial = problem.join(coefficients, shape)
            m = Minuit(fcn, initial[indices] if projected else initial)
            m.errordef = Minuit.LEAST_SQUARES
            m.strategy = 1
            m.errors = steps[indices] if projected else steps
            if problem.limits is not None:
                m.limits = (
                    [problem.limits[i] for i in indices]
                    if projected
                    else problem.limits
                )
            m.tol = tol
            row["minuit_start"] = list(m.values)
            stage = "migrad"
            m.migrad(ncall=budget, iterate=1, use_simplex=False)
            fm = m.fmin
            row.update(
                valid=bool(m.valid),
                fval=finite(m.fval),
                nfcn_native=m.nfcn,
                ngrad=m.ngrad,
                edm=finite(fm.edm),
                edm_goal=finite(fm.edm_goal),
                native_limit=bool(fm.has_reached_call_limit),
                accurate_covar=bool(m.accurate),
                at_limit=bool(fm.has_parameters_at_limit),
                forced_posdef=bool(fm.has_made_posdef_covar),
            )
            point = np.array(m.values)
            stage = "endpoint"
            if projected:
                _, coefficients, rank = count.evaluate(problem, point)
                row["linear_rank"] = rank
                if coefficients is None:
                    raise FloatingPointError("Nonfinite endpoint design")
                point = problem.join(coefficients, point)
            row["endpoint"] = list(map(finite, point))
            if problem.feasible(point):
                residual = problem.reference(point)
                rss = finite(float(residual @ residual))
                row["scoring_models"] = 1
                row["rss"] = rss
                row["reached_target"] = (
                    rss is not None and abs(rss - problem.target) <= problem.atol
                )
                row["passed"] = row["valid"] and row["reached_target"]
        except BudgetExhausted:
            row["stopped"] = f"budget-{stage}"
        except (FloatingPointError, np.linalg.LinAlgError) as error:
            row["stopped"] = f"{stage}-{type(error).__name__}"
    row.update(
        nfcn=count.fcn,
        ngrad=row.get("ngrad", 0),
        models=count.models,
        solves=count.solves,
        rank_deficient_solves=count.rank_deficient,
        nonfinite=count.nonfinite,
        work=count.work,
        target=problem.target,
    )
    return row


def finite(value):
    return float(value) if np.isfinite(value) else None


def summarize(trials):
    print(
        "starts budget baseline baseline_passes projected_passes gains losses "
        "projected/baseline_work median(fcn/models/solves)"
    )
    for (group, budget), runs in trials.items():
        projected = [r["projected"] for r in runs]
        counts = " ".join(
            f"{method}:"
            + "/".join(
                f"{median(r[method][key] for r in runs):g}"
                for key in ("nfcn", "models", "solves")
            )
            for method in METHODS
        )
        for method in METHODS[:2]:
            control = [r[method] for r in runs]
            pairs = list(zip(control, projected, strict=True))
            gained = sum(p["passed"] and not c["passed"] for c, p in pairs)
            lost = sum(c["passed"] and not p["passed"] for c, p in pairs)
            ratios = [
                p["work"] / c["work"] for c, p in pairs if p["passed"] and c["passed"]
            ]
            ratio = f"{median(ratios):.2f}" if ratios else "-"
            print(
                f"{group} {budget} {method} {sum(c['passed'] for c in control)}/{len(runs)} "
                f"{sum(p['passed'] for p in projected)}/{len(runs)} {gained} {lost} {ratio} {counts}"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--budgets", type=int, nargs="+", default=BUDGETS)
    parser.add_argument("--seed", type=int, default=401)
    parser.add_argument("--tol", type=float, default=1e-8)
    parser.add_argument("--solve-weight", type=int, default=1)
    parser.add_argument(
        "--cases", nargs="+", choices=(*NAMES, "bounded-wave", "zero-wave")
    )
    args = parser.parse_args()
    if (
        min(args.budgets) < 1
        or args.seed < 0
        or args.solve_weight < 0
        or not 0 < args.tol < np.inf
    ):
        parser.error(
            "Use positive budgets and tolerance and a nonnegative seed and solve weight"
        )
    trials = {}
    rng = np.random.default_rng(args.seed)
    with args.output.open("w") as out:
        for problem in problems():
            for group, start_id, start in start_sets(problem, rng):
                if args.cases and problem.name not in args.cases:
                    continue
                for budget in args.budgets:
                    run = {}
                    for method in METHODS:
                        row = fit(
                            problem,
                            start,
                            method,
                            budget,
                            solve_weight=args.solve_weight,
                            tol=args.tol,
                        )
                        row.update(group=group, start_id=start_id, seed=args.seed)
                        print(json.dumps(row, allow_nan=False), file=out)
                        run[method] = row
                    trials.setdefault((group, budget), []).append(run)
    summarize(trials)


if __name__ == "__main__":
    main()
