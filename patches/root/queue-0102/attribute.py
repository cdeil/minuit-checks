"""Attribute every changed fit record of the merged tree to the step of the chain that changes it.

Usage: attribute.py BASE STEP... Each step is a cumulative build that contains the previous one. Counts records
that differ between neighbors, by stage. Also compares the first with the last build. Use the scratch directory of
check.sh, with validation-1231 and jan02 in PYTHONPATH.
"""

import argparse
from collections import Counter

from followups import pairs, stages

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("base")
parser.add_argument("steps", nargs="+")
parser.add_argument("--fits", type=int, default=12000)
parser.add_argument("--jobs", type=int, default=6)
args = parser.parse_args()
names = [args.base, *args.steps]
STAGES = ("MIGRAD", "INFO", "AGAIN", "MINOS", "CONTOUR", "HESSE", "POST")


def summary(line):
    s = stages(line)[1]
    valid = s["MIGRAD"].split()[1] == b"1"
    again = s["AGAIN"].split()[1] == b"1"
    post = s["POST"].split()[1] == b"1"
    sides = contour = 0
    if "MINOS" in s:
        m = s["MINOS"].split()
        sides = (m[1] == b"1") + (m[2] == b"1")
        contour = int(s["CONTOUR"].split()[2] == b"8")
    return s, dict(valid=valid, again=again, post=post, sides=sides, contours=contour)


steps = {(a, b): Counter() for a, b in [*zip(names, names[1:]), (names[0], names[-1])]}
total = 0
first = Counter()
for shard, i, x, others in pairs(args.steps, args.fits, args.jobs, base=args.base):
    lines = {args.base: x, **others}
    total += 1
    cache = {}

    def get(n):
        if n not in cache:
            cache[n] = summary(lines[n])
        return cache[n]

    if x != lines[names[-1]]:
        first[next(b for a, b in zip(names, names[1:]) if lines[a] != lines[b])] += 1
    for (a, b), c in steps.items():
        if lines[a] == lines[b]:
            continue
        c["changed"] += 1
        (s, p), (t, q) = get(a), get(b)
        for stage in STAGES:
            c[stage] += s.get(stage) != t.get(stage)
        for key in p:
            c[key + " new"] += max(int(q[key]) - int(p[key]), 0)
            c[key + " lost"] += max(int(p[key]) - int(q[key]), 0)
keys = [
    "changed",
    *STAGES,
    *(
        f"{k} {w}"
        for k in ("valid", "again", "post", "sides", "contours")
        for w in ("new", "lost")
    ),
]
print("fits", total)
print("| step |" + "|".join(keys) + "|\n|---|" + "---:|" * len(keys))
for (a, b), c in steps.items():
    print(f"| {a} -> {b} |" + "|".join(str(c[k]) for k in keys) + "|")
print("first step that changes a record:", dict(first))
