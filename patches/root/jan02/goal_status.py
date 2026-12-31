"""What changes if HESSE on a minimum applies the EDM goal of MIGRAD, compared with the known minimum.

A decision is right if a valid minimum is within the maximum EDM (10 times the goal, 0.002 here) of the true
minimum in the function value, and an invalid one is not.

Usage: goal_status.py BUILD [REFERENCE]
"""

import sys
from collections import Counter, defaultdict

from followups import pairs, problem, stages, state

name = sys.argv[1]
base = sys.argv[2] if len(sys.argv) > 2 else "base"
LIMIT = 10 * 0.002 * 0.1
tables = defaultdict(Counter)
for shard, i, x, others in pairs([name], base=base):
    params, old = stages(x)
    _, new = stages(others[name])
    n = len(problem(params)[1])
    c = tables[shard]
    excess = float.fromhex(old["INFO"].split()[2].decode())
    good = excess <= LIMIT
    before, after = (r["POST"].split()[1] == b"1" for r in (old, new))
    c["fits"] += 1
    c["valid after HESSE"] += before
    c["valid, beyond the maximum EDM"] += before and not good
    c["invalid, within the maximum EDM"] += not before and good
    for s in ("MIGRAD", "MINOS", "CONTOUR", "HESSE", "AGAIN"):
        c[s + " changed"] += old.get(s) != new.get(s)
    c["POST numbers changed"] += old["POST"].split()[5:] != new["POST"].split()[5:]
    if before and not after:
        c["valid -> invalid, " + ("wrong" if good else "right")] += 1
    if after and not before:
        c["invalid -> valid, " + ("right" if good else "wrong")] += 1
total = Counter()
for shard, c in tables.items():
    total.update(c)
    print(shard, {k: v for k, v in c.items() if v})
print(name, dict(total))
