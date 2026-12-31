"""Replay the holdout from its supplied starts with ordinary iminuit settings."""

import argparse
import json
import platform
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import iminuit
import numpy as np
import scipy

from holdout.fixtures import suite
from run import run


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", nargs="+", default=["*"])
    parser.add_argument("--budgets", nargs="+", type=int, default=[10000])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--with-gradient",
        action="store_true",
        help="add a gradient-supplied single pass",
    )
    args = parser.parse_args()
    if min(args.budgets) < 1:
        parser.error("Budgets must be positive")
    cases = [
        c
        for c in suite()
        if any(fnmatchcase(c.name, pattern) for pattern in args.cases)
    ]
    if not cases:
        parser.error("No matching cases")

    print(
        "Python",
        platform.python_version(),
        "iminuit",
        iminuit.__version__,
        "NumPy",
        np.__version__,
        "SciPy",
        scipy.__version__,
        platform.system(),
        platform.machine(),
        file=sys.stderr,
    )
    with args.output.open("w", encoding="utf-8") as out:
        for case in cases:
            methods = ["once", "default"]
            if args.with_gradient and case.grad is not None:
                methods.append("gradient")
            for budget in dict.fromkeys(args.budgets):
                for method in methods:
                    row = run(case, method, budget)
                    print(
                        json.dumps(row, allow_nan=False, separators=(",", ":")),
                        file=out,
                    )


if __name__ == "__main__":
    main()
