#!/usr/bin/env python3
"""Compare mutation runs and emit a compact tab-separated detection table."""

import argparse
import csv
import json
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONTROLS = {"baseline", "unchanged-rebuild", "restored"}
SUITES = ("unit", "ctest", "proposed", "contracts", "synthetic", "status")


def read_run(path, ids):
    records = [json.loads(line) for line in path.read_text().splitlines()]
    result = {entry["id"]: entry for entry in records}
    if set(result) != ids | CONTROLS or len(result) != len(records):
        raise ValueError(f"{path}: incomplete run or duplicate records")
    for suite in SUITES:
        if suite in result["baseline"]:
            expected = result["baseline"][suite]
            if expected["result"] != "passed" or any(
                result[control][suite] != expected for control in CONTROLS
            ):
                raise ValueError(f"{path}: an unchanged control disagrees for {suite}")
    return result


def detected(entry, suites):
    return any(entry[suite]["result"] in {"failed", "signal"} for suite in suites)


def cell(entry, suite):
    if suite not in entry:
        return ""
    test = entry[suite]
    if test["result"] == "failed":
        return ", ".join(test["failed"])
    if test["result"] != "passed":
        return test["result"]
    return ""


def write_fits(run, out_path):
    with out_path.open("w", newline="") as out:
        rows = csv.writer(out, dialect="excel-tab", lineterminator="\n")
        rows.writerow(
            [
                "mutation",
                "case",
                "valid",
                "objective gap",
                "max scaled residual",
                "EDM",
                "reported calls",
                "observed calls",
            ]
        )
        for id_ in ("baseline", "num-no-step-reset", "migrad-loose-goal"):
            xml = ET.parse(run / id_ / "synthetic.xml")
            properties = xml.getroot().findall(".//property")
            if len(properties) != 48:
                raise ValueError(f"{id_}: expected 48 synthetic fit measurements")
            for prop in properties:
                rows.writerow([id_, prop.get("name"), *prop.get("value").split()])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="primary result JSONL")
    parser.add_argument(
        "--replay", type=Path, help="same-compiler re-run for repeatability"
    )
    parser.add_argument(
        "--second-compiler",
        type=Path,
        help="result JSONL from an independent compiler build",
    )
    parser.add_argument(
        "--status-run", type=Path, help="status probe run on all surviving mutants"
    )
    parser.add_argument(
        "--status-replay", type=Path, help="independent replay of the status probe"
    )
    parser.add_argument(
        "--fit-logs",
        type=Path,
        help="directory with the primary run's individual test logs",
    )
    parser.add_argument(
        "--fit-table", type=Path, help="write the fit measurements table here"
    )
    args = parser.parse_args()
    if bool(args.fit_logs) != bool(args.fit_table):
        parser.error("--fit-logs and --fit-table must be provided together")
    if args.status_replay and not args.status_run:
        parser.error("--status-replay requires --status-run")
    manifest = json.loads((HERE / "mutants.json").read_text())
    ids = {mutation["id"] for mutation in manifest}
    result = read_run(args.run, ids)
    suites = tuple(suite for suite in SUITES if suite in result["baseline"])

    if args.replay:
        replay = read_run(args.replay, ids)
        common = {
            suite
            for suite in suites
            if suite in replay["baseline"]
            and result["baseline"][suite]["count"] == replay["baseline"][suite]["count"]
        }
        for id_ in ids:
            for suite in common:
                if result[id_][suite] != replay[id_][suite]:
                    raise ValueError(f"{id_}: replay disagrees for {suite}")
        print(
            f"Identical replay for {len(ids)} mutants over {', '.join(sorted(common))}.",
            file=sys.stderr,
        )

    secondary = read_run(args.second_compiler, ids) if args.second_compiler else None
    secondary_suites = tuple(
        suite for suite in suites if secondary and suite in secondary["baseline"]
    )
    survivors = {id_ for id_ in ids if not detected(result[id_], suites)}
    status = read_run(args.status_run, survivors) if args.status_run else None
    status_names = ["high-EDM status probe"] if status else []
    if args.status_replay:
        repeated_status = read_run(args.status_replay, survivors)
        if any(
            status[id_]["status"] != repeated_status[id_]["status"]
            for id_ in survivors | CONTROLS
        ):
            raise ValueError("the high-EDM status replays disagree")
    counters = Counter()
    output = csv.writer(sys.stdout, dialect="excel-tab", lineterminator="\n")
    output.writerow(
        [
            "mutation",
            "area",
            "compiled code changed",
            *suites,
            *(f"second compiler {suite}" for suite in secondary_suites),
            *status_names,
        ]
    )
    for mutation in manifest:
        id_ = mutation["id"]
        record = result[id_]
        upstream = detected(record, ("unit", "ctest"))
        counters["upstream"] += upstream
        for suite in suites:
            counters[suite] += detected(record, (suite,))
            counters[f"new via {suite}"] += detected(record, (suite,)) and not upstream
        counters["union"] += detected(record, suites)
        counters["unchanged object"] += record.get("object_changed") is False
        cells = [cell(record, suite) for suite in suites]
        if secondary:
            cells.extend(cell(secondary[id_], suite) for suite in secondary_suites)
            counters["second compiler upstream"] += detected(
                secondary[id_], ("unit", "ctest")
            )
            counters["second compiler union"] += detected(
                secondary[id_], secondary_suites
            )
        if status:
            if id_ in survivors:
                counters["new via high-EDM status"] += detected(
                    status[id_], ("status",)
                )
                cells.append(cell(status[id_], "status") or "passed")
            else:
                cells.append("—")
        changed = {True: "yes", False: "no", None: ""}[record.get("object_changed")]
        output.writerow(
            [id_, mutation["category"], changed, *(item or "passed" for item in cells)]
        )
    print(f"{len(ids)} mutants. Detected counts {dict(counters)}", file=sys.stderr)
    if args.fit_logs:
        write_fits(args.fit_logs, args.fit_table)


if __name__ == "__main__":
    main()
