"""Compare two outputs of matrix.cxx row by row, without the reported counts: unchanged.py BASE OTHER"""

import csv
import sys
from collections import Counter

a, b = (list(csv.DictReader(open(p), delimiter="\t")) for p in sys.argv[1:3])
assert len(a) == len(b), (len(a), len(b))
changed = Counter()
for x, y in zip(a, b):
    diff = [k for k in x if k not in ("reported", "ok") and x[k] != y[k]]
    if diff:
        changed[x["op"].removesuffix(" again"), ",".join(diff)] += 1
print(f"{len(a):,} rows, {changed.total():,} changed apart from the reported count")
for k, n in changed.most_common(12):
    print(n, *k)
