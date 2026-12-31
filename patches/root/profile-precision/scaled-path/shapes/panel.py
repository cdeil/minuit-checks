"""Run three pinned Minuit2 variants against independent profile oracles."""

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from functools import partial
from itertools import product
from pathlib import Path

for thread_variable in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "MKL_NUM_THREADS",
    "BLIS_NUM_THREADS",
):
    os.environ[thread_variable] = "1"

import numpy as np
from oracles import CONTOUR_UP, MODELS, UP, Fit, logsumexp3

STARTS = ((0.0, 0.0, 0.0), (0.50, -0.40, 0.65), (-0.70, 0.45, -0.60))
THRESHOLD = 0.03
METHODS = ("double", "float", "trial")
SEED = 56241


def count_grid():
    for n in range(2, 17):
        for k in range(1, n):
            yield Fit("binomial", (k,), (n,))
    for n in (24, 48, 96, 192, 384):
        for k in sorted({max(1, n // 10), n // 3, n // 2, n - n // 3, n - n // 10}):
            yield Fit("binomial", (k,), (n,))
    for n in range(1, 13):
        for left in range(n + 1):
            for right in range(n - left + 1):
                if abs(right - left) < n:
                    yield Fit("poisson-trend", (left, n - left - right, right))
    for n in (24, 48, 96, 192, 384):
        for left, right in (
            (n // 3, n // 3),
            (n // 10, n // 2),
            (n // 2, n // 10),
            (1, n - 2),
            (n - 2, 1),
        ):
            yield Fit("poisson-trend", (left, n - left - right, right))
    for n in range(2, 6):
        for successes in product(range(1, n), repeat=3):
            yield Fit("binomial-sinh", successes, (n, n, n))
    for n in (8, 24, 72, 128):
        low, middle, high = max(1, n // 8), n // 2, n - max(1, n // 8)
        for successes in (
            (middle, middle, middle),
            (low, high, middle),
            (high, low, middle),
            (middle, low, high),
            (low, low, high),
            (high, high, low),
        ):
            yield Fit("binomial-sinh", successes, (n, n, n))


def starting_point(model, offsets):
    start = list(offsets[: model.n])
    if model.kind == "poisson-trend":
        start[0] += math.log(model.events / 3)
    return start


def cases(split, holdout_count):
    if split == "grid":
        fits = sorted(
            set(count_grid()), key=lambda f: (f.events, MODELS.index(f.kind), f.counts)
        )
        for model in fits:
            for index, offsets in enumerate(STARTS):
                yield model, index, starting_point(model, offsets), None
        return

    for family, kind in enumerate(MODELS):
        rng = np.random.default_rng(np.random.SeedSequence([SEED, family]))
        for i in range(holdout_count):
            size = (23, 73, 239)[i % 3]
            if kind == "poisson-trend":
                slope = float(rng.uniform(-1.1, 1.1))
                intercept = math.log(size) - logsumexp3(slope)
                truth = (intercept, slope)
                means = np.exp(Fit(kind, ()).canonical(truth))
                while True:
                    counts = tuple(map(int, rng.poisson(means)))
                    if abs(counts[2] - counts[0]) < sum(counts):
                        break
                model = Fit(kind, counts)
            else:
                trials = (size,) if kind == "binomial" else (size, size + 3, size - 2)
                eta = rng.uniform(-1.4, 1.4, len(trials))
                a = float(eta[0])
                truth = (
                    (a,)
                    if kind == "binomial"
                    else (
                        a,
                        math.asinh(float(eta[1]) - a),
                        float(eta[1] + eta[2] - 2 * a),
                    )
                )
                probabilities = 1 / (1 + np.exp(-eta))
                while True:
                    counts = tuple(map(int, rng.binomial(trials, probabilities)))
                    if all(0 < k < n for k, n in zip(counts, trials, strict=True)):
                        break
                model = Fit(kind, counts, trials)
            offsets = rng.uniform(-0.85, 0.85, model.n)
            yield model, i, starting_point(model, offsets), truth


def runners(path):
    sys.path[0:0] = [str(path), str(path / "parent")]
    import _polish
    import _trial
    from model import local

    assert Path(_trial.__file__).parent == path
    assert Path(_polish.__file__).parent == path / "parent"
    return _trial.run, _polish.run, partial(local, full=True, calibrated=True)


def fit_variants(model, start, base, polish, search, retry_parent, contours, methods):
    args = (
        start,
        [0.25] * model.n,
        [(-math.inf, math.inf)] * model.n,
    )
    scans = (
        UP,
        range(model.n),
        (0, 1) if contours and model.n >= 2 else None,
        1,
        retry_parent,
        None,
        CONTOUR_UP,
    )
    with np.errstate(over="ignore", invalid="ignore"):
        for variant in methods:
            single = variant != "double"
            objective = model.fcn(np.float32 if single else np.float64)
            precision = 1e-7 if single else 0.0
            if variant in ("trial", "profile-recovery"):
                os.environ["MINUIT_CONTINUATION_MODE"] = "scaled-stop"
                os.environ["MINUIT_CONTOUR_MODE"] = "checked"
                if variant == "trial":
                    row = polish(
                        objective,
                        None,
                        *args,
                        precision,
                        *scans,
                        "model-calibrated",
                        240,
                        search,
                    )
                else:
                    row = polish(
                        objective, None, *args, precision, *scans, "none", 0, None
                    )
            else:
                os.environ["MINUIT_CONTINUATION_MODE"] = "base"
                os.environ.pop("MINUIT_CONTOUR_MODE", None)
                row = base(objective, None, *args, precision, *scans)
            yield variant, row


def add_counts(stats, label, calls):
    actual, _grad, nonfinite, _nonfinite_grad, reported = calls
    stats[label + " calls"] += actual
    stats[label + " count deltas"] += actual != reported
    stats[label + " nonfinite inputs"] += nonfinite


def contour_winds_once(model, center, refs, vertices):
    def vertical(value):
        # The grouped-binomial profile is strictly convex in alpha and sinh(beta).
        return math.sinh(value) if model.kind == "binomial-sinh" else value

    scales = [refs[0][1] - refs[0][0], vertical(refs[1][1]) - vertical(refs[1][0])]
    angles = [
        math.atan2(
            (vertical(y) - vertical(center[1])) / scales[1], (x - center[0]) / scales[0]
        )
        for x, y in vertices
    ]
    turns = [
        math.remainder(b - a, math.tau)
        for a, b in zip(angles, angles[1:] + angles[:1], strict=True)
    ]
    return (
        all(turn > 0 for turn in turns) or all(turn < 0 for turn in turns)
    ) and math.isclose(abs(math.fsum(turns)), math.tau, rel_tol=1e-12)


def score(model, row, refs, truth, stats, contours):
    parent, scans, vertices, contour_calls = row[:4]
    stats["fits"] += 1
    stats["valid parents"] += parent[0]
    stats["target intervals"] += model.n
    stats["target sides"] += 2 * model.n
    stats["target contours"] += contours and model.n >= 2
    add_counts(stats, "MIGRAD/polish", parent[-1])
    add_counts(stats, "contour", contour_calls)
    if len(row) == 5:
        stats["parent polishing adopted"] += row[4][1] == "adopted"
        stats["parent polishing calls"] += row[4][3]
        stats["parent polish " + row[4][1]] += 1
    assert len(scans) == model.n * parent[0]
    center = model.center()
    sides = {}
    for i, lower, upper, calls in scans:
        add_counts(stats, "MINOS", calls)
        complete = bool(lower[0] and upper[0])
        stats["complete intervals"] += complete
        if complete and truth is not None:
            inside = lower[2] <= truth[i] <= upper[2]
            exact_inside = refs[i][0] <= truth[i] <= refs[i][1]
            stats["covered truth among complete intervals"] += inside
            stats["exact truth among same intervals"] += exact_inside
            stats["truth inclusion disagreements"] += inside != exact_inside
        for j, (valid, limit, value) in enumerate((lower, upper)):
            if not valid:
                continue
            assert not limit
            reference = refs[i][j]
            expected = reference - center[i]
            reported = value - parent[4][i]
            error = (reported - expected) / abs(expected)
            coordinate = (value - reference) / abs(expected)
            level = model.gap({i: value}) / UP
            stats["valid sides"] += 1
            stats["signed displacement >3%"] += abs(error) > THRESHOLD
            stats["coordinate >3%"] += abs(coordinate) > THRESHOLD
            stats["level >3%"] += abs(level - 1) > THRESHOLD
            stats["largest signed displacement error"] = max(
                stats["largest signed displacement error"], abs(error)
            )
            stats["largest level error"] = max(
                stats["largest level error"], abs(level - 1)
            )
            sides[i, j] = {
                "fitted_parent": parent[4][i],
                "endpoint": value,
                "displacement": reported,
                "signed_displacement_error": error,
                "coordinate_error": coordinate,
                "exact_level_over_up": level,
            }
    full_contour = len(vertices) == 8
    stats["complete contours"] += full_contour
    if full_contour:
        stats["contours failing winding check"] += not contour_winds_once(
            model, center, refs, vertices
        )
        errors = [abs(model.gap({0: x, 1: y}) / CONTOUR_UP - 1) for x, y in vertices]
        stats["contour vertices >3%"] += sum(error > THRESHOLD for error in errors)
        stats["contours with any vertex >3%"] += max(errors) > THRESHOLD
        stats["largest contour level error"] = max(
            stats["largest contour level error"], max(errors)
        )
        return sides, (max(errors), vertices, errors)
    return sides, None


def polish_diagnostic(row):
    data = row[4]
    return {
        "outcome": data[1],
        "original_parent": data[2][4],
        "polish_calls": data[3],
        "search_reason": data[-1][0] if data[-1] else None,
    }


def evaluate(args):
    base, polish, search = runners(args.path.resolve())
    for name in (
        "MINUIT_CONTOUR_TRACE",
        "MINUIT_CONTOUR_TRIAL_CAP",
        "MINUIT_CONTINUATION_LOG",
        "MINUIT_CONTINUATION_RIDGE",
        "MINUIT_CONTINUATION_GRAD_ERROR",
    ):
        os.environ.pop(name, None)
    methods = METHODS + ("profile-recovery",) if args.ablation else METHODS
    all_stats = {}
    witnesses = {}
    for split in args.split:
        metrics = defaultdict(Counter)
        pairs = defaultdict(Counter)
        for model, start_index, start, truth in cases(split, args.holdout_count):
            if args.model and model.kind != args.model:
                continue
            if args.events is not None and model.events != args.events:
                continue
            if args.counts and model.counts != tuple(args.counts):
                continue
            if args.start_index is not None and start_index != args.start_index:
                continue
            refs = [
                (model.endpoint(i, -1), model.endpoint(i, 1)) for i in range(model.n)
            ]
            pair = pairs[model.kind]
            if truth is not None:
                pair["truth dimensions"] += len(truth)
                pair["exact intervals containing truth"] += sum(
                    low <= value <= high
                    for (low, high), value in zip(refs, truth, strict=True)
                )
            runs = dict(
                fit_variants(
                    model,
                    start,
                    base,
                    polish,
                    search,
                    args.retry_parent,
                    not args.no_contours,
                    methods,
                )
            )
            scored = {
                variant: score(
                    model,
                    row,
                    refs,
                    truth,
                    metrics[model.kind, variant],
                    not args.no_contours,
                )
                for variant, row in runs.items()
            }
            double, double_contour = scored["double"]
            single, single_contour = scored["float"]
            trial, trial_contour = scored["trial"]
            if args.ablation:
                checking, checking_contour = scored["profile-recovery"]
                pair["sides differing versus recovery alone"] += len(
                    trial.keys() ^ checking.keys()
                )
                pair["contours differing versus recovery alone"] += (
                    checking_contour is None
                ) != (trial_contour is None)
            pair["gained sides"] += len(trial.keys() - single.keys())
            pair["lost sides"] += len(single.keys() - trial.keys())
            pair["gained contours"] += (
                single_contour is None and trial_contour is not None
            )
            pair["lost contours"] += (
                single_contour is not None and trial_contour is None
            )
            if (
                trial_contour
                and trial_contour[0] > THRESHOLD
                and (not single_contour or single_contour[0] <= THRESHOLD)
            ):
                pair["trial contour >3%, float absent or <=3%"] += 1
                if double_contour and double_contour[0] <= THRESHOLD:
                    save_witness(
                        witnesses,
                        split,
                        "trial contour regression",
                        model,
                        start_index,
                        start,
                        runs,
                        contour=trial_contour,
                    )
            for key, output in trial.items():
                was = single.get(key)
                precise = double.get(key)
                wrong = abs(output["signed_displacement_error"]) > THRESHOLD
                if not was and wrong:
                    pair["gained sides >3%"] += 1
                if was and wrong and abs(was["signed_displacement_error"]) <= THRESHOLD:
                    pair["retained sides became >3%"] += 1
                if (
                    was
                    and not wrong
                    and abs(was["signed_displacement_error"]) > THRESHOLD
                ):
                    pair["retained sides corrected to <=3%"] += 1
                if not wrong:
                    continue
                i, j = key
                verification = {
                    "parameter": i,
                    "sign": (-1, 1)[j],
                    "exact_endpoint": refs[i][j],
                    "exact_center": model.center()[i],
                    "exact_displacement": refs[i][j] - model.center()[i],
                    "double": precise,
                    "float": was,
                    "trial": output,
                }
                save_witness(
                    witnesses,
                    split,
                    "any trial signed >3%",
                    model,
                    start_index,
                    start,
                    runs,
                    side=verification,
                )
                if precise and abs(precise["signed_displacement_error"]) <= THRESHOLD:
                    if not was:
                        save_witness(
                            witnesses,
                            split,
                            "new valid trial signed >3%, double <=3%",
                            model,
                            start_index,
                            start,
                            runs,
                            side=verification,
                        )
                    elif abs(was["signed_displacement_error"]) <= THRESHOLD:
                        save_witness(
                            witnesses,
                            split,
                            "retained trial signed >3%, float and double <=3%",
                            model,
                            start_index,
                            start,
                            runs,
                            side=verification,
                        )
                if runs["trial"][4][1] == "adopted":
                    save_witness(
                        witnesses,
                        split,
                        "adopted parent trial signed >3%",
                        model,
                        start_index,
                        start,
                        runs,
                        side=verification,
                    )
        all_stats[split] = {
            kind: {variant: dict(metrics[kind, variant]) for variant in methods}
            | {"paired": dict(pairs[kind])}
            for kind in MODELS
            if metrics[kind, "double"]
        }
    return {
        "retry_parent": args.retry_parent,
        "threshold": THRESHOLD,
        "metrics": all_stats,
        "witnesses": witnesses,
    }


def save_witness(witnesses, split, label, model, start_index, start, runs, **evidence):
    key = [
        model.events,
        MODELS.index(model.kind),
        list(model.counts),
        start_index,
        evidence.get("side", {}).get("parameter", 0),
        evidence.get("side", {}).get("sign", 0),
    ]
    split_witnesses = witnesses.setdefault(split, {})
    if label in split_witnesses and split_witnesses[label]["order"] <= key:
        return
    split_witnesses[label] = dict(
        order=key,
        model=model.kind,
        events=model.events,
        counts=model.counts,
        trials=model.trials,
        start_index=start_index,
        start=start,
        parent_polishing=polish_diagnostic(runs["trial"]),
        **evidence,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--path",
        type=Path,
        default=os.environ.get("MINUIT_SCALED_PATH"),
        help="Directory holding the pinned _trial and parent/_polish extensions",
    )
    parser.add_argument(
        "--split", nargs="+", choices=("grid", "holdout"), default=("grid", "holdout")
    )
    parser.add_argument("--model", choices=MODELS)
    parser.add_argument("--events", type=int)
    parser.add_argument("--counts", nargs="+", type=int)
    parser.add_argument("--start-index", type=int)
    parser.add_argument(
        "--ablation",
        action="store_true",
        help="add scaled scans and checked contours without parent polishing",
    )
    parser.add_argument("--holdout-count", type=int, default=48)
    parser.add_argument("--retry-parent", action="store_true")
    parser.add_argument("--no-contours", action="store_true")
    args = parser.parse_args()
    if args.path is None:
        parser.error(
            "--path or MINUIT_SCALED_PATH must point to the existing trial build"
        )
    print(json.dumps(evaluate(args), indent=2, allow_nan=False))
