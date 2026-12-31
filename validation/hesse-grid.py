"""Count the changes in hesse-grid.cxx. Keep failure reasons separate."""

import csv
import sys
from collections import Counter


def load(name, budget):
    with open(f"grid-{name}.tsv") as f:
        rows = [
            r for r in csv.DictReader(f, delimiter=" ") if int(r["budget"]) == budget
        ]
    ids = {
        tuple(row[key] for key in ("n", "weight", "start", "strategy")) for row in rows
    }
    if len(rows) != 180 or len(ids) != len(rows):
        raise ValueError(f"{name}, budget {budget}: expected 180 distinct fits")
    return rows


for name in sys.argv[1:]:
    for budget in (0, 1000000, 3):
        counts = Counter()
        for before, r in zip(load("base", budget), load(name, budget), strict=True):
            for key in (
                "n",
                "weight",
                "start",
                "strategy",
                "budget",
                "fit",
                "nfcn",
                "gap",
            ):
                if before[key] != r[key]:
                    raise ValueError((key, before, r))
            if r["actual"] != r["reported"]:
                raise ValueError(("unaccounted calls", r))
            counts["fits"] += r["fit"] == "1"
            counts["hesse_valid"] += r["valid"] == "1"
            counts["out_of_calls"] += r["hesse_limit"] == "1"
            counts["above_edm"] += r["above"] == "1"
            counts["gained"] += r["valid"] == "1" and before["valid"] != "1"
            if r["valid"] != "1" and before["valid"] == "1":
                counts["lost"] += 1
                counts["lost_with_gap_below_0.002"] += float(r["gap"]) <= 0.002
        print(name, budget, dict(counts))
