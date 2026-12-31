import os
import sys
from pathlib import Path

import numpy as np


def load(name):
    arr = np.genfromtxt(
        Path(f"{os.environ.get('HESSE_SCORE_PREFIX', '')}{name}.tsv"), names=True
    )
    assert np.array_equal(arr["id"], np.arange(len(arr)))
    assert np.array_equal(arr["actualCalls"], arr["nFcn"])
    return arr


def good(arr):
    error = np.maximum(arr["diagError"], arr["offError"])
    return (error < 0.02) & (arr["status"] == 3) & (arr["valid"] == 1)


base = load("base")
reference = good(base)
model = base["model"]
noise = base["noiseKind"]
clean = noise == 0
simple = (
    clean
    & (base["units"] == 0)
    & (base["shift"] == 0)
    & (base["step"] <= 10)
    & (base["bound"] == 0)
    & (base["offset"] <= 1e5)
    & (base["strategy"] == 1)
)
subsets = {
    "all": np.ones(len(base), dtype=bool),
    "smooth": clean,
    "simple": simple,
    "smooth_quad": clean & (model == 0),
    "smooth_axis_quartic": clean & (model == 1),
    "smooth_joint_quartic": clean & (model == 2),
    "smooth_mixed_only": clean & (model == 3),
    "smooth_soft": clean & (model == 4),
    "smooth_bend": clean & (model == 5),
    "smooth_exp": clean & (model == 6),
    "smooth_offset0": clean & (base["offset"] == 0),
    "smooth_offsetbig": clean & (base["offset"] >= 1e7),
    "smooth_unbounded": clean & (base["bound"] == 0),
    "smooth_lower": clean & (base["bound"] == 1),
    "smooth_two_sided": clean & (base["bound"] == 2),
    "smooth_near_bound": clean & (base["bound"] == 3),
    "smooth_strategy0": clean & (base["strategy"] == 0),
    "smooth_strategy1": clean & (base["strategy"] == 1),
    "smooth_strategy2": clean & (base["strategy"] == 2),
    "smooth_strategy3": clean & (base["strategy"] == 3),
    "quantized": noise == 1,
    "stochastic": noise == 2,
    "stochastic_default": (noise == 2) & (base["precise"] == 0),
    "stochastic_declared": (noise == 2) & (base["precise"] == 1),
}
keys = [
    "id",
    "n",
    "model",
    "shape",
    "rho",
    "offset",
    "units",
    "shift",
    "step",
    "bound",
    "strategy",
    "budget",
    "noiseKind",
    "noise",
    "precise",
    "status",
    "C00",
    "C01",
    "actualCalls",
]
print(
    "variant subset size base_pass pass gained lost accurate_bad positive_def_added positive_def_lost delta_calls_mean delta_calls_max"
)
variants = sys.argv[1:] or [
    "base",
    "reuse",
    "reusecompare",
    "ratio",
    "target",
    "central",
    "stablearith",
]
for variant in variants:
    arr = base if variant == "base" else load(variant)
    for key in arr.dtype.names[:15]:
        assert np.array_equal(arr[key], base[key])
    current = good(arr)
    gained = current & ~reference
    lost = reference & ~current
    calls = arr["actualCalls"] - base["actualCalls"]
    for subset, mask in subsets.items():
        if not np.any(mask):
            continue
        print(
            variant,
            subset,
            np.count_nonzero(mask),
            np.count_nonzero(mask & reference),
            np.count_nonzero(mask & current),
            np.count_nonzero(mask & gained),
            np.count_nonzero(mask & lost),
            np.count_nonzero(mask & ~current & (arr["status"] == 3)),
            np.count_nonzero(mask & (base["status"] != 3) & (arr["status"] == 3)),
            np.count_nonzero(mask & (base["status"] == 3) & (arr["status"] != 3)),
            f"{np.mean(calls[mask]):.3f}",
            int(np.max(calls[mask])),
        )
    for key, mask in [("clean", clean), ("noisy", ~clean)]:
        # Print the first three smallest-offset losses, ordered by comparison settings.
        for idx in np.where(mask & lost)[0][:3]:
            b = base[idx]
            c = arr[idx]
            print(
                "loss",
                variant,
                key,
                *(b[k] for k in keys),
                "|",
                *(c[k] for k in keys[15:]),
            )
