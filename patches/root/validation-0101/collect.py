"""Print the rows of tests.tsv for one platform. Run in the scratch directory, with validation-1231 in PYTHONPATH."""

import sys
from pathlib import Path

from evidence import collect

COLUMNS = (
    "variant",
    "platform",
    "reference_result",
    "release",
    "asan",
    "ctests",
    "linux_leak_bytes",
    "linux_leak_allocations",
    "linux_matrix_control",
    "root_tests",
    "root_failures",
    "root_outcome_changes",
)


def failing_on_reference(name):
    """New tests that fail with the unchanged sources of the full build."""
    tests = {
        line.split()[1]: line.split()[2] == "rc=1"
        for line in Path("../full.log").read_text().splitlines()
        if line.startswith("tests-only ") and "ran=1" in line
    }
    added = [
        "{}.{}".format(*line[6:].rstrip(")").split(", "))
        for line in Path(f"patches/{name}.patch").read_text().splitlines()
        if line.startswith("+TEST(")
    ]
    if name == "merged-all":
        return f"{sum(tests[t] for t in added)} of {len(added)}"
    return ",".join(t for t in added if tests[t]) or "needs-assertions"


platform = sys.argv[1]
print(*COLUMNS, sep="\t")
for name in ["base", *sys.argv[2:]]:
    r = collect(Path("."), name)
    leaks = r["leaks"] if platform.startswith("linux") else None
    control = "-"
    path = Path(f"leak-control/{name}.test")
    if path.is_file():
        text = path.read_text()
        control = (
            text.split("PASSED  ] ")[1].split()[0] if "FAILED" not in text else "failed"
        )
    full = r["full"]
    print(
        name,
        platform,
        "-" if name == "base" else failing_on_reference(name),
        *("-" if r[k] is None else r[k] for k in ("release", "debug", "ctest")),
        *(leaks or ["-", "-"]),
        control,
        sum(full["counts"].values()),
        len(full["failures"]),
        len(full["changes"]),
        sep="\t",
    )
