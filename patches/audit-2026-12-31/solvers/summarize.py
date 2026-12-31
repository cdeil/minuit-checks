"""Compare paired CSV files emitted by campaign.cxx."""

import csv
import sys
from collections import Counter
from pathlib import Path


def paired(before, after):
    with before.open() as first, after.open() as second:
        for old, new in zip(csv.reader(first), csv.reader(second), strict=True):
            if old[0] != new[0]:
                raise ValueError(f"Different case IDs: {old[0]} and {new[0]}")
            yield old, new


def lines(before, after):
    totals = Counter()
    for old, new in paired(before, after):
        if old[:5] != new[:5]:
            raise ValueError((old, new))
        changed = old != new
        old_gap, new_gap = float(old[5]), float(new[5])
        totals["cases"] += 1
        totals["changed"] += changed
        totals["changed at zero starting value"] += changed and float(old[1]) == -1.
        totals["improved gap"] += new_gap < old_gap - 1e-10
        totals["worsened gap"] += new_gap > old_gap + 1e-10
        totals["baseline no descent"] += old_gap > 0.99999
        totals["patched no descent"] += new_gap > 0.99999
        totals["patched coordinate/value disagreements"] += new[-1] != "1"
    return totals


def combined(before, after):
    totals = Counter()
    for old, new in paired(before, after):
        assert old[:8] == new[:8]
        first_calls, cap = int(old[7]), int(old[1])
        exhausted = old[2] == "0" and first_calls >= cap
        totals["cases"] += 1
        totals["changed"] += old != new
        totals["exhausted or overran budget in first MIGRAD"] += exhausted
        totals["changed outside exhausted cases"] += old != new and not exhausted
        totals["exhausted result matches first MIGRAD"] += exhausted and new[8:] == new[2:8]
        totals["baseline spent extra calls after exhaustion"] += exhausted and int(old[-1]) > first_calls
        totals["baseline lost a better point after exhaustion"] += exhausted and float(old[10]) > float(old[4])
        totals["baseline recovered when budget remained"] += first_calls < cap and old[2] == "0" and old[8] == "1"
        totals["baseline valid MIGRAD results"] += old[2] == "1"
    return totals


def fumili(before, after):
    totals = {method: Counter() for method in ("ls", "tr", "trs")}
    for old, new in paired(before, after):
        assert old[:6] == new[:6]
        count = totals[old[3]]
        count["cases"] += 1
        count["changed"] += old != new
        count["baseline valid"] += int(old[6])
        count["patched valid"] += int(new[6])
        count["baseline first step exceeds radius"] += float(old[13]) > 1. + 1e-8
        count["patched first step exceeds radius"] += float(new[13]) > 1. + 1e-8
        count["baseline accepted ascent"] += int(old[14]) > 0
        count["patched accepted ascent"] += int(new[14]) > 0
        count["baseline accepted nonfinite value"] += int(old[15]) > 0
        count["patched accepted nonfinite value"] += int(new[15]) > 0
        count["baseline valid and >1 Up high"] += int(old[6]) and float(old[9]) > 1.
        count["patched valid and >1 Up high"] += int(new[6]) and float(new[9]) > 1.
        count["valid to invalid"] += int(old[6]) and not int(new[6])
        count["invalid to valid"] += int(new[6]) and not int(old[6])
        count["baseline total callback minus NFcn"] += int(old[12]) - int(old[11])
        count["patched total callback minus NFcn"] += int(new[12]) - int(new[11])
    return totals


if __name__ == "__main__":
    case, first, second = sys.argv[1:]
    summarize = {"lines": lines, "combined": combined, "fumili": fumili}[case]
    print(summarize(Path(first), Path(second)))
