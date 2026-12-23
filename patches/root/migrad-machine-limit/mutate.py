#!/usr/bin/env python3
"""Mutation check: apply each mutation to a source file of a standalone build, rebuild, run the test filter.

usage: mutate.py <workdir> <gtest filter> <mutations.py>   (GoogleTest is taken from TASK_DIR, as standalone.sh leaves it)
mutations.py defines MUTATIONS = [(description, relative file, old, new), ...]
"""
import os, pathlib, subprocess, sys, runpy, time

work = pathlib.Path(sys.argv[1]).resolve()
flt = sys.argv[2]
muts = runpy.run_path(sys.argv[3])["MUTATIONS"]
here = pathlib.Path(os.environ.get("TASK_DIR", pathlib.Path.home() / "data/root/tasks/machine-limit"))
inc = [f"-I{work}/src/math/minuit2/inc", f"-I{work}/src/math/mathcore/inc", f"-I{work}/src/core/foundation/inc",
       f"-I{here}/gtest/googletest/include"]

def build_and_run():
    r = subprocess.run(["cmake", "--build", str(work / "build"), "--parallel", "8"], capture_output=True, text=True)
    if r.returncode:
        return "BUILD ERROR", r.stdout[-400:] + r.stderr[-400:]
    r = subprocess.run(["c++", "-std=c++17", *os.environ.get("MUT_FLAGS", "-O1").split(), "-w", "-DMATHCORE_STANDALONE", "-DROOT_Math_VecTypes", *inc,
                        str(work / "src/math/minuit2/test/testMinuit2.cxx"),
                        str(work / "build/lib/libMinuit2.a"), str(work / "build/lib/libMinuit2Math.a"),
                        str(here / "gtest-build/lib/libgtest_main.a"), str(here / "gtest-build/lib/libgtest.a"),
                        "-pthread", "-o", str(work / "testMut")], capture_output=True, text=True)
    if r.returncode:
        return "BUILD ERROR", r.stderr[-600:]
    r = subprocess.run([str(work / "testMut"), f"--gtest_filter={flt}", "--gtest_brief=1"], capture_output=True, text=True)
    out = r.stdout + r.stderr
    fails = [l for l in out.splitlines() if "Failure" in l or "FAILED" in l or "Assertion" in l or "ERROR: AddressSanitizer" in l]
    return ("killed" if r.returncode else "SURVIVED"), "; ".join(fails[:2])[:200]

status, info = build_and_run()
print(f"baseline: {'passes' if status == 'SURVIVED' else status} {info if status != 'SURVIVED' else ''}")
killed = 0
for desc, rel, old, new in muts:
    f = work / "src" / rel
    orig = f.read_text()
    n = orig.count(old)
    if n != 1:
        print(f"  ?? {desc}: pattern found {n} times"); continue
    time.sleep(1.2)  # make compares modification times in whole seconds
    f.write_text(orig.replace(old, new))
    try:
        status, info = build_and_run()
    finally:
        time.sleep(1.2)
        f.write_text(orig)
    killed += status == "killed"
    print(f"  {status:9s} {desc}" + (f"   [{info}]" if status != "killed" else ""))
time.sleep(1.2)
subprocess.run(["cmake", "--build", str(work / "build"), "--parallel", "8"], capture_output=True)
print(f"{killed} of {len(muts)} mutations are caught")
