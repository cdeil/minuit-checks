"""Score the published C++ fixtures and verify the continuation call budget."""

import csv
import os
import runpy
import sys
from collections import Counter
from pathlib import Path

out = Path(sys.argv[1])
research = Path(
    os.environ.get(
        "MINUIT_RESEARCH",
        Path.home() / "code/projects/minuit-checks/patches/root/profile-precision",
    )
)

smooth = runpy.run_path(str(research / "smooth/score.py"))
smooth["check_oracle"]()
read, compare, profile = (smooth[name] for name in ("read", "compare", "Profile"))
before = read(out / "smooth-base.csv")
after = read(out / "smooth-scaled-stop.csv")
for single in (True, False):
    print("smooth", "single", single)
    compare(
        [key for key in before if profile(key).single == single],
        before,
        after,
        detail=single,
    )

score_wells = runpy.run_path(str(research / "check_wells.py"))["score"]
print(
    "oblique wells",
    dict(
        score_wells(
            *(
                out / f"oblique-{name}.tsv"
                for name in ("base", "scaled-stop", "double")
            ),
            30_000,
        )
    ),
)

with (
    (out / "budgets-base.tsv").open() as a,
    (out / "budgets-scaled-stop.tsv").open() as b,
):
    budget = Counter()
    streams = (csv.DictReader(file, delimiter=" ") for file in (a, b))
    for base, trial in zip(*streams, strict=True):
        assert tuple(base[k] for k in ("strat", "budget", "side")) == tuple(
            trial[k] for k in ("strat", "budget", "side")
        )
        limit = int(base["budget"])
        measured = int(trial["counted"])
        budget["cases"] += 1
        budget["baseline valid"] += int(base["valid"])
        budget["candidate valid"] += int(trial["valid"])
        budget["count mismatches"] += measured != int(trial["reported"])
        budget["added valid over budget"] += (
            trial["valid"] == "1" and base["valid"] == "0" and measured > limit
        )
        budget["added calls beyond budget"] += measured > max(
            limit, int(base["counted"])
        )
    print("budget cases", dict(budget))
