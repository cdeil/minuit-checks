"""Value of the CUTEst versions of the NIST problems at the certified solutions.

The certified values come from the NIST files that are part of FitBenchmarking.
"""

import re

import numpy as np
from testsets import DATA, problems

files = {f.stem.upper(): f for f in (DATA / "fitbenchmarking/examples/benchmark_problems/NIST").glob("*/*.dat")}
for p in problems(["cutest-lsq"], only_ok=False):
    file = files.get(p.name.removesuffix("LS").replace("DANIWOOD", "DANWOOD"))
    if file:
        text = file.read_text()
        x = [float(v.split()[2]) for v in re.findall(r"^\s*b\d+\s*=([^\n]+)", text, re.MULTILINE)]
        rss = float(re.search(r"Residual Sum of Squares:\s*(\S+)", text)[1])
        print(f"{p.name:12s} certified {rss:.10e}  value {p.f(np.array(x)):.10e}")
