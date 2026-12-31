"""Score center, signed displacement, coordinate, level, status, covariance and calls."""

import argparse
import json
import math
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.append(os.environ["MINUIT_SCALED_PATH"])
from likeness import Profile


def read(path):
    with open(path) as file:
        return {(r[0], r[1], r[2]): r[3:] for r in map(json.loads, file)}


def normalize(x):
    return float(x) if isinstance(x, (float, np.floating)) else int(x)


def compare(candidate, baseline, scaled_stop, level_checks):
    metrics = defaultdict(Counter)
    maxima = defaultdict(dict)
    cases = defaultdict(Counter)
    centers = defaultdict(list)

    def peak(kind, label, value, seed, *coordinates):
        if not math.isfinite(value):
            metrics[kind][label + " nonfinite"] += 1
            return
        if label not in maxima[kind] or value > maxima[kind][label][0]:
            maxima[kind][label] = (float(value), seed, *coordinates)

    def threshold(kind, metric, value, seed, *detail):
        metrics[kind][metric + " >3%"] += value > 0.03
        peak(kind, metric, value, seed, *detail)

    for (kind, seed, single), row in candidate.items():
        key = (kind, seed, single)
        prior = scaled_stop[key]
        base = baseline[key]
        oracle = scaled_stop[kind, seed, False]
        stats = metrics[kind]
        stats["fits"] += 1
        stats["outer valid"] += row[0][0]
        stats["outer valid changed"] += row[0][0] != prior[0][0]
        stats["parent calls"] += row[0][-1][0]
        stats["MINOS calls"] += sum(x[-1][0] for x in row[1])
        stats["contour calls"] += row[3][0]
        stats["nonfinite parent coordinates"] += row[0][-1][2]
        stats["nonfinite MINOS coordinates"] += sum(x[-1][2] for x in row[1])
        stats["nonfinite contour coordinates"] += row[3][2]
        stats["parent count discrepancy"] += row[0][-1][0] != row[0][-1][-1]
        stats["MINOS count discrepancy"] += sum(x[-1][0] != x[-1][-1] for x in row[1])
        stats["contour count discrepancy"] += row[3][0] != row[3][-1]
        if len(row) == 5:
            _, outcome, original, extra, budget, final, _intermediate, model = row[4]
            stats["extra polishing calls"] += extra
            stats["polishing over budget"] += extra > budget
            cases[kind][outcome] += 1
            peak(kind, "extra polishing calls", extra, seed, outcome)
            if final:
                stats["proposal valid"] += final[0]
                stats["proposal covariance status 3"] += final[1] == 3
                stats["proposal HESSE failed"] += final[9]
                stats["proposal EDM invalid"] += final[11]
            if model and model[0] == "proposed":
                stats["model proposed"] += 1
                peak(kind, "model uncertainty", model[3]["uncertainty"], seed)
                peak(
                    kind,
                    "model final residual bound",
                    model[3]["residual"] + model[3]["residual_error"],
                    seed,
                )
            if outcome == "adopted":
                up = 0.5 if kind != "expdecay" else 1.0
                stats["adopted EDM worse"] += final[3] > original[3]
                stats["adopted FCN higher"] += final[2] > original[2]
                stats["adopted changed precision"] += final[12] != original[12]
                stats["adopted covariance lost"] += (
                    final[1] != 3 or not final[6] or not final[7] or final[8]
                )
                peak(kind, "adopted EDM/Up", final[3] / up, seed)
                peak(
                    kind, "adopted EDM increase/Up", (final[3] - original[3]) / up, seed
                )
                peak(
                    kind, "adopted FCN increase/Up", (final[2] - original[2]) / up, seed
                )
                p = np.asarray(final[4])
                old = np.asarray(original[4])
                n = len(old)
                c = np.reshape(original[5], (n, n))
                cov = np.reshape(final[5], (n, n))
                L = np.linalg.cholesky(c)
                t = np.linalg.solve(L, cov)
                relative_cov = np.linalg.solve(L, t.T).T
                eigen = np.linalg.eigvalsh(relative_cov)
                peak(
                    kind,
                    "adopted covariance relative eigenvalue change",
                    max(abs(eigen - 1)),
                    seed,
                )
                peak(
                    kind,
                    "adopted maximum marginal parent shift",
                    max(abs(p - old) / np.sqrt(np.diag(c))),
                    seed,
                )
                peak(
                    kind,
                    "adopted whitened parent shift",
                    np.linalg.norm(np.linalg.solve(L, p - old)),
                    seed,
                )
            elif row[:4] != prior[:4]:
                assert row[0][:-1] == prior[0][:-1] and row[1:4] == prior[1:4], (
                    kind,
                    seed,
                    outcome,
                )
        if not row[0][0]:
            continue
        model_oracle = Profile(kind, seed) if level_checks else None
        stats["valid intervals"] += sum(e[1][0] and e[2][0] for e in row[1])
        stats["complete contours"] += len(row[2]) == 8
        stats["lost control complete contours"] += (
            len(prior[2]) == 8 and len(row[2]) != 8
        )
        stats["gained control complete contours"] += (
            len(prior[2]) != 8 and len(row[2]) == 8
        )
        if len(row[2]) == 8 and model_oracle:
            target = -2 * math.log(0.32)
            for x, y in row[2]:
                threshold(
                    kind,
                    "contour vertex level",
                    abs(model_oracle.gap({0: x, 1: y}) / target - 1),
                    seed,
                    x,
                    y,
                )
        if len(row[2]) == len(oracle[2]) == 8:
            d = [
                [
                    abs(x - oracle[0][4][i])
                    for x in (oracle[1][i][1][2], oracle[1][i][2][2])
                ]
                for i in (0, 1)
            ]
            divisor = np.mean(d, axis=1)
            points_ref = np.asarray(oracle[2])
            for point in row[2]:
                delta = (points_ref - point) / divisor
                peak(
                    kind,
                    "contour nearest reference vertex distance",
                    min(np.linalg.norm(delta, axis=1)),
                    seed,
                    *point,
                )
        for actual, ref, old, historical in zip(
            row[1], oracle[1], prior[1], base[1], strict=True
        ):
            i = actual[0]
            ref_center = oracle[0][4][i]
            center = row[0][4][i]
            old_center = prior[0][4][i]
            typical_width = sum(abs(ref[k][2] - ref_center) for k in (1, 2)) / 2
            center_error = abs(center - ref_center) / typical_width
            centers[kind].append(center_error)
            threshold(kind, "center vs double", center_error, seed, i)
            if model_oracle:
                threshold(
                    kind,
                    "center vs exact",
                    abs(center - model_oracle.center[i]) / typical_width,
                    seed,
                    i,
                )
            for identifier, e, r, o, h in zip(
                (-1, 1), actual[1:3], ref[1:3], old[1:3], historical[1:3]
            ):
                stats["valid sides"] += e[0]
                stats["lost scaled-stop valid sides"] += o[0] and not e[0]
                stats["gained scaled-stop valid sides"] += not o[0] and e[0]
                stats["lost baseline valid sides"] += h[0] and not e[0]
                stats["gained baseline valid sides"] += not h[0] and e[0]
                if not (e[0] and r[0]) or e[1] or r[1]:
                    stats["unpaired returned sides"] += e[0]
                    continue
                displacement = r[2] - ref_center
                categories = ["all"]
                categories.append("baseline-valid" if h[0] else "new")
                for cat in categories:
                    threshold(
                        kind,
                        cat + " coordinate",
                        abs((e[2] - r[2]) / displacement),
                        seed,
                        i,
                        identifier,
                    )
                    threshold(
                        kind,
                        cat + " signed",
                        abs(((e[2] - center) - displacement) / displacement),
                        seed,
                        i,
                        identifier,
                    )
                    if model_oracle:
                        gap = model_oracle.gap({i: e[2]})
                        threshold(
                            kind, cat + " level", abs(gap - 1.0), seed, i, identifier
                        )
                if o[0]:
                    stats["paired signed worsened"] += abs(
                        e[2] - center - displacement
                    ) > abs(o[2] - old_center - displacement)
                if model_oracle:
                    exact_center = model_oracle.center[i]
                    signed = e[2] - center
                    inside = model_oracle.gap({i: exact_center + signed / 1.03})
                    outside = model_oracle.gap({i: exact_center + signed / 0.97})
                    stats["all signed >3% vs exact"] += not (
                        signed * identifier > 0 and inside <= 1 <= outside
                    )
    for k in metrics:
        stats = metrics[k]
        stats["median center vs double"] = np.median(centers[k])
        stats["p99 center vs double"] = np.quantile(centers[k], 0.99)
    return {
        "metrics": {
            k: {m: normalize(x) for m, x in v.items()} for k, v in metrics.items()
        },
        "outcomes": cases,
        "maxima": maxima,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate")
    parser.add_argument("--levels", action="store_true")
    parser.add_argument("--contours", choices=("checked", "checked-refit"))
    args = parser.parse_args()
    prior = Path(os.environ["MINUIT_SCALED_PATH"]) / "scores"
    scaled_stop = read(prior / "likelihood-scaled-stop.jsonl")
    if args.contours:
        # Keep the one-coordinate controls and replace only the matched contour
        # and its counters with those of the corresponding unpolished replay.
        directory = prior.parent / "contours" / "results"
        paired = read(directory / f"published-{args.contours}.jsonl")
        assert paired.keys() == scaled_stop.keys()
        for key, row in paired.items():
            ref = scaled_stop[key]
            assert row[0] == ref[0] and not row[1], key
            if not key[2]:
                assert row[2:4] == ref[2:4], key
            ref[2:4] = row[2:4]
    if args.candidate == "scaled-stop":
        new = {k: v for k, v in scaled_stop.items() if k[2]}
    else:
        new = read(args.candidate)
    rows = compare(new, read(prior / "likelihood-base.jsonl"), scaled_stop, args.levels)
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
