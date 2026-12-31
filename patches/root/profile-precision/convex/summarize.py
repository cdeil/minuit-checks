"""Summarize matching replay records, including failed operations and partial contours."""

import argparse
import json
import re
from pathlib import Path

from probe import CONTOUR_LEVEL, VERSIONS


def intervals(rows):
    return {
        (key, name): minos
        for key, row in rows.items()
        for name, minos in row["minos"].items()
    }


def sides(rows):
    return {
        (*key, side): score
        for key, interval in intervals(rows).items()
        for side, score in zip(("lower", "upper"), interval["sides"])
    }


def contours(rows):
    return {
        key: row["contour"] for key, row in rows.items() if row["contour"] is not None
    }


def print_summary(label, rows, base):
    a = intervals(rows)
    b = sides(rows)
    c = contours(rows)
    fb = {key for key, v in b.items() if v["valid"]}
    gb = {key for key, v in b.items() if v["accurate"]}
    fc = {key for key, v in c.items() if v["complete"]}
    gc = {key for key, v in c.items() if v["accurate"]}
    pb, pc = sides(base), contours(base)
    ref_b = {key for key, v in pb.items() if v["valid"]}
    ref_c = {key for key, v in pc.items() if v["complete"]}
    print(
        label,
        len(rows),
        sum(row["parent"]["valid"] for row in rows.values()),
        len(fb),
        len(gb),
        sum(v["valid"] for v in a.values()),
        len(fc),
        len(gc),
        len(fb - ref_b),
        len(ref_b - fb),
        len(fc - ref_c),
        len(ref_c - fc),
    )
    phases = [
        [v["parent"] for v in rows.values()],
        list(a.values()),
        list(c.values()),
    ]
    print(
        "  FCN/grad/nonfinite FCN/nonfinite grad (parent, MINOS, contour)",
        *(
            "/".join(str(sum(v["calls"][i] for v in phase)) for i in range(4))
            for phase in phases
        ),
        "MINOS FCN discrepancies",
        sum(v["reported_fcn"] != v["calls"][0] for v in a.values()),
    )
    print(
        "  Changes to matching outputs",
        sum(rows[k]["parent"] != base[k]["parent"] for k in rows),
        "parents",
        sum(b[k] != pb[k] for k in fb & ref_b),
        "sides",
        sum(c[k]["points"] != pc[k]["points"] for k in fc & ref_c),
        "contours",
    )
    print("  Maximum errors with case keys")
    for metric, candidates in [
        ("MINOS endpoint", [(b[k]["coordinate_error"], k) for k in fb]),
        (
            "MINOS level",
            [
                (abs(b[k]["level"] - 1), k)
                for k in fb
                if b[k]["level"] is not None and not b[k]["exact_limit"]
            ],
        ),
        (
            "complete contour level",
            [
                (abs(v / CONTOUR_LEVEL - 1), k, i)
                for k in fc
                for i, v in enumerate(c[k]["levels"])
                if v is not None
            ],
        ),
        (
            "parent gap",
            [(v["parent"]["gap"], k) for k, v in rows.items() if v["parent"]["valid"]],
        ),
    ]:
        if candidates:
            print("  ", metric, *max(candidates))
    for metric, cases in [
        ("inaccurate new sides", (fb - ref_b) - gb),
        ("lost accurate sides", {k for k in ref_b - fb if pb[k]["accurate"]}),
        ("inaccurate new contours", (fc - ref_c) - gc),
        ("lost accurate contours", {k for k in ref_c - fc if pc[k]["accurate"]}),
    ]:
        if cases:
            print("  ", metric, sorted(cases))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--select", type=re.compile, default=re.compile("/float$"))
    args = parser.parse_args()
    versions = {
        name: json.loads((args.directory / f"{name}.json").read_text())
        for name in VERSIONS
    }
    assert len({v["core_sha256"] for v in versions.values()}) == len(VERSIONS)
    for name in VERSIONS:
        assert versions[name]["variant"] == name
        assert versions[name]["rows"].keys() == versions["base"]["rows"].keys()
    base = versions["base"]["rows"]
    subset = {key: row for key, row in base.items() if args.select.search(key)}
    if not subset:
        raise ValueError("No matching cases")
    print(
        "build cases valid_parents valid_sides accurate_sides valid_intervals complete_contours",
        "accurate_contours gained_sides lost_sides gained_contours lost_contours",
    )
    for name, result in versions.items():
        rows = result["rows"]
        print_summary(name, {key: rows[key] for key in subset}, subset)
        default = [key for key in base if key.endswith("/double")]
        print(
            "  Default-precision records matching baseline",
            f"{sum(rows[key] == base[key] for key in default)}/{len(default)}",
        )


if __name__ == "__main__":
    main()
