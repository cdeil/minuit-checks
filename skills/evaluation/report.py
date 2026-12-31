"""Summarize blind policy runs from fit-cases/drive.py. Compare paired outcomes."""

import argparse
import json
from collections import defaultdict
from pathlib import Path
from statistics import median


def load(path):
    runs = defaultdict(dict)
    for line in path.read_text().splitlines():
        r = json.loads(line)
        key = (r["budget"], r["case"])
        assert key not in runs[r["policy"]]
        runs[r["policy"]][key] = r
        assert r["nfcn"] + r["ngrad"] <= r["budget"]
        assert sum(a["nfcn"] for a in r["attempts"]) == r["nfcn"]
        assert sum(a["ngrad"] for a in r["attempts"]) == r["ngrad"]
        assert r["success"] == (r["valid"] and r["reached"])
        if r["selected"] is not None:
            assert not r["attempts"][r["selected"]].get("seed_only")
    assert runs and all(r.keys() == runs["once"].keys() for r in runs.values())
    return runs


def cost(r):
    return r["nfcn"] + r["ngrad"]


def report(rows, other=None):
    methods = [
        "once",
        *sorted(set(rows) - {"once"}, key=lambda k: (k.startswith("guided"), k)),
    ]
    base = rows["once"]
    for budget in sorted({b for b, _ in base}):
        cases = {k for k in base if k[0] == budget}
        solved = {m: {k for k in cases if rows[m][k]["success"]} for m in methods}
        common = set.intersection(*solved.values())
        print(f"## {budget:,} calls per case\n")
        print(f"{len(cases)} cases, {len(common)} passed by all methods.\n")
        print(
            "| Policy | Valid | Pass | Gain | Loss | Cap | FCN | Grad | Paired ratio | Common calls |"
            + (" Other pass | Flips |" if other else "")
        )
        print("|---" + "|---:" * (11 if other else 9) + "|")
        for m in methods:
            data = rows[m]
            rr = [data[k] for k in cases]
            ratio = [cost(data[k]) / cost(base[k]) for k in solved["once"] & solved[m]]
            result = [
                m,
                sum(r["valid"] for r in rr),
                len(solved[m]),
                len(solved[m] - solved["once"]),
                len(solved["once"] - solved[m]),
                sum(r["exhausted"] for r in rr),
                sum(r["nfcn"] for r in rr),
                sum(r["ngrad"] for r in rr),
                f"{median(ratio):.2f}" if ratio else "—",
                sum(cost(data[k]) for k in common),
            ]
            if other:
                other_success = {k for k in cases if other[m][k]["success"]}
                result.extend([len(other_success), len(solved[m] ^ other_success)])
            print("| " + " | ".join(map(str, result)) + " |")
        print()

    def wins(m):
        return {k for k, r in rows[m].items() if r["success"]}

    print("## Individual budget and case pairs\n")
    for group in ["plain", "guided"]:
        names = [m for m in methods if m.startswith(group)]
        if not names:
            continue
        print(
            f"{group.capitalize()} passes in {len(base)} pairs were "
            + ", ".join(str(len(wins(m))) for m in names)
            + "."
        )
        print()
    print("The same objective appears at several budgets. Pairs are dependent.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("other", type=Path, nargs="?")
    args = parser.parse_args()
    report(load(args.first), load(args.other) if args.other else None)
