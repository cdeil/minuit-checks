import csv
import sys
from collections import Counter

counts = Counter()


def records(filename):
    with open(filename) as stream:
        yield from csv.reader(stream)


for a, b in zip(records(sys.argv[1]), records(sys.argv[2]), strict=True):
    assert a[:9] == b[:9]
    api, model, _, _, _, _, _, cap, tol = map(float, a[:9])
    (
        old_valid,
        old_limit,
        old_gap,
        old_edm,
        old_reported,
        old_calls,
        old_best,
        old_x,
        old_y,
    ) = map(float, a[9:])
    (
        new_valid,
        new_limit,
        new_gap,
        new_edm,
        new_reported,
        new_calls,
        new_best,
        new_x,
        new_y,
    ) = map(float, b[9:])
    tag = "combined" if api else "simplex"
    old_valid, new_valid = bool(old_valid), bool(new_valid)
    old_good = old_valid and old_gap <= 0.01
    new_good = new_valid and new_gap <= 0.01
    counts[tag, "comparisons"] += 1
    counts[tag, "changed"] += a != b
    counts[tag, "better gap"] += old_gap > new_gap + 1.0e-6
    counts[tag, "worse gap"] += new_gap > old_gap + 1.0e-6
    counts[tag, "gained good valid"] += new_good and not old_good
    counts[tag, "lost good valid"] += old_good and not new_good
    counts[tag, "added wrong-global valid"] += (
        new_valid and new_gap > 0.01 and (not old_valid or old_gap <= 0.01)
    )
    counts[tag, "new over budget"] += old_calls <= cap < new_calls
    counts[tag, "new wrong count"] += (
        old_calls == old_reported and new_calls != new_reported
    )
for (api, category), n in counts.items():
    print(f"{api} {category}: {n}")
