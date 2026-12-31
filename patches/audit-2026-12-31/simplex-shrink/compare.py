import csv
import itertools
import math
import sys
from collections import defaultdict
from pathlib import Path

INTEGER_FIELDS = ("n", "trial", "budget", "valid", "above", "limit", "real", "reported")
FLOAT_FIELDS = ("tol", "fval", "direct", "best", "edm", "error")
KEY = ("api", "model", "n", "trial", "budget", "tol")


def records(path):
    with Path(path).open() as handle:
        for raw in csv.DictReader(handle):
            yield (
                raw
                | {field: int(raw[field]) for field in INTEGER_FIELDS}
                | {field: float(raw[field]) for field in FLOAT_FIELDS}
            )


def category(a, b):
    different = any(
        a[name] != b[name]
        and not (
            isinstance(a[name], float) and math.isnan(a[name]) and math.isnan(b[name])
        )
        for name in INTEGER_FIELDS + FLOAT_FIELDS
    )
    yield "all"
    if different:
        yield "changed"
    if not a["valid"] and b["valid"]:
        yield "gained_valid"
    if a["valid"] and not b["valid"]:
        yield "lost_valid"
    if a["valid"] and a["direct"] <= 0.01 and (not b["valid"] or b["direct"] > 0.01):
        yield "lost_good_valid"
    if b["valid"] and b["direct"] <= 0.01 and (not a["valid"] or a["direct"] > 0.01):
        yield "gained_good_valid"
    if b["direct"] > a["direct"] + 1.0e-6:
        yield "worse_gap"
    if a["direct"] > b["direct"] + 1.0e-6:
        yield "better_gap"
    if a["direct"] <= 0.01 and b["direct"] > 0.01:
        yield "lost_good_gap"
    if b["direct"] <= 0.01 and a["direct"] > 0.01:
        yield "gained_good_gap"
    for tag, row in [("base", a), ("patched", b)]:
        if row["valid"] and row["direct"] > 0.01:
            yield tag + "_wrong_valid"
        if row["real"] > row["budget"]:
            yield tag + "_over_budget"
        if row["real"] != row["reported"]:
            yield tag + "_count_wrong"
        if not math.isclose(
            row["direct"], row["fval"], rel_tol=1.0e-10, abs_tol=1.0e-10
        ):
            yield tag + "_fval_wrong"
    if a["real"] <= a["budget"] < b["real"]:
        yield "new_over_budget"
    if a["real"] > a["budget"] >= b["real"]:
        yield "removed_over_budget"
    if a["real"] == a["reported"] and b["real"] != b["reported"]:
        yield "new_wrong_count"
    if a["real"] != a["reported"] and b["real"] == b["reported"]:
        yield "removed_wrong_count"
    if b["valid"] and b["direct"] > 0.01 and (not a["valid"] or a["direct"] <= 0.01):
        yield "new_wrong_valid"


def main(base, patched):
    groups = defaultdict(int)
    examples = defaultdict(list)
    for a, b in itertools.zip_longest(records(base), records(patched)):
        assert a is not None and b is not None
        key = tuple(a[name] for name in KEY)
        assert key == tuple(b[name] for name in KEY)
        for category_name in category(a, b):
            for group_key in (
                ("all",),
                (a["model"],),
                (a["n"],),
                ("budget", a["budget"]),
            ):
                groups[(a["api"], group_key, category_name)] += 1
            if category_name in (
                "changed",
                "lost_good_valid",
                "lost_good_gap",
                "new_wrong_valid",
                "new_over_budget",
                "new_wrong_count",
                "gained_good_valid",
                "worse_gap",
                "better_gap",
            ):
                examples[(a["api"], category_name)].append((key, a, b))
    for (api, row, cat), value in groups.items():
        if row == ("all",):
            print(api, cat, value)
    for row in sorted({k[:2] for k in groups}, key=lambda k: (k[0], str(k[1]))):
        if row[1] == ("all",):
            continue
        print(
            *row,
            " ".join(
                f"{cat}={groups[row + (cat,)]}"
                for cat in (
                    "all",
                    "changed",
                    "better_gap",
                    "worse_gap",
                    "gained_good_valid",
                    "lost_good_valid",
                    "new_wrong_valid",
                    "new_over_budget",
                    "new_wrong_count",
                )
            ),
        )
    for group, rows in examples.items():
        if not rows:
            continue

        def priority(record, group=group):
            key, a, b = record
            delta = b["direct"] - a["direct"]
            if group[1] in ("better_gap", "gained_good_valid"):
                delta = -delta
            if group[1] == "new_over_budget":
                delta = b["real"] - b["budget"]
            return key[2], -delta

        print("\n", *group, "examples:")
        for key, a, b in sorted(rows, key=priority)[:6]:

            def subset(row):
                return [
                    row[k]
                    for k in (
                        "valid",
                        "above",
                        "limit",
                        "direct",
                        "best",
                        "edm",
                        "error",
                        "real",
                        "reported",
                    )
                ]

            print(key, subset(a), subset(b))


if __name__ == "__main__":
    main(*sys.argv[1:])
