"""Try per-group differences on the stock Minuit2 with the same precision and start."""

import json
import math
import os
from collections import Counter
from pathlib import Path

import numpy as np
from oracles import CONTOUR_UP, UP
from panel import cases, runners, score


def centered(model, dtype):
    k = np.array(model.counts, dtype=dtype)
    if model.kind == "poisson-trend":
        log_k = np.log(np.maximum(k, 1))

        def f(*params):
            eta = np.array(model.canonical(tuple(map(dtype, params))), dtype=dtype)
            d = eta - log_k
            terms = np.where(k > 0, k * (np.expm1(d) - d), np.exp(eta))
            return float(np.sum(terms, dtype=dtype))

        return f

    n = np.asarray(model.trials, dtype=dtype)
    assert np.all((0 < k) & (k < n))
    p = k / n
    logit = np.log(k / (n - k))
    log_p, log_q = np.log(p), np.log1p(-p)

    def f(*params):
        z = np.asarray(
            model.canonical(tuple(map(dtype, params)), sinh=np.sinh), dtype=dtype
        )
        d = z - logit
        if np.max(np.abs(d)) <= 1:
            change = np.log1p(p * np.expm1(d))
        else:
            change = np.logaddexp(log_q, log_p + d)
        return float(np.sum(n * change - k * d, dtype=dtype))

    return f


def compare(model, start, truth, base, data, witness):
    refs = [(model.endpoint(i, -1), model.endpoint(i, 1)) for i in range(model.n)]
    zero = model.center()
    a, b = model.fcn(np.float64), centered(model, np.float64)
    for x in (start, tuple(c + 0.13 for c in zero), tuple(c - 1.7 for c in zero)):
        assert math.isclose(
            a(*x) - a(*zero), b(*x) - b(*zero), rel_tol=1e-10, abs_tol=1e-10
        )
    outputs = {}
    for key, f in (
        ("original", model.fcn(np.float32)),
        ("centered", centered(model, np.float32)),
    ):
        with np.errstate(over="ignore", invalid="ignore"):
            row = base(
                f,
                None,
                start,
                [0.25] * model.n,
                [(-math.inf, math.inf)] * model.n,
                1e-7,
                UP,
                range(model.n),
                (0, 1) if model.n > 1 else None,
                1,
                False,
                None,
                CONTOUR_UP,
            )
        sides, contour = score(model, row, refs, truth, data[key], True)
        good = {
            idx
            for idx, side in sides.items()
            if abs(side["signed_displacement_error"]) <= 0.03
            and abs(side["exact_level_over_up"] - 1) <= 0.03
            and abs(side["coordinate_error"]) <= 0.03
        }
        outputs[key] = (set(sides), good, contour is not None, bool(row[0][0]))
        if (
            model.kind == "binomial-sinh"
            and model.trials == (5, 5, 5)
            and model.counts == (2, 3, 1)
            and start[0] == -0.70
        ):
            witness[key] = sides.get((1, 1))
    first, second = outputs.values()
    for i, label in enumerate(("sides", "accurate sides")):
        data["paired"]["lost " + label] += len(first[i] - second[i])
        data["paired"]["gained " + label] += len(second[i] - first[i])
    for i, label in enumerate(("contour", "parent"), 2):
        data["paired"]["lost " + label] += first[i] and not second[i]
        data["paired"]["gained " + label] += second[i] and not first[i]


def main():
    base, _, _ = runners(Path(os.environ["MINUIT_SCALED_PATH"]).resolve())
    os.environ["MINUIT_CONTINUATION_MODE"] = "base"
    os.environ.pop("MINUIT_CONTOUR_MODE", None)
    out = {"witness": {}}
    for split in ("grid", "holdout"):
        out[split] = {}
        for model, _, start, truth in cases(split, 48):
            data = out[split].setdefault(
                model.kind,
                {key: Counter() for key in ("original", "centered", "paired")},
            )
            compare(model, start, truth, base, data, out["witness"])
    print(json.dumps(out, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
