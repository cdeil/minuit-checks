"""Time the imports and probe the public minimize export in fresh interpreters."""

import argparse
import random
import statistics
import subprocess
import sys
from pathlib import Path

FIT = (
    "from iminuit import Minuit; m=Minuit(lambda x: x*x,1); m.migrad(); assert m.valid"
)
CASES = {
    "bare": ("", "import iminuit"),
    "class": ("", "from iminuit import Minuit"),
    "fit": ("", FIT),
    "numpy + class": ("import numpy", "from iminuit import Minuit"),
    "numpy + fit": ("import numpy", FIT),
    "version": ("", "from iminuit import __version__"),
}
PROBES = {
    "direct": "",
    "submodule first": "import iminuit.minimize",
    "Qt first": "from PySide6 import QtCore",
}


def run(folder, code):
    return subprocess.check_output(
        [sys.executable, "-c", code], cwd=folder / "src", text=True
    ).strip()


def measure(root, samples):
    variants = ["base", "init", "lazy"]
    rng = random.Random(1198)
    times = {(case, v): [] for case in CASES for v in variants}
    for v in variants:
        module = run(root / v, "import iminuit; print(iminuit.__file__)")
        assert Path(module).resolve().is_relative_to((root / v).resolve()), module
        for label, prep in PROBES.items():
            value = run(
                root / v,
                f"{prep}\nfrom iminuit import minimize\nprint(type(minimize).__name__, callable(minimize))",
            )
            print(v, label, value)
    for i in range(samples + 1):
        keys = list(CASES)
        rng.shuffle(keys)
        for key in keys:
            prep, task = CASES[key]
            order = variants.copy()
            rng.shuffle(order)
            for name in order:
                code = (
                    f"import time,sys\n{prep}\nt=time.perf_counter_ns()\n{task}\n"
                    "print((time.perf_counter_ns()-t)/1e6,int('numpy' in sys.modules))"
                )
                elapsed, numpy = run(root / name, code).split()
                expected = name == "base" or key not in ("bare", "version")
                assert bool(int(numpy)) == expected, (key, name)
                if i:
                    times[key, name].append(float(elapsed))
    print("Median milliseconds", *variants, sep="\t")
    for case in CASES:
        print(
            case,
            *(f"{statistics.median(times[case, v]):.2f}" for v in variants),
            sep="\t",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--samples", type=int, default=21)
    args = parser.parse_args()
    measure(args.root, args.samples)
