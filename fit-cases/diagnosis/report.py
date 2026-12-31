"""Print per-case paired counts from the reviewed diagnostic study."""

import json
import sys
from pathlib import Path

from trial import assignments


def pairs(rows):
    expected = {
        session: (split, arm, case) for session, split, arm, case in assignments()
    }
    pairs = {}
    for row in rows:
        key = row["split"], row["policy"], row["case"]
        if expected.pop(row["session"], None) != key:
            raise ValueError(
                f"Unknown, mismatched or duplicate session {row['session']}"
            )
        n = row["counts"].get("model", 0) + row["counts"].get("jacobian", 0)
        if n != row["charged"] or not 0 <= n <= row["budget"]:
            raise ValueError(f"Incorrect call accounting for {row['session']}")
        phases = row["stages"]
        original = sum(
            counts.get("model", 0) + counts.get("jacobian", 0)
            for name, counts in phases.items()
            if name.startswith("reproduce")
        )
        pairs.setdefault((row["split"], row["case"]), {})[row["policy"]] = (
            original,
            n,
            row["success"],
        )
    if expected:
        raise ValueError(f"Missing sessions {sorted(expected)}")
    for key, pair in sorted(
        pairs.items(), key=lambda item: (item[0][0] != "open", item[0][1])
    ):
        original, plain, ok = pair["plain"]
        repeated, guided, ok2 = pair["guided"]
        if original != repeated:
            raise ValueError(f"Different cost for reproducing {key}")
        yield (*key, original, plain, guided, ok and ok2)


def table(filename):
    rows = list(pairs(map(json.loads, Path(filename).read_text().splitlines())))
    print("| Split | Case | Original | Plain | Guided | Difference |")
    print("|---|---|---:|---:|---:|---:|")
    for split, name, original, plain, guided, passed in rows:
        delta = f"{guided - plain:+d}" if passed else "incomplete"
        print(f"| {split} | {name} | {original} | {plain} | {guided} | {delta} |")
    complete = [row for row in rows if row[-1]]
    totals = [sum(row[j] for row in complete) for j in (2, 3, 4)]
    print(
        f"| Both passed | {len(complete)} | {totals[0]} | {totals[1]} | "
        f"{totals[2]} | {totals[2] - totals[1]:+d} |"
    )


if __name__ == "__main__":
    table(sys.argv[1])
