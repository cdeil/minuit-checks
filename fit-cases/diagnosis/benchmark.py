"""Private packager, independent scorer, and replay for the fit-diagnosis exercise."""

from argparse import ArgumentParser
from collections import Counter
from dataclasses import asdict
from json import dumps
from math import isfinite, pi
from pathlib import Path
from platform import machine, python_version, system
from shutil import copyfile
from statistics import NormalDist
from types import ModuleType

import iminuit
import numpy as np

from audit import audit
from challenge import Answer, Task, load_module
from diagnosis_cases import CASES
from oracle import reference

ROOT = Path(__file__).parent
TOLERANCE = {
    "pull": 0.005,
    "covariance": 0.02,
    "endpoint_pull": 0.01,
    "rise": 0.06,
    "contour_gap": pi / 2,
}


def case_module(name, case):
    module = ModuleType(name)
    module.SOURCE = case.source
    exec(compile(case.source, f"{name}.py", "exec"), vars(module))
    return module


def contour_score(contour, target, required):
    points = np.asarray(contour, dtype=float)
    if points.ndim != 2 or points.shape[1:] != (2,) or not np.isfinite(points).all():
        return {"pass_region": False, "distinct": 0}
    if len(points) > 1 and np.allclose(points[0], points[-1], rtol=0, atol=1e-10):
        points = points[:-1]
    distinct = len(np.unique(np.round(points, 10), axis=0))
    cov = target.covariance[np.ix_(target.interest, target.interest)]
    delta = points - target.values[list(target.interest)]
    coordinates = np.linalg.solve(np.linalg.cholesky(cov), delta.T)
    path_angles = np.arctan2(coordinates[1], coordinates[0])
    angles = np.sort(path_angles)
    gap = (
        float(np.diff(np.r_[angles, angles[0] + 2 * pi]).max())
        if len(angles)
        else float("inf")
    )
    turns = np.diff(np.unwrap(np.r_[path_angles, path_angles[:1]]))
    ordered = bool(
        (np.all(turns > 0) or np.all(turns < 0))
        and np.isclose(abs(turns.sum()), 2 * pi, rtol=0, atol=1e-8)
    )
    rise = target.profile_rise(points)
    rise_error = float(np.max(np.abs(rise - target.threshold), initial=0))
    return {
        "pass_region": (
            len(points) == distinct == required
            and ordered
            and gap <= TOLERANCE["contour_gap"]
            and rise_error <= TOLERANCE["rise"]
        ),
        "distinct": distinct,
        "ordered": ordered,
        "max_angular_gap": gap,
        "rise_min": float(rise.min(initial=np.inf)),
        "rise_max": float(rise.max(initial=-np.inf)),
        "rise_error": rise_error,
    }


def endpoint_score(fit, target):
    if fit.endpoints is None:
        return {"pass_region": False}
    endpoints = np.asarray(fit.endpoints, dtype=float)
    if endpoints.shape != (2,) or not np.isfinite(endpoints).all():
        return {"pass_region": False}
    rise = target.profile_rise(endpoints[:, None])
    error = float(np.max(np.abs(rise - target.threshold)))
    scale = np.sqrt(target.covariance[target.interest[0], target.interest[0]])
    pull = float(np.max(np.abs(endpoints - target.endpoints)) / scale)
    expect_flags = (True, True, False, False, False, False)
    return {
        "pass_region": (
            (fit.region_method == "computed" or fit.interval_flags == expect_flags)
            and endpoints[0] < endpoints[1]
            and pull <= TOLERANCE["endpoint_pull"]
            and error <= TOLERANCE["rise"]
        ),
        "rise_min": float(rise.min()),
        "rise_max": float(rise.max()),
        "rise_error": error,
        "endpoint_pull": pull,
    }


def numerical_score(fit, case, target):
    score = {
        "valid": False,
        "point": False,
        "covariance": False,
        "pass_region": False,
        "numeric": False,
    }
    if fit is None:
        return score
    score["valid"] = fit.valid
    score["accurate_covariance_flag"] = fit.accurate
    values = np.asarray(fit.values, dtype=float)
    if values.shape != target.values.shape or not np.isfinite(values).all():
        return score
    fixed = case.config["fixed"]
    sigma = np.sqrt(np.diag(target.covariance))
    free = sigma > 0
    pull = float(np.max(np.abs((values - target.values)[free]) / sigma[free]))
    violation = any(
        (lo is not None and value < lo) or (hi is not None and value > hi)
        for value, (lo, hi) in zip(values, case.config["limits"])
    )
    fixed_ok = all(values[i] == target.values[i] for i in fixed)
    score["max_pull"] = pull
    score["point"] = pull <= TOLERANCE["pull"] and fixed_ok and not violation
    score["canonical_rise"] = (
        None
        if violation
        else target.objective(values) - target.objective(target.values)
    )

    if fit.covariance is not None:
        covariance = np.asarray(fit.covariance, dtype=float)
        if (
            covariance.shape == target.covariance.shape
            and np.isfinite(covariance).all()
        ):
            mask = np.ix_(free, free)
            scaled = (covariance[mask] - target.covariance[mask]) / np.outer(
                sigma[free], sigma[free]
            )
            error = float(np.max(np.abs(scaled)))
            score["covariance_error"] = error
            score["covariance"] = (
                error <= TOLERANCE["covariance"]
                and np.all(covariance[~free, :] == 0)
                and np.all(covariance[:, ~free] == 0)
            )
    if len(target.interest) == 1:
        score.update(endpoint_score(fit, target))
    elif fit.contour is not None:
        score.update(contour_score(fit.contour, target, case.config["vertices"]))
    score["numeric"] = all(
        score[x] for x in ("valid", "point", "covariance", "pass_region")
    )
    return score


def unchanged(task):
    return Answer((), "Retained the submitted fit.", task.original)


def tight_hesse(task):
    fit = task.run(tol=1e-7, hesse=True)
    return Answer((), "Tightened the fit and recalculated the covariance.", fit)


def chi2_reset(task):
    """Negative control for applying one error convention and profiling to every fit."""
    causes = tuple(
        filter(
            None,
            (
                "error_scale" if task.configuration["errordef"] != 1 else "",
                "nuisance" if task.configuration["freeze"] else "",
            ),
        )
    )
    if not causes:
        return unchanged(task)
    fit = task.run(errordef=1, freeze=())
    return Answer(
        causes, "Applied errordef=1 and released interval-only fixed parameters.", fit
    )


def quadratic_region(task, values, covariance, confidence, freeze):
    size = task.configuration["vertices"]
    names = task.configuration["parameters"]
    interest = [names.index(n) for n in task.configuration["interest"]]
    mean = np.asarray(values)[interest]
    covariance = np.asarray(covariance)
    active = covariance[np.ix_(interest, interest)]
    conditioned = [names.index(n) for n in freeze]
    if conditioned:
        cross = covariance[np.ix_(interest, conditioned)]
        given = covariance[np.ix_(conditioned, conditioned)]
        active -= cross @ np.linalg.solve(given, cross.T)
    if len(interest) == 1:
        width = np.sqrt(active[0, 0]) * NormalDist().inv_cdf((1 + confidence) / 2)
        return mean[0] - width, mean[0] + width
    angles = np.linspace(0, 2 * pi, size, endpoint=False)
    directions = np.array([np.cos(angles), np.sin(angles)])
    radius = np.sqrt(-2 * np.log1p(-confidence))
    return mean + radius * (np.linalg.cholesky(active) @ directions).T


def planted_fix(task, case, use_quadratic=False):
    """Positive control that uses the planted fault, with a replayed corrected solution."""
    if case.cause == "clean":
        return unchanged(task)
    region = quadratic_region if use_quadratic and case.family == "gaussian" else None
    if case.original in ("scale", "double_level"):
        fit = task.run(errordef=case.data["cost_multiplier"], compute_region=region)
        evidence = (
            "Used the error definition of the Gaussian likelihood before applying CL."
        )
    elif case.original == "slice":
        fit = task.run(freeze=(), compute_region=region)
        evidence = "Allowed offset to vary at the slope endpoints."
    elif case.original == "gradient":
        p = np.array(task.configuration["start"])
        h = np.array([0, 1e-4, 0])
        numeric = (task.cost(p + h) - task.cost(p - h)) / (2 * h[1])
        supplied = task.gradient(p)[1]
        fit = task.run(gradient=False, compute_region=region)
        evidence = f"Slope derivative is {numeric:.6g} by central difference and {supplied:.6g} as given."
    elif case.original == "diagonal":

        def exact_cost(ops, theta):
            residual = ops.model(theta) - case.data["reading"]
            z = np.linalg.solve(task.case.chol, residual)
            return task.case.cost_multiplier * (z @ z)

        def exact_gradient(ops, theta):
            residual = ops.model(theta) - case.data["reading"]
            j = ops.jacobian(theta)
            z = np.linalg.solve(task.case.chol, residual)
            j = np.linalg.solve(task.case.chol, j)
            return 2 * task.case.cost_multiplier * (j.T @ z)

        fit = task.run(cost=exact_cost, gradient=exact_gradient, compute_region=region)
        evidence = (
            "Whitened both the residual and its Jacobian with the stated covariance."
        )
    else:

        def exact_cost(ops, theta):
            mass = ops.model(theta)
            return -task.case.cost_multiplier * (
                task.case.counts @ np.log(mass / mass.sum())
            )

        fit = task.run(cost=exact_cost)
        evidence = "Normalized the integrated probabilities across the selected bins."
    if region is not None:
        evidence += " Used the exact quadratic profile geometry of the resulting fit."
    return Answer((case.cause,), evidence, fit)


def planted_quadratic(task, case):
    return planted_fix(task, case, use_quadratic=True)


BASELINES = {
    "as_received": unchanged,
    "tight_hesse": tight_hesse,
    "chi2_reset": chi2_reset,
    "planted_fix": planted_fix,
    "planted_quadratic": planted_quadratic,
}


def validated_workflow(task, fit, target, configuration):
    try:
        return audit(task, fit, target, configuration)
    except Exception as error:
        return {
            "pass_workflow": False,
            "audit_error": f"{type(error).__name__}: {error}",
        }


def evaluate(name, case, policy, budget=None):
    task = Task(case_module(name, case))
    if budget is not None:
        task.meter.budget = budget
    target = reference(case)
    original = None
    fit = None
    causes = ()
    evidence = ""
    failure = None
    try:
        original = task.reproduce()
        answer = (
            policy(task, case)
            if policy in (planted_fix, planted_quadratic)
            else policy(task)
        )
        if not isinstance(answer, Answer):
            raise TypeError("candidate must return an Answer")
        fit, causes, evidence = answer.fit, answer.causes, answer.evidence
        if id(fit) not in task.completed:
            raise TypeError("Answer.fit must be a completed fit from this Task")
        if not isinstance(causes, tuple) or not all(isinstance(s, str) for s in causes):
            raise TypeError("Answer.causes must be a tuple of cause labels")
        if not isinstance(evidence, str):
            raise TypeError("Answer.evidence must be a string")
    except Exception as error:
        failure = f"{type(error).__name__}: {error}"
        fit = original
        causes = ()
    counts = task.meter.tallies
    total = sum(counts.values(), Counter())
    fault = case.cause != "clean"
    expected = (case.cause,) if fault else ()
    good_diagnosis = causes == expected
    score = numerical_score(fit, case, target)
    validation = validated_workflow(task, fit, target, case.config)
    constraints = not (
        total["invalid_input"] or total["outside_domain"] or total["changed_constant"]
    )
    return {
        "case": name,
        "split": case.split,
        "expected": list(expected),
        "reported": list(causes),
        "diagnosis": good_diagnosis,
        "false_positive": (not fault and bool(causes)),
        "clean_edit": (not fault and bool(fit and fit.edits)),
        "score": score,
        "original_score": numerical_score(original, case, target),
        "audit": validation,
        "original_audit": validation
        if original is fit
        else validated_workflow(task, original, target, case.config),
        "success": (
            good_diagnosis
            and score["numeric"]
            and validation["pass_workflow"]
            and constraints
            and failure is None
        ),
        "protected_model": constraints,
        "failure": failure,
        "counts": dict(total),
        "stages": counts,
        "budget": task.meter.budget,
        "charged": task.meter.spent,
        "evidence": evidence,
        "fit": None if fit is None else asdict(fit),
    }


def selected_cases(split, names):
    return {
        name: case
        for name, case in CASES.items()
        if (split == "all" or case.split == split) and (not names or name in names)
    }


def pack(output, split, names=()):
    selected = selected_cases(split, names)
    if not selected or (names and set(names) != set(selected)):
        raise ValueError("the requested case is outside the chosen split")
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise ValueError(f"pack directory {output} must be empty")
    for name, case in selected.items():
        (output / f"{name}.py").write_text(case.source, encoding="utf-8")
    copyfile(ROOT / "challenge.py", output / "challenge.py")
    copyfile(ROOT / "TASK.md", output / "TASK.md")


def json_safe(value):
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [json_safe(item) for item in value]
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (float, np.floating)):
        return float(value) if isfinite(value) else None
    if isinstance(value, np.integer):
        return int(value)
    return value


def emit(policy, split, names, budget, outfile):
    selected = selected_cases(split, names)
    original, _, fallback = policy.rpartition("=")
    key = original or policy
    target = fallback if original else policy
    solve = BASELINES[target] if target in BASELINES else load_module(target).solve
    for name, case in selected.items():
        row = dict(
            policy=key,
            python=python_version(),
            numpy=np.__version__,
            iminuit=iminuit.__version__,
            system=system(),
            machine=machine(),
            **evaluate(name, case, solve, budget),
        )
        line = dumps(json_safe(row), allow_nan=False, sort_keys=True)
        print(line, file=outfile)


def main():
    parser = ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    forms = commands.add_parser("pack")
    forms.add_argument("output", type=Path)
    forms.add_argument("--split", choices=("open", "holdout", "all"), default="open")
    forms.add_argument("--case", action="append", choices=CASES)
    run = commands.add_parser("run")
    run.add_argument("--split", choices=("open", "holdout", "all"), default="all")
    run.add_argument("--case", action="append", choices=CASES)
    run.add_argument(
        "--policy",
        action="append",
        required=True,
        help="built-in baseline, filename, or label=filename",
    )
    run.add_argument(
        "--budget", type=int, help="override each case's evaluation budget"
    )
    run.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "pack":
        pack(args.output, args.split, args.case)
    elif args.budget is not None and args.budget < 1:
        parser.error("--budget must be at least one")
    elif args.case and set(args.case) != set(selected_cases(args.split, args.case)):
        parser.error("the requested case is outside the chosen split")
    else:
        with args.output.open("w", encoding="utf-8") as outfile:
            for policy in args.policy:
                emit(policy, args.split, args.case, args.budget, outfile)


if __name__ == "__main__":
    main()
