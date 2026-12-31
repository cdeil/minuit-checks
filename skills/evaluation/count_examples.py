"""Count actual Python callbacks during the saved solutions and check the domain.

The probes run each complete example in a fresh module. This instrumentation
covers the exact named functions in these two snapshots, not arbitrary scripts.
"""

import contextlib
import io
import runpy
import sys
from collections import Counter
from pathlib import Path

NAMES = {
    "plain": [f"problem_{i}" for i in range(1, 6)],
    "guided": [
        "fixed_likelihood",
        "tilted_double_well",
        "rounded_sum_squares",
        "exponential_boundary",
        "switching_profile",
    ],
}
CAPS = (120, 320, 150, 320, 500)


def verify(group):
    path = Path(__file__).parent / "examples" / f"{group}.py"
    counts = Counter()

    def tally(frame, event, _):
        if event != "call" or frame.f_code.co_filename != str(path):
            return
        name = frame.f_code.co_name
        if name not in {
            "nll",
            "loss",
            "cost",
            "gradient",
            "centered_gradient",
            "rounded",
            "centered",
        }:
            return
        task = NAMES[group].index(frame.f_code.co_qualname.split(".")[0]) + 1
        counts[task, "grad" if "gradient" in name else "cost"] += 1
        p = frame.f_locals
        if task == 1:
            assert p["z"] == 0.25, p
        if task == 2:
            assert -2.4 <= p["x"] <= 2.4 and -1 <= p["y"] <= 1, p
        if task == 4:
            assert p["a"] >= 0 and 0 <= p["k"] <= 2, p
        if task == 5:
            assert -1.5 <= p["y"] <= 1.5, p

    saved = sys.getprofile()
    try:
        sys.setprofile(tally)
        with contextlib.redirect_stdout(io.StringIO()):
            runpy.run_path(str(path), run_name="__main__")
    finally:
        sys.setprofile(saved)
    for task, cap in enumerate(CAPS, 1):
        nfcn, ngrad = counts[task, "cost"], counts[task, "grad"]
        assert 0 < nfcn + ngrad <= cap
        print(group, task, nfcn, ngrad, nfcn + ngrad, cap)
    print(group, "total", counts.total())


if __name__ == "__main__":
    for group in NAMES:
        verify(group)
