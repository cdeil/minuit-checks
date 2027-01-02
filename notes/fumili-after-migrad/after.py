"""after.py PART OUT [--procs N] [--every K]: MIGRAD, then FUMILI or a second MIGRAD if the fit is not accurate. One JSON line per fit and method."""

import argparse
import json
import sys
import warnings
from multiprocessing import get_context
from pathlib import Path

import gn
import numpy as np

METHODS = ["M+F", "M+F!", "M+M", "M+M!"]  # "!": the second stage also runs if MIGRAD is not valid
plain_method = gn.minuit_method


def minuit_method(name, case, meter):
    if name not in METHODS:
        return plain_method(name, case, meter)
    m = gn.new_minuit(case, meter, case.x0)
    try:
        m.migrad(ncall=meter.budget)
    except gn.Budget as e:
        return m, False, [{"alg": "M", "limit": True, "valid": False, "calls": meter.n}], f"budget: {e}"
    stages = [gn.stage(m) | {"calls": meter.n}]
    if (m.valid and not m.accurate) or (name.endswith("!") and not m.valid):
        before = meter.n
        second = gn.new_minuit(case, meter, np.array(m.values))
        if np.all(np.isfinite(m.errors)) and np.all(np.array(m.errors) > 0):
            second.errors = np.array(m.errors)
        try:
            second.fumili(ncall=meter.budget) if name[2] == "F" else second.migrad(ncall=meter.budget)
        except gn.Budget:
            stages.append({"alg": name[2], "limit": True, "valid": False, "calls": meter.n - before, "kept": False})
            return m, bool(m.valid), stages, ""
        kept = bool(second.fval < m.fval)
        stages.append(gn.stage(second) | {"calls": meter.n - before, "kept": kept})
        if kept:
            m = second
    return m, bool(m.valid), stages, ""


gn.minuit_method = minuit_method


def work(job):
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    part, args, done = job
    case = (gn.corpus_case if part == "corpus" else gn.collection_case)(*args)
    if case.info["side"]:
        return ""
    start = float(case.value(case.x0))
    return "".join(json.dumps(case.info | {"f0": start} | gn.solve(s, case)) + "\n" for s in METHODS if (case.info["key"], s) not in done)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("part", choices=("corpus", "collections"))
    a.add_argument("out")
    a.add_argument("--procs", type=int, default=1)
    a.add_argument("--every", type=int, default=1)
    a = a.parse_args()
    path, done = Path(a.out), set()
    if path.exists():
        good = []
        for line in path.read_text().splitlines():
            try:
                r = json.loads(line)
                done.add((r["key"], r["method"]))
                good.append(line)
            except ValueError:
                print("dropped a broken line", file=sys.stderr)
        path.write_text("".join(g + "\n" for g in good))
    todo = [(a.part, j, done) for j in gn.jobs(a.part)[:: a.every]]
    with open(path, "a") as out, get_context("spawn").Pool(a.procs, maxtasksperchild=200) as pool:
        for text in pool.imap_unordered(work, todo, chunksize=1):
            out.write(text)
            out.flush()
