"""Cross-check replay likelihoods, original probe, and new contour geometry."""

import argparse
import json
import math
import sys
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
from audit_profiles import KINDS, LEVEL, Oracle, extract_definition, load
from scipy.optimize import brentq


def counted_cost(fcn, call_stats):
    def wrapped(*p):
        answer = fcn(*p)
        call_stats["raw fcn"] += 1
        call_stats["nonfinite output"] += not math.isfinite(answer)
        call_stats["nonfinite input"] += not np.isfinite(p).all()
        call_stats["nonfinite output despite finite input"] += (
            not math.isfinite(answer) and np.isfinite(p).all()
        )
        return answer

    return wrapped


def arithmetic(make):
    for kind in KINDS:
        f, start, up, _ = make(kind, 0, np.float32)
        state = {}

        def trace(frame, event, arg, *, f=f, state=state):
            if frame.f_code is f.__code__ and event == "return":
                state.update(frame.f_locals)
            return trace

        original = sys.gettrace()
        try:
            sys.settrace(trace)
            f(*start.values())
        finally:
            sys.settrace(original)
        if kind == "gauss":
            z, data = state["z"], state["data"]
            terms = (z, data, z * z, np.sum(z * z, dtype=np.float32))
        elif kind == "expdecay":
            r, x, y = state["r"], state["x"], state["y"]
            terms = (r, x, y, r * r, np.sum(r * r, dtype=np.float32))
        else:
            lam, n, k = state["lam"], state["n"], state["k"]
            terms = (
                lam,
                n,
                k,
                np.log(lam),
                lam - n * np.log(lam),
                np.sum(lam - n * np.log(lam), dtype=np.float32),
            )
        assert all(t.dtype == np.dtype("float32") for t in terms)
        print(kind, "FCN arrays/reduction", *(t.dtype for t in terms), "Up", up)


def precision_panel(gains, make, custom_class):
    for kind, rows in gains.items():
        stats = Counter()
        locations = {}
        cache = {}
        for case in rows:
            if case[0] != "gained":
                continue
            _, typ, _, seed, i, *rest = case
            if seed not in cache:
                fp32 = make(kind, seed, np.float32)[0]
                fp64 = make(kind, seed, np.float64)[0]
                oracle = Oracle(kind, seed)
                rounded_oracle = Oracle(kind, seed, rounded=True)
                custom = custom_class(kind, seed)
                cache[seed] = fp32, fp64, oracle, rounded_oracle, custom
            fp32, fp64, oracle, rounded_oracle, custom = cache[seed]
            if typ == "side":
                _sign, coord, _, _, p = rest
                fix = {i: coord}
                target = 1.0
                p = np.array(p)
            else:
                x, y, _ = rest
                fix = {0: x, 1: y}
                target = LEVEL
                p = oracle.opt(fix)[1]
            truth = oracle.gap(fix)
            custom_level = custom.gap(fix)
            rounded = rounded_oracle.gap(fix)
            delta32 = fp32(*p) - fp32(*oracle.center)
            delta64 = fp64(*p) - fp64(*oracle.center)
            metrics = {
                "other oracle level difference": abs(truth - custom_level),
                "rounded vs unrounded level difference": abs(rounded - truth),
                "f32 vs f64 recomputed delta difference": abs(delta32 - delta64)
                / oracle.up,
                "reference objective identity residual": abs(
                    delta64 / oracle.up - truth
                ),
                "single point f32 absolute error over precision scale": (
                    abs(fp32(*p) - fp64(*p)) / (1e-7 * (abs(fp32(*p)) + oracle.up))
                ),
            }
            if typ == "contour":
                vertex = np.array([x, y])
                anchor = oracle.center[:2]
                displacement = vertex - anchor

                def level_ray(
                    t,
                    *,
                    oracle=oracle,
                    anchor=anchor,
                    displacement=displacement,
                    target=target,
                ):
                    return (
                        oracle.gap(dict(enumerate(anchor + t * displacement))) - target
                    )

                root = brentq(level_ray, 0, 1.3, xtol=2e-12)
                metrics["radial contour error"] = abs(1 / root - 1)
            for name, val in metrics.items():
                if val > stats[name]:
                    stats[name] = val
                    locations[name] = typ, seed, i, fix
        print(kind, "precision", dict(stats), "locations", locations)


def legacy(make, baseline, count):
    from iminuit import Minuit

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for kind in KINDS:
            stats = Counter()
            for seed in range(count):
                fcn, start, up, limits = make(kind, seed, np.float32)
                call_stats = Counter()

                wrapped = counted_cost(fcn, call_stats)
                m = Minuit(wrapped, *start.values())
                m.errordef = up
                for i, name in enumerate(start):
                    if name in limits:
                        m.limits[i] = limits[name]
                m.precision = 1e-7
                m.migrad()
                rec = baseline[kind, seed, True]
                stats["parent valid"] += m.valid
                stats["replay parent valid"] += rec[0][0]
                stats["parent fcn matches replay"] += m.nfcn == rec[0][-1][0]
                stats["parent coord matches replay"] += np.array_equal(
                    m.values[:], rec[0][4]
                )
                if m.valid:
                    m.minos()
                    stats["profile intervals"] += sum(
                        r.is_valid for r in m.merrors.values()
                    )
                    stats["replay profile intervals"] += sum(
                        x[1][0] and x[2][0] for x in rec[1]
                    )
                stats.update(call_stats)
            print(kind, "installed public wrapper", dict(stats))


def geometry(base, trial):
    for kind in KINDS:
        stats = Counter()
        for key in trial:
            model, seed, single = key
            if model != kind or not single:
                continue
            if len(set(map(tuple, base[key][2]))) == 8:
                continue
            vertices = np.array(trial[key][2])
            if len({tuple(row) for row in vertices}) != 8:
                continue
            oracle = Oracle(kind, seed)
            relative = vertices - oracle.center[:2]
            phi = np.arctan2(relative[:, 1], relative[:, 0])
            deltas = np.mod(np.roll(phi, -1) - phi, 2 * math.pi)
            stats["complete new contour"] += 1
            stats["positive single winding"] += np.isclose(
                deltas.sum(), 2 * math.pi
            ) and np.all(deltas < math.pi)
        print(kind, "geometry", dict(stats))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("gains")
    parser.add_argument("probe")
    parser.add_argument("likeness")
    parser.add_argument("--public-wrapper-count", type=int, default=100)
    args = parser.parse_args()
    make = extract_definition(args.probe, "make")
    custom = extract_definition(args.likeness, "Profile")
    base, trial = load(args.baseline), load(args.candidate)
    arithmetic(make)
    geometry(base, trial)
    legacy(make, base, args.public_wrapper_count)
    precision_panel(json.loads(Path(args.gains).read_text()), make, custom)


if __name__ == "__main__":
    main()
