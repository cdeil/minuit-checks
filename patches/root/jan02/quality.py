"""Quality of every fit record against the known minimum and covariance, for the reference and named builds.

For MIGRAD, a second MIGRAD, HESSE on the user state and HESSE on the minimum: valid results, valid results more
than 0.01 Up above the minimum, and errors with covariance status 3 that are off by 10% or a factor of 2.
"gained" and "lost" pair the fits: a result is good if it is valid, within 0.01 Up and has all errors within 10%.
"""

import argparse
from collections import Counter, defaultdict

import numpy as np

from followups import covariance, pairs, problem, stages, state

parser = argparse.ArgumentParser()
parser.add_argument("names", nargs="*")
parser.add_argument("--fits", type=int, default=12000)
parser.add_argument("--detail", action="store_true", help="one table per condition")
parser.add_argument("--jobs", type=int, default=4)
args = parser.parse_args()
STAGES = {"MIGRAD": 4, "AGAIN": 3, "HESSE": 1, "POST": 4}
tables = defaultdict(lambda: defaultdict(Counter))


def judge(record, true, n, c):
    """Fill the counter and return which stages are good"""
    good = {}
    excess = float.fromhex(record["INFO"].split()[2].decode())
    c["fits"] += 1
    for stage, skip in STAGES.items():
        if stage not in record:
            good[stage] = False
            continue
        f = record[stage].split()
        valid, _, status, err, _ = state(record[stage], skip, n)
        if stage in ("MIGRAD", "POST"):
            valid = f[1] == b"1"
        off = excess
        if stage == "AGAIN":
            valid, off = f[1] == b"1", float.fromhex(f[2].decode())
        with np.errstate(all="ignore"):
            r = err / true
        ten = not np.all(np.abs(r - 1) <= 0.1)
        two = not np.all((r <= 2) & (r >= 0.5))
        c[stage, "calls"] += int(f[0])
        c[stage, "valid"] += valid
        c[stage, "valid, off minimum"] += valid and not off <= 0.01
        c[stage, "accurate"] += valid and status == 3
        c[stage, "accurate, error off 10%"] += valid and status == 3 and ten
        c[stage, "accurate, error off x2"] += valid and status == 3 and two
        c[stage, "not accurate, errors within 10%"] += valid and status != 3 and not ten
        good[stage] = valid and off <= 0.01 and not ten
    if "MINOS" in record:
        m = record["MINOS"].split()
        c["MINOS sides"] += (m[1] == b"1") + (m[2] == b"1")
        c["MINOS calls"] += int(m[0])
        c["contours"] += record["CONTOUR"].split()[2] == b"8"
    return good


for shard, i, x, others in pairs(args.names, args.fits, args.jobs):
    params, old = stages(x)
    kind, a, b, _ = problem(params)
    true = np.sqrt(np.diag(covariance(kind, a, b)))
    group = shard if args.detail else "large" if shard[0][0] == "exact" else shard[0][0] + " " + shard[0][1]
    before = judge(old, true, len(a), tables[group]["base"])
    for name, y in others.items():
        c = tables[group][name]
        new = stages(y)[1]
        after = judge(new, true, len(a), c)
        for s in STAGES:
            c[s, "changed"] += old.get(s) != new.get(s)
            c[s, "gained"] += after[s] and not before[s]
            c[s, "lost"] += before[s] and not after[s]
        for s in ("MINOS", "CONTOUR"):
            c[s + " changed"] += old.get(s) != new.get(s)
for group, t in tables.items():
    print("\n##", group)
    keys = list(dict.fromkeys(k for c in t.values() for k in c))
    print("| |" + "|".join(t) + "|\n|---|" + "---:|" * len(t))
    for k in keys:
        if any(c[k] for c in t.values()):
            print("|", k if isinstance(k, str) else ": ".join(k), "|", " | ".join(str(int(c[k])) for c in t.values()), "|")
