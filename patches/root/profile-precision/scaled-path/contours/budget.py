"""Check supplemental callback accounting and explicit caps on paired published replays."""

import argparse
from collections import Counter

from score import read

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("candidate")
    parser.add_argument("trace")
    parser.add_argument("cap", type=int)
    args = parser.parse_args()
    base, candidate = read(args.baseline), read(args.candidate)
    assert base.keys() == candidate.keys()
    budgets = {}
    with open(args.trace) as stream:
        for record in stream:
            fields = record.split()
            if fields and fields[0] == "case":
                _, model, seed, single = fields
                key = model, int(seed), single == "True"
            if fields and fields[0] == "recovery-budget":
                _, actual, reported, configured, nonfinite = fields
                budgets[key] = tuple(
                    map(int, (actual, reported, configured, nonfinite))
                )
    counts = Counter()
    for key, row in candidate.items():
        if not key[-1] or not row[0][0]:
            continue
        d = row[3]
        counts["cases"] += 1
        counts["callback mismatch"] += d[0] != d[-1]
        counts["actual callbacks"] += d[0]
        counts["actual callbacks on incomplete"] += d[0] * (len(row[2]) != 8)
        counts["complete"] += len(row[2]) == 8
        counts["lost complete"] += len(base[key][2]) == 8 and row[2] != base[key][2]
        counts["new complete"] += len(base[key][2]) < 8 and len(row[2]) == 8
        counts["nonfinite inputs"] += d[2]
        if key in budgets:
            actual, reported, configured, nonfinite = budgets[key]
            counts["extra callback mismatch"] += actual != reported
            counts["extra callbacks"] += actual
            counts["extra over cap"] += actual > min(configured, args.cap)
            counts["extra cap reached"] += actual == configured
            counts["extra returned nonfinite"] += nonfinite
    print(args.cap, dict(counts))
    assert not any(
        counts[key]
        for key in (
            "callback mismatch",
            "lost complete",
            "extra callback mismatch",
            "extra over cap",
        )
    )
