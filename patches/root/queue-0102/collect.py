"""One line per build: standalone tests and the integrated ROOT tests compared by name. Run in the scratch directory.

Usage: collect.py FULL_RUN_DIRECTORY NAME...
"""

import re
import sys
from pathlib import Path

from full import outcomes

run = Path(sys.argv[1])
base = outcomes(run / "base.xml")
print(
    "branch\tnew_tests_on_reference\trelease\tasan\tctest\troot_passed\troot_total\tchanged\tnew_tests_in_root"
)
for name in sys.argv[2:]:
    log = Path("logs") / name
    row = [name]
    if (log / "Release.test").exists():
        before = log / "before"
        failed = (
            set(re.findall(r"FAILED +\] (\S+)", before.read_text()))
            if before.exists()
            else set()
        )
        link = (
            (log / "link-before").read_text() if (log / "link-before").exists() else ""
        )
        row.append(
            f"{len(failed)} fail"
            if failed
            else "does not compile"
            if "error:" in link
            else "none fails"
        )
        for t in ("Release", "Debug"):
            text = (log / f"{t}.test").read_text()
            total = re.search(r"\] (\d+) tests? from", text)
            passed = re.search(r"PASSED +\] (\d+)", text)
            row.append(f"{passed[1] if passed else '?'}/{total[1] if total else '?'}")
        m = re.search(
            r"(\d+)% tests passed.* out of (\d+)", (log / "ctest").read_text()
        )
        row.append(f"{m[2]}/{m[2]}" if m and m[1] == "100" else "FAILED")
    else:
        row += ["", "", "", ""]
    xml = run / f"q-{name}.xml"
    if xml.exists():
        new = outcomes(xml)
        changed = [k for k in base.keys() | new.keys() if base.get(k) != new.get(k)]
        row += [sum(v == "run" for v in new.values()), len(new), len(changed)]
        text = (run / f"q-{name}.newtests").read_text()
        row.append(
            f"{len(re.findall(r'^\[       OK \]', text, re.M))} pass, {len(set(re.findall(r'FAILED +\] (\S+)', text)))} fail"
        )
    else:
        row += ["", "", "", ""]
    print(*row, sep="\t")
