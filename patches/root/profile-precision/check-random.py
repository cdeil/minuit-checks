"""Score paired output of valley-random.cxx, separating the error in the starting fit."""

import csv
import sys
from collections import Counter
from itertools import islice


def compare(name, a, b, count):
    counts, worst = Counter(), Counter()
    examples = []
    for x, y in islice(zip(a, b, strict=True), count):
        assert all(
            x[k] == y[k]
            for k in ("id", "coarse", "offset", "a", "c", "x", "y", "step", "strategy")
        )
        counts["cases"] += 1
        counts["fits"] += y["valid"] == "1"
        counts["minos"] += y["minos"] == "1"
        counts["changed"] += x != y
        for key in ["valid", "minos"]:
            counts[key + "_gained"] += y[key] == "1" and x[key] != "1"
            counts[key + "_lost"] += y[key] != "1" and x[key] == "1"
        if x["valid"] == "1" and y["valid"] == "1":
            counts["paired_parent"] += 1
            counts["changed_parent_summary"] += any(
                x[k] != y[k] for k in ("gap", "nfcn")
            )
            if x["minos"] != "1" and y["minos"] == "1":
                counts["added_on_previous_parent"] += 1
                counts["added_outside_on_previous_parent"] += float(y["miss"]) > 0.03
                worst["miss_on_previous_parent"] = max(
                    worst["miss_on_previous_parent"], float(y["miss"])
                )
        if y["minos"] == "1":
            counts["misses"] += float(y["miss"]) > 0.03
            counts["wrong_level"] += float(y["conditional"]) > 0.03
            if x["minos"] == "1":
                counts["valid_changed"] += x["hi"] != y["hi"] or x["lo"] != y["lo"]
            else:
                for k in ["miss", "conditional", "gap"]:
                    worst[k] = max(worst[k], float(y[k]))
                if float(y["miss"]) > 0.03:
                    examples.append(y)
    if counts["cases"] != (count or 60000):
        raise ValueError(f"{name} incomplete sample")
    print(name, dict(counts), "new", dict(worst))
    print(
        "new outside 3%",
        len(examples),
        "including conditional misses",
        sum(float(e["conditional"]) > 0.03 for e in examples),
    )
    for row in sorted(examples, key=lambda r: -float(r["conditional"]))[:3]:
        print(
            "  "
            + " ".join(
                f"{k}={row[k]}" for k in ["id", "coarse", "gap", "miss", "conditional"]
            )
        )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        for count in (6000, None):
            with open("random-base.log") as a, open("random-" + name + ".log") as b:
                compare(
                    name,
                    csv.DictReader(a, delimiter=" "),
                    csv.DictReader(b, delimiter=" "),
                    count,
                )
