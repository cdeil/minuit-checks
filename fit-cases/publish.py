"""Validate the paired driver records and produce the compact browser snapshot."""

import argparse
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

from bounded.fixtures import suite as bounded
from cases import suite
from classic.fixtures import suite as classic
from drive import BUDGETS, SEEDS
from holdout.fixtures import suite as holdout
from run import choose, finite

POLICIES = (
    "once",
    "retry",
    "derivative",
    "strict",
    "first",
    "structured",
    "plain1",
    "plain2",
    "plain3",
    "guided1",
    "guided2",
    "guided3",
)


EXTRA = ("direct", "paired", "reflect")


def cost(row):
    return row["nfcn"] + row["ngrad"]


def check(row, case, *, remote=False):
    if row["case"] != case.name:
        raise ValueError("Wrong case")
    same = math.isclose if remote else lambda a, b: a == b
    if (
        not same(row["target"], case.target)
        or not same(row["atol"], case.atol)
        or row["identifiable"] != case.identifiable
    ):
        raise ValueError("Target differs from fixture")
    attempts = row["attempts"]
    # Require exact replay locally. Some generated starts use transcendental functions.
    if not attempts or not all(
        math.isclose(x, y, abs_tol=1e-14, rel_tol=1e-14) if remote else x == y
        for x, y in zip(attempts[0]["start"], case.start, strict=True)
    ):
        raise ValueError("Missing or different initial point")
    if cost(row) > row["budget"] or cost(row) < 1:
        raise ValueError("Budget mismatch")
    for key in ("nfcn", "ngrad", "nresidual", "nonfinite", "outside"):
        if (
            any(a[key] < 0 for a in attempts)
            or sum(a[key] for a in attempts) != row[key]
        ):
            raise ValueError(f"{key} mismatch")
    for a in attempts:
        if not case.inside(a["start"]) or a["nresidual"] > a["nfcn"]:
            raise ValueError("Invalid input or residual counts")
        seed = a["method"] in ("least-squares", "lbfgsb")
        if bool(a.get("seed_only")) != seed:
            raise ValueError("Only Minuit results can pass")
        if (
            not seed
            and "native_nfcn" in a
            and (a["native_nfcn"] != a["nfcn"] or a["native_ngrad"] != a["ngrad"])
        ):
            raise ValueError("Minuit callback mismatch")
    selected = choose(attempts)
    if row["selected"] != selected:
        raise ValueError("Incorrect selection")
    best = attempts[selected] if selected is not None else {}
    if row["valid"] != best.get("valid", False) or row["success"] != (
        row["valid"] and row["reached"]
    ):
        raise ValueError("Score and validity disagree")
    if row["validation_calls"] != int(selected is not None and case.inside(best["x"])):
        raise ValueError("Invalid validation count")
    if row["npar"] != len(case.start) or row["nfree"] != len(case.start) - len(
        case.fixed
    ):
        raise ValueError("Different dimension")
    if not remote:
        score = None
        if row["validation_calls"]:
            with np.errstate(all="ignore"):
                score = finite(case.f(np.asarray(best["x"])))
        if row["score"] != score:
            raise ValueError("Score differs from replay")
    # Use the saved target on another CPU. Last bits can differ after regeneration.
    if row["score"] is not None:
        gap = abs(row["score"] - row["target"])
        close = gap <= row["atol"]
        if case.xtol is not None:
            close &= (
                max(abs(x - y) for x, y in zip(best["x"], case.solution, strict=True))
                <= case.xtol
            )
        if bool(close) != row["reached"]:
            raise ValueError("Target check mismatch")
    elif row["reached"]:
        raise ValueError("No validation score")


def load(path, cases, *, remote=False, policies=POLICIES):
    result = {}
    with path.open() as stream:
        for i, line in enumerate(stream, 1):
            row = json.loads(line)
            name = row["case"]
            key = name, row["budget"], row["policy"]
            if (
                key in result
                or name not in cases
                or key[1] not in BUDGETS
                or key[2] not in policies
            ):
                raise ValueError(f"{path}:{i} unexpected {key}")
            try:
                check(row, cases[name], remote=remote)
            except ValueError as exc:
                raise ValueError(f"{path}:{i} {key} {exc}") from exc
            result[key] = row
    n = len(cases) * len(policies) * len(BUDGETS)
    if len(result) != n:
        raise ValueError(f"{path} expected {n}, found {len(result)}")
    for (name, budget, _), row in result.items():
        first = result[name, budget, "once"]
        if first["attempts"][0]["start"] != row["attempts"][0]["start"] or any(
            row[k] != first[k] for k in ("target", "atol", "identifiable")
        ):
            raise ValueError(f"{path} changed inputs or targets for {name}")
    return result


def pack(row, *, extended=False):
    # Bits 0 and 1 retain the separate decisions, bit 2 an interrupted attempt.
    status = int(row["valid"]) + 2 * int(row["reached"]) + 4 * int(row["exhausted"])
    record = [status, row["nfcn"], row["ngrad"], row["nresidual"], len(row["attempts"])]
    if extended:
        # Distinguish an infeasible returned point from a transient callback.
        if row["selected"] is not None and not row["validation_calls"]:
            record[0] |= 8
        record += [row["outside"], row["nonfinite"]]
    return record


def summarize(rows, other, cases, policies=POLICIES):
    keys = [(name, b) for name in cases for b in BUDGETS]
    base = [rows[*k, "once"] for k in keys]
    print(
        "| Policy | Valid | Pass | Gain | Loss | FCN | Grad | Paired ratio | Other pass | Flips |"
    )
    print("|---" + "|---:" * 9 + "|")
    for policy in policies:
        data = [rows[*k, policy] for k in keys]
        paired = [
            (a, b)
            for a, b in zip(base, data, strict=True)
            if a["success"] and b["success"]
        ]
        delta = [
            int(y["success"]) - int(x["success"])
            for x, y in zip(base, data, strict=True)
        ]
        flips = sum(
            rows[*k, policy]["success"] != other[*k, policy]["success"] for k in keys
        )
        values = [
            policy,
            sum(r["valid"] for r in data),
            sum(r["success"] for r in data),
            delta.count(1),
            delta.count(-1),
            sum(r["nfcn"] for r in data),
            sum(r["ngrad"] for r in data),
            f"{median(cost(b) / cost(a) for a, b in paired):.3f}" if paired else "—",
            sum(other[*k, policy]["success"] for k in keys),
            flips,
        ]
        print("| " + " | ".join(map(str, values)) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument(
        "--other", type=Path, help="Generate paired report comparing two hosts"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--extended",
        action="store_true",
        help="Include the later blind samples and three new rules",
    )
    args = parser.parse_args()
    policies = POLICIES
    groups = [("main", suite(SEEDS)), ("holdout", holdout())]
    if args.extended:
        policies += EXTRA
        groups.extend([("classic", classic()), ("bounded", bounded())])
    data = {"budgets": BUDGETS, "policies": policies, "cases": []}
    if args.other:
        print("# Frozen recovery policies\n")
        print(
            "Each row counts all three budgets for each case. Valid reports Minuit status. Pass also requires the independent target. Gains and losses compare the pass sets with one numerical MIGRAD pass. FCN includes residual vectors. Grad counts analytic gradients. Paired ratio is the median ratio of total calls on pairs passed by both methods. Other pass gives the Linux count. Flips counts differences in pass sets between machines. The remaining columns use macOS. [Protocol and interpretation](README.md)\n"
        )
    seen = set()
    for group, generator in groups:
        fixtures = list(generator)
        cases = {c.name: c for c in fixtures}
        if len(fixtures) != len(cases) or seen.intersection(cases):
            raise ValueError("Duplicate case names")
        seen.update(cases)
        for name in cases:
            prefix = name.partition("/")[0]
            actual = prefix if prefix in {"holdout", "classic", "bounded"} else "main"
            if actual != group:
                raise ValueError(f"{name} outside expected sample {group}")
        file = f"{group}-all.jsonl"
        rows = load(args.first / file, cases, policies=policies)
        if args.other:
            if group != "main":
                print()
            print(
                f"## {group.title()} · {len(cases)} cases · {len(cases) * len(BUDGETS)} pairs\n"
            )
            other = load(args.other / file, cases, remote=True, policies=policies)
            summarize(rows, other, cases, policies)
        for name, c in cases.items():
            runs = [
                pack(rows[name, b, m], extended=args.extended)
                for b in BUDGETS
                for m in policies
            ]
            data["cases"].append(
                [name, len(c.start), len(c.start) - len(c.fixed), runs]
            )
    args.output.write_text(
        json.dumps(data, allow_nan=False, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
