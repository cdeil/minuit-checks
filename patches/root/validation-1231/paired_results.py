"""Translate one or more precise.py outputs into a checked, rectangular table."""

import argparse
import ast
import csv
import re
import sys
from pathlib import Path

FIELDS = (
    "changed",
    "lost",
    "added",
    "valid_migrad_changed",
    "MINOS",
    "CONTOUR",
    "HESSE",
    "POST",
    "minos_calls",
    "error_flags",
    "minos_reported",
    "error_values",
    "error_states",
    "contour_reported",
    "contour_calls",
    "coordinates",
    "post_valid_lost",
    "post_valid_added",
)


def unpack(name, detail, total, valid):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError(f"Bad variant name {name!r}")
    record = ast.literal_eval(detail)
    if not isinstance(record, dict) or set(record).difference(FIELDS):
        raise ValueError(f"Unexpected fields in {name}")
    counts = {key: record.get(key, 0) for key in FIELDS}
    if not 0 <= valid <= total or total <= 0:
        raise ValueError("Invalid reference counts")
    if any(type(n) is not int or not 0 <= n <= total for n in counts.values()):
        raise ValueError(f"Invalid event count for {name}")
    if any(n > counts["changed"] for n in counts.values()):
        raise ValueError(f"More changed fields than rows for {name}")
    lost, added = counts["lost"], counts["added"]
    if lost > valid or added > total - valid or (lost + added) > counts["changed"]:
        raise ValueError(f"Inconsistent validity counts for {name}")
    if any(counts[key] > valid - lost for key in FIELDS[4:]):
        raise ValueError(f"Too many follow-up rows for {name}")
    if counts["post_valid_lost"] + counts["post_valid_added"] > counts["POST"]:
        raise ValueError(f"Inconsistent HESSE validity counts for {name}")
    return counts


def parse(lines):
    first, *contents = lines
    base, n, v = first.split()
    total, valid = int(n), int(v)
    names = set()
    for line in contents:
        name, detail = line.split(maxsplit=1)
        if name in names or name == base:
            raise ValueError(f"Repeated variant {name}")
        names.add(name)
        yield {
            "base": base,
            "variant": name,
            "runs": total,
            "valid": valid,
            **unpack(name, detail, total, valid),
        }
    if not names:
        raise ValueError("Missing comparisons")


def table(records, out):
    writer = csv.DictWriter(
        out,
        fieldnames=("platform", "base", "variant", "runs", "valid", *FIELDS),
        delimiter="\t",
        lineterminator="\n",
    )
    writer.writeheader()
    seen = set()
    for row in sorted(records, key=lambda item: (item["variant"], item["platform"])):
        key = (row["platform"], row["base"], row["variant"])
        if key in seen:
            raise ValueError(f"Repeated comparison {key}")
        seen.add(key)
        writer.writerow(row)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "logs", nargs="+", help="platform=filename, one per output of precise.py"
    )
    args = parser.parse_args()
    records = []
    for item in args.logs:
        platform, path = item.split("=", 1)
        lines = Path(path).read_text().splitlines()
        records.extend({"platform": platform, **row} for row in parse(lines))
    table(records, sys.stdout)


if __name__ == "__main__":
    main()
