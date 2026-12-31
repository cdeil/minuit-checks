"""Extract numerical test evidence from a standalone and full ROOT replay.

Use from the validation scratch directory. The tool records observations and
never assigns a submission recommendation. Review a failing baseline test or
an unavailable API in the original logs before counting it as evidence.
"""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from full import outcomes


def read(path):
    if path.is_file():
        return path.read_text(errors="replace")
    return ""


def unit(text):
    if not text:
        return None
    ran = re.findall(r"^\[=+\] (\d+) tests? from .+ ran\.", text, re.MULTILINE)
    ok = re.findall(r"^\[ +PASSED +\] (\d+) tests?\.", text, re.MULTILINE)
    if len(ran) != 1 or len(ok) != 1 or ran != ok or "[  FAILED  ]" in text:
        raise ValueError("Incomplete or failed unit tests")
    if "ERROR: AddressSanitizer" in text or "ERROR: LeakSanitizer" in text:
        raise ValueError("Sanitizer failure in test log")
    if int(ran[0]) <= 0:
        raise ValueError("No unit tests")
    return int(ran[0])


def original(root):
    before, link = read(root / "before"), read(root / "link-before")
    if before:
        failed = sorted(
            set(re.findall(r"^\[ +FAILED +\] ([\w./-]+) \(", before, re.MULTILINE))
        )
        if failed:
            return failed
        unit(before)
        return "passes"
    if re.search(r"\berror:|undefined reference|Undefined symbols", link):
        return "build failure"
    return None


def ctests(text):
    if not text:
        return None
    passed = re.findall(
        r"^100% tests passed(?:, 0 tests failed)? out of (\d+)\s*$", text, re.MULTILINE
    )
    if len(passed) != 1 or int(passed[0]) <= 0:
        raise ValueError("Incomplete or failed CTests")
    return int(passed[0])


def leaks(text):
    if not text:
        return None
    matches = re.findall(
        r"SUMMARY: AddressSanitizer: (\d+) byte\(s\) leaked in (\d+) allocation\(s\)",
        text,
    )
    if len(matches) == 1:
        return list(map(int, matches[0]))
    unit(text)
    return [0, 0]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def integrated(root, name):
    report = root / (name + ".xml")
    if not report.is_file():
        return None
    base = outcomes(root / "base.xml")
    new = outcomes(report)
    changes = {
        k: [base.get(k), new.get(k)]
        for k in sorted(base.keys() | new.keys())
        if base.get(k) != new.get(k)
    }
    patch = root / "full-patches" / (name + ".patch")
    if not patch.is_file():
        patch = root / "patches" / (name + ".patch")
    return {
        "patch": digest(patch),
        "counts": dict(Counter(new.values())),
        "changes": changes,
        "failures": sorted(k for k, v in new.items() if v in ("failure", "error")),
    }


def collect(root, name, full_root=None):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        raise ValueError(f"Unknown variant {name!r}")
    log = root / "logs" / name
    release, debug = (
        unit(read(log / f"{configuration}.test"))
        for configuration in ("Release", "Debug")
    )
    if release != debug:
        raise ValueError("Release and Debug counts differ")
    return {
        "name": name,
        "patch": digest(root / "patches" / (name + ".patch")),
        "before": original(log),
        "release": release,
        "debug": debug,
        "ctest": ctests(read(log / "ctest")),
        "leaks": leaks(read(log / "leaks") or read(root / (name + ".leak"))),
        "full": integrated(full_root or root, name),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--full-root", type=Path)
    parser.add_argument("names", nargs="+")
    args = parser.parse_args()
    for variant in args.names:
        print(json.dumps(collect(args.root, variant, args.full_root), sort_keys=True))
