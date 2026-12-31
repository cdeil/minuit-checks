"""Compare paired covariance, error-definition and axis trials."""

import math
import sys
from collections import Counter
from pathlib import Path


def load(directory, case, variant):
    with (directory / f"{case}-{variant}.txt").open() as stream:
        return [tuple(map(float, line.split())) for line in stream]


def compare(directory, case, variant, size, columns, key, good):
    rows = Counter()
    before = load(directory, case, "base")
    after = load(directory, case, variant)
    if len(before) != size or len(after) != size:
        raise ValueError(f"{case} needs {size} rows per variant")
    for a, b in zip(before, after):
        if a[:columns] != b[:columns]:
            raise ValueError("Mismatched inputs")
        group = key(a)
        rows[group, "total"] += 1
        rows[group, "before"] += good(a)
        rows[group, "after"] += good(b)
        rows[group, "lost"] += good(a) and not good(b)
        rows[group, "same"] += a == b
        if case == "up":
            if a[:8] != b[:8] or b[6] != b[7]:
                raise ValueError("Fit, quality or callback count changed")
            rows[group, "finite"] += all(map(math.isfinite, b[9:]))
            if a[3] <= sys.float_info.max / 2 and a != b:
                raise ValueError("Unexpected change at conventional error definition")
    losses = sum(n for (_, name), n in rows.items() if name == "lost")
    if losses and variant != "eigen-units":
        raise ValueError(f"{variant} lost {losses} good {case} records")
    if case in {"spectrum", "axis"} and any(not good(b) for b in after):
        raise ValueError(f"{variant} missed {case} control")
    print(case, "group total before after lost identical")
    for k in sorted({k for k, _ in rows}):
        print(k, *(rows[k, col] for col in ["total", "before", "after", "lost", "same"]))
    if case == "spectrum":
        print("worst normalized absolute error after", max(b[4] for b in after))
    elif case == "up":
        print("finite error and covariance fields after", sum(rows[g, "finite"] for g in range(3)))
    elif case == "axis":
        print("example loss", next(((a, b) for a, b in zip(before, after) if good(a) and not good(b)), None))


def main(out):
    original = load(out, "display", "base")
    fixed = load(out, "display", "plot-bin-range")
    if len(fixed) != 4 or original[:2] != fixed[:2] or any(row[-1] != 1 for row in fixed):
        raise ValueError("Check translated axis coverage")
    print("centres ±125, bin counts before and after", [(a[3], b[3]) for a, b in zip(original[2:], fixed[2:])])
    for name in ("eigen-units", "eigen-common-scale"):
        print(name)
        compare(out, "spectrum", name, 17598, 4, lambda r: int(r[0]), lambda r: r[4] < 1e-5)
        compare(out, "mixed", name, 61398, 4, lambda r: int(r[2]), lambda r: r[5] == 1)
        compare(out, "block", name, 36228, 5, lambda r: int(r[4]), lambda r: r[5] == 1)
    compare(out, "up", "large-error-def", 14850, 4, lambda r: int(r[2]), lambda r: r[8] < 1e-12)
    compare(out, "axis", "plot-bin-range", 46116, 5, lambda r: int(r[2]), lambda r: r[5] == 1)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
