"""Check the small diagnostic replays and the aggregate comparison."""

import argparse
import json
import re
from pathlib import Path


def pair(directory, study):
    return [
        (directory / f"{study}-{name}.txt").read_text().splitlines()
        for name in ("base", "profile-check-start")
    ]


def fields(line):
    return dict(re.findall(r"([a-zA-Z0-9-]+)=([^ ]+)", line))


def local(directory):
    line, check = pair(directory, "scientific-fit")
    assert len(line) == len(check) == 9
    assert line[:3] == check[:3] and line[5:] == check[5:]
    before, after = pair(directory, "double-well")
    assert len(before) == len(after) == 4
    assert before[0] == after[0] and before[2:] == after[2:]
    for row, count, bad in [(before[1], "32/32", "30"), (after[1], "2/2", "0")]:
        values = fields(row)
        assert values["lower-new-min"] == values["upper-new-min"] == "1"
        assert values["profile-calls"] == count and values["profile-nonfinite"] == bad
        assert float(values["upper-fval"]) < float(fields(before[0])["initial-fval"])
    assert before[1].split("profile-calls=")[0] == after[1].split("profile-calls=")[0]

    before, after = pair(directory, "poisson-fit")
    assert len(before) == len(after) == 10
    assert before[:2] == after[:2] and before[4:] == after[4:]
    for i in [2, 3]:
        base, trial = fields(before[i]), fields(after[i])
        assert base["nonfinite"] == "20" and trial["nonfinite"] == "0"
        assert base["nonpositive"] == trial["nonpositive"] == "0"
        assert int(base["calls"]) - int(base["reported"]) == 15
        assert int(base["calls"]) - int(trial["calls"]) == 20
        assert trial["calls"] == trial["reported"]
    assert fields(before[2])["flags"] == fields(after[2])["flags"] == "01"
    assert fields(before[3])["points"] == fields(after[3])["points"] == "0"
    assert fields(before[2])["endpoints"] == fields(after[2])["endpoints"]
    for i in (5, 8):
        profile, contour = fields(after[i]), fields(after[i + 1])
        assert profile["flags"] == "11" and contour["points"] == "12"
        assert profile["nonfinite"] == contour["nonfinite"] == "0"
        assert all(abs(float(v) - 1) < 0.0001 for v in profile["levels"].split(","))
        assert float(contour["error"]) < 0.0001

    changed = set()
    before, after = pair(directory, "callbacks")
    assert len(before) == len(after) == 24
    for a, b in zip(before, after, strict=True):
        name = b.split()[0]
        if a != b:
            changed.add(name)
            old, new = fields(a), fields(b)
            for key in ["valid", "limit", "maxfcn", "newmin"]:
                assert old[key] == new[key] == "0"
            assert int(old["nonfinite"]) > 0 and new["nonfinite"] == "0"
            assert new["count"] == ("0/0" if name.startswith("inf") else "1/1")
    assert changed == {
        "nan-step-numerical",
        "nan-step-gradient",
        "nan-step-g2-strategy3",
        "inf-value-fixed",
        "inf-fixed-bound-with-free-nuisance",
    }


def panel(directory):
    rows = (directory / "panel.txt").read_text().splitlines()
    assert len(rows) == 22 and rows[-1].startswith("TOTAL ")
    values = json.loads(rows[-1][6:])
    assert values["records"] > 0
    assert values["base valid MIGRAD"] == values["trial valid MIGRAD"]
    for key in (
        "MIGRAD",
        "error_flags",
        "error_states",
        "error_values",
        "contour result",
        "HESSE",
        "POST",
    ):
        assert not values["different " + key], key
    for name in ("MINOS", "contour"):
        assert not values[f"trial nonfinite {name} calls"]
        assert not values[f"trial {name} count mismatch"]
        assert (
            values[f"trial {name.lower()}_calls"]
            <= values[f"base {name.lower()}_calls"]
        )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--panel", action="store_true")
    args = parser.parse_args()
    local(args.directory)
    if args.panel:
        panel(args.directory)
    print("Verified local controls" + (" and paired results" if args.panel else ""))
