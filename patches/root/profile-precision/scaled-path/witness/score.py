import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

from analyze import cohort, correct, rows

SOURCE = Path(os.environ["BASIN_REFERENCE"])


def oblique(paths, source=SOURCE):
    for path in paths:
        result = Counter()
        groups = {}
        with path.open() as stream:
            for (base, scaled, oracle), trial in zip(
                rows(source), csv.DictReader(stream, delimiter=" "), strict=True
            ):
                assert base["id"] == trial["id"]
                if os.getenv("BASIN_UNBOUNDED") and float(base["radius"]) > 0.0:
                    continue
                assert all(
                    base[k] == trial[k]
                    for k in ("valid", "cov", "gap", "x0", "y0", "z0")
                )
                result["base calls"] += int(scaled["calls"])
                result["guard calls"] += int(trial["calls"])
                if "counted" in trial:
                    result["reported mismatch"] += trial["calls"] != trial["counted"]
                for side in ("hi", "lo"):
                    group = cohort(base, scaled, oracle, side)
                    valid = trial["valid_" + side] == "1"
                    accurate = correct(trial, side)
                    if base["valid_" + side] == "1":
                        result["old valid"] += 1
                        result["old changed"] += not valid or base[side] != trial[side]
                    if group is None:
                        if valid and base["valid_" + side] != "1":
                            result["unexpected new"] += 1
                        continue
                    status = "correct" if accurate else "wrong" if valid else "invalid"
                    groups.setdefault(group, Counter())[status] += 1
        print(
            path.name,
            *(
                f"{key}={','.join(f'{k}:{v}' for k, v in sorted(value.items()))}"
                for key, value in sorted(groups.items())
            ),
            "calls",
            result["guard calls"],
            "delta",
            result["guard calls"] - result["base calls"],
            "old changed",
            result["old changed"],
            "mismatch",
            result["reported mismatch"],
            flush=True,
        )


def likelihood(paths, source=SOURCE):
    for path in paths:
        result = {}
        base = {
            (o[0], o[1], o[2]): o
            for line in (source / "likelihood-base.jsonl").open()
            if (o := json.loads(line))
        }
        scaled = {
            (o[0], o[1], o[2]): o
            for line in (source / "likelihood-scaled-stop.jsonl").open()
            if (o := json.loads(line))
        }
        for line in path.open():
            trial = json.loads(line)
            if not trial[2]:
                continue
            key = tuple(trial[:3])
            assert trial[3] == scaled[key][3], key
            counts = result.setdefault(trial[0], Counter())
            if not trial[3][0]:
                continue
            for b0, s0, t0 in zip(base[key][4], scaled[key][4], trial[4], strict=True):
                assert b0[0] == s0[0] == t0[0]
                counts["calls"] += t0[3][0]
                counts["reported mismatch"] += t0[3][0] != t0[3][-1]
                counts["scaled calls"] += s0[3][0]
                for b, s, t in zip(b0[1:3], s0[1:3], t0[1:3]):
                    if b[0]:
                        counts["old"] += 1
                        counts["old changed"] += t != b
                    if s[0] and not b[0]:
                        counts["gains"] += 1
                        counts["gains lost"] += not t[0]
                        counts["gains changed"] += t[0] and s != t
        print(path.name, result, flush=True)


if __name__ == "__main__":
    f = {"oblique": oblique, "likelihood": likelihood}[sys.argv[1]]
    f(map(Path, sys.argv[2:]), Path(os.getenv("BASIN_SCORE_SOURCE", SOURCE)))
