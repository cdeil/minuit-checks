"""Line coverage of the C and C++ code after runs with a COV=1 build: coverage.py <build directory>"""
import collections
import glob
import gzip
import json
import os
import subprocess
import sys
import tempfile

build = os.path.abspath(sys.argv[1])
hit = collections.defaultdict(lambda: collections.defaultdict(int))
for gcda in glob.glob(build + "/scipy/optimize/**/*.gcda", recursive=True):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["gcov", "--json-format", gcda], cwd=d, capture_output=True)
        for f in glob.glob(d + "/*.gz"):
            for entry in json.load(gzip.open(f))["files"]:
                name = entry["file"]
                if "scipy/optimize/" in name and ".p/" not in name and name.endswith((".c", ".cpp", ".pyx")):
                    for line in entry["lines"]:
                        hit[name.split("scipy/optimize/")[-1]][(line["line_number"], line.get("function_name"))] += line["count"]
for name, lines in sorted(hit.items()):
    missed = collections.Counter(f for (_, f), c in lines.items() if not c)
    done = sum(c > 0 for c in lines.values())
    print(f"{name:42s} {100 * done / len(lines):5.1f} % of {len(lines):5d}   missed most in", ", ".join(f"{f} {n}" for f, n in missed.most_common(4)))
