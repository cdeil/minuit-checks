import sys
from collections import Counter
from pathlib import Path


def load(path):
    rows = {}
    for line in Path(path).read_text().splitlines():
        field, ident, *data = line.split()
        rows[field, int(ident)] = data
    return rows


base = load(sys.argv[1])
changed = load(sys.argv[2])
assert set(base) == set(changed)
counts = Counter()
deltas = []
for key, left in base.items():
    field, ident = key
    right = changed[key]
    if field in ("input", "fit"):
        counts[field + " rows"] += 1
        counts[field + " changed"] += left != right
        if field == "fit":
            counts["fit has finite valid start"] += left[0] == "1" and left[2] == "0"
        continue

    counts[field + " rows"] += 1
    counts[field + " FCN nonfinite base"] += int(left[1])
    counts[field + " FCN nonfinite changed"] += int(right[1])
    counts[field + " changed"] += left != right
    counts[field + " changed after finite base"] += left != right and left[1] == "0"
    counts[field + " improved finite"] += left[1] != "0" and right[1] == "0"
    counts[field + " worsened finite"] += right[1] != "0" and left[1] == "0"
    if field == "contour":
        counts[field + " complete base"] += left[4] == "10"
        counts[field + " complete changed"] += right[4] == "10"
        if left[4] != right[4]:
            counts[f"{field} npoint {left[4]}->{right[4]}"] += 1
            deltas.append((field, ident, left, right))
        continue

    for j, name in enumerate(("valid", "limit", "maxfn", "newmin"), start=3):
        counts[f"{field} {name} base"] += left[j] == "1"
        counts[f"{field} {name} changed"] += right[j] == "1"
        if left[j] != right[j]:
            counts[f"{field} {name} {left[j]}->{right[j]}"] += 1
            deltas.append((field, ident, left, right))
    if left[6] == right[6] == "1" and left[10] != right[10]:
        counts[field + " changed lower fval"] += 1
        deltas.append((field, ident, left, right))
    if int(right[0]) != int(right[8]):
        counts[field + " inconsistent changed count"] += 1

for key, value in counts.items():
    print(f"{key:44} {value}")
for field, ident, left, right in deltas[:30]:
    print(f"{field} {ident}", " ".join(base["input", ident]), left, right)
