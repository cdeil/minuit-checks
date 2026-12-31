"""Pair the fits of nan_costs: python nan_pairs.py BEFORE.fits AFTER.fits. Prints changes per family."""
import sys
from collections import Counter
a, b = (dict((tuple(l.split()[:3]), int(l.split()[3])) for l in open(p)) for p in sys.argv[1:])
assert a.keys() == b.keys()
c = {}
names = ["invalid", "wrong", "good"]
for k in a:
    if a[k] != b[k]:
        c.setdefault(k[0], Counter())[names[a[k]] + " -> " + names[b[k]]] += 1
total = Counter()
for k, v in sorted(c.items()):
    print("family", k, dict(v))
    total.update(v)
print("all", len(a), "good before", sum(v == 2 for v in a.values()), "after", sum(v == 2 for v in b.values()), dict(total))
