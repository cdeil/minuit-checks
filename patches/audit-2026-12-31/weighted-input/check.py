"""Check the per-constructor assertion and the weighted Gaussian fits."""

import math
import os
import signal
import subprocess as sp
from pathlib import Path

cases = ("owned", "owned_range", "owned_options_range", "external_iterator")
controls = (
    "external_arrays",
    "range_arrays",
    "range_iterator_legacy",
    "append_legacy",
    "append_unweighted",
    "external_iterator_2d",
)

lib = os.path.join(os.environ["ROOTSYS"], "lib")
env = dict(os.environ, LD_LIBRARY_PATH=lib, DYLD_LIBRARY_PATH=lib)
for header in ("base", "fixed"):
    for name in cases + controls:
        p = sp.run(
            [f"./constructors-{header}", name],
            env=env,
            check=False,
            text=True,
            capture_output=True,
        )
        if header == "base" and name in cases:
            assert p.returncode == -signal.SIGABRT, (name, p)
            assert "!fWeighted || dim >= 2" in p.stderr, (name, p)
            print(header, name, "original assertion")
        else:
            assert p.returncode == 0, (name, p)
            print(header, name, p.stdout.strip())

reference = Path("release-base.txt").read_bytes()
for variant in ["release-fixed", "debug-fixed"]:
    assert Path(f"{variant}.txt").read_bytes() == reference, variant
rows = [line.split() for line in reference.splitlines()]
assert len(rows) == 1200
max_location = max_error = 0.0
for i, row in enumerate(rows):
    assert [int(v) for v in row[:5]] == [i // 5, i % 5, 1, 1, 0], row
    assert row[2:] == rows[i - i % 5][2:], row
    x, expected, err, theory = map(float, row[7:])
    assert math.isclose(x, expected, abs_tol=1e-5), row
    assert math.isclose(err, theory, rel_tol=1e-4), row
    max_location = max(max_location, abs(x - expected))
    max_error = max(max_error, abs(err / theory - 1))
print(
    "identical rows",
    len(rows),
    "largest location and relative error discrepancies",
    max_location,
    max_error,
)
print(
    "reported calls",
    sum(int(r[5]) for r in rows),
    "density calls",
    sum(int(r[6]) for r in rows),
)
