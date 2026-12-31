"""Minima whose validity changes: distance to the known minimum and the reported EDM."""

import sys
from collections import Counter, defaultdict

import numpy as np

from followups import pairs, problem, stages, state

name = sys.argv[1]
t = defaultdict(Counter)
rows = defaultdict(list)
for shard, i, x, o in pairs([name], jobs=4):
    params, old = stages(x)
    new = stages(o[name])[1]
    if old["MIGRAD"] == new["MIGRAD"]:
        continue
    n = len(problem(params)[1])
    f, g = (r["MIGRAD"].split() for r in (old, new))
    e = [float.fromhex(r["INFO"].split()[2].decode()) for r in (old, new)]
    c = t[shard]
    c["changed"] += 1
    if f[1] != g[1]:
        label = "valid -> invalid" if f[1] == b"1" else "invalid -> valid"
        c[label] += 1
        c[label + ", excess above 0.002: before"] += e[0] > 0.002
        c[label + ", excess above 0.002: after"] += e[1] > 0.002
        c[label + (", call limit" if b"1" in (f[3], g[3]) else ", EDM")] += 1
        rows[label].append((e[0], e[1], state(old["MIGRAD"], 4, n)[1], state(new["MIGRAD"], 4, n)[1]))
for s, c in t.items():
    print(s, dict(c))
for k, v in rows.items():
    v = np.array(v)
    print(k, len(v), "\nquantiles 10 50 90% of excess before, excess after, EDM before, EDM after")
    print(np.quantile(v, [0.1, 0.5, 0.9], axis=0).T)
