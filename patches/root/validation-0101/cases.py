"""Compare the single GoogleTest cases inside the CTest reports. Run next to base.xml.

A CTest entry covers a whole executable, so a failing one can hide a second failure.
CTest shortens long outputs. Cases cut there are missing in the count.
"""

import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET


def cases(path):
    found = {}
    for test in ET.parse(path).iter("testcase"):
        text = test.findtext("system-out") or ""
        for state, name in re.findall(
            r"\[ +(OK|FAILED|SKIPPED) +\] (\S+?)(?:, where .*)? \(\d+ ms\)", text
        ):
            found[test.attrib["name"], name] = state
    return found


if __name__ == "__main__":
    base = cases(Path("base.xml"))
    print("base", len(base), "failed", [k[1] for k, v in base.items() if v == "FAILED"])
    for name in sys.argv[1:]:
        new = cases(Path(name + ".xml"))
        print(
            name,
            len(new),
            "failed",
            [k[1] for k, v in new.items() if v == "FAILED"],
            "changed",
            {k[1]: (base[k], new.get(k)) for k in base if base[k] != new.get(k)},
            "added",
            {k[1]: v for k, v in new.items() if k not in base},
        )
