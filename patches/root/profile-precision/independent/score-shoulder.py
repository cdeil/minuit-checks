"""Compare new MINOS ends to the exact profile and the double run."""

import sys
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

spec = spec_from_file_location("score_grid", Path(__file__).with_name("score-grid.py"))
score_grid = module_from_spec(spec)
spec.loader.exec_module(score_grid)


def compare(base, candidate, oracle):
    counts = Counter()
    absolute = []
    relative_to_fit = []
    for case, before in base.items():
        after = candidate[case]
        double = oracle[case]
        assert all(before[k] == after[k] for k in ("valid", "cov", "gap", "x0"))
        counts["cases"] += 1
        if not before["valid"]:
            continue
        counts["valid fits"] += 1
        for side in ("lo", "hi"):
            old_valid = score_grid.valid(before, side)
            new_valid = score_grid.valid(after, side)
            counts["base valid sides"] += old_valid
            counts["candidate valid sides"] += new_valid
            counts["lost sides"] += old_valid and not new_valid
            counts["changed valid sides"] += (
                old_valid and new_valid and before[side] != after[side]
            )
            if old_valid or not new_valid:
                continue
            counts["gained sides"] += 1
            if (error := score_grid.err(after, side)) > 0.03:
                counts["gained >3% off profile at fitted minimum"] += 1
                relative_to_fit.append(
                    (error, case, side, after[side], after["fit_" + side])
                )
            if (error := score_grid.err(after, side, True)) > 0.03:
                counts["gained >3% off exact endpoint"] += 1
                if (
                    score_grid.valid(double, side)
                    and score_grid.err(double, side, True) <= 0.03
                ):
                    counts["gained >3% off where double is within 3%"] += 1
                absolute.append(
                    (
                        error,
                        case,
                        side,
                        after[side],
                        after["true_" + side],
                        double[side],
                    )
                )
    for key, count in counts.items():
        print(key, count)
    print("Largest errors relative to fitted minimum")
    for row in sorted(relative_to_fit, reverse=True)[:5]:
        print(*row)
    print("Largest errors relative to exact endpoint")
    for row in sorted(absolute, reverse=True)[:5]:
        print(*row)


if __name__ == "__main__":
    compare(*(score_grid.load(path) for path in sys.argv[1:4]))
