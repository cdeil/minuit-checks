"""Run every fenced Python and C++ example in the portable skill, in fresh processes.

Usage: python skills/check_examples.py [--standalone SCRATCH] --output SCRATCH/skill
The standalone layout is produced by patches/root/validation-1231/check.sh.
"""

import argparse
import re
import shlex
import subprocess as sp
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, required=True)
parser.add_argument("--standalone", type=Path)
opts = parser.parse_args()
out = opts.output.resolve()
out.mkdir(parents=True, exist_ok=True)
root = Path(__file__).parent / "iminuit"
scripts = []
for page in root.rglob("*.md"):
    md = page.read_text()
    for path in re.findall(r"\]\(([^)#]+)\)", md):
        assert (page.parent / path).is_file(), path
    for language, source in re.findall(
        r"^```(python|cpp)\n(.*?)^```", md, re.MULTILINE | re.DOTALL
    ):
        scripts.append((language, source))
assert {lang for lang, _ in scripts} == {"python", "cpp"}
for i, (lang, source) in enumerate(scripts):
    path = out / f"example-{i}.{lang}"
    path.write_text(source)
    if lang == "python":
        sp.run([sys.executable, path], cwd=out, check=True)
    else:
        binary = path.with_suffix("")
        if opts.standalone:
            scratch = opts.standalone.resolve()
            build = scratch / "bin/base"
            flags = [
                "-std=c++17",
                "-DMATHCORE_STANDALONE",
                "-DROOT_Math_VecTypes",
                "-I" + str(build / "inc"),
                "-I" + str(scratch / "base/math/mathcore/inc"),
                "-I" + str(scratch / "base/core/foundation/inc"),
                path,
                build / "lib/libMinuit2.a",
                build / "lib/libMinuit2Math.a",
                "-pthread",
            ]
        else:

            def config(arg):
                return shlex.split(sp.check_output(["root-config", arg], text=True))

            flags = [*config("--cflags"), path, *config("--libs"), "-lMinuit2"]
        sp.run(["c++", *flags, "-o", binary], cwd=out, check=True)
        sp.run([binary], cwd=out, check=True)
print(f"Verified {len(scripts)} examples")
