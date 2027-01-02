"""trace.py PART OUT [--procs N] [--every K]: MIGRAD as in gn.py, with the states of the last call. One JSON line per fit."""

import argparse
import json
import sys
import warnings
from multiprocessing import get_context
from pathlib import Path

import gn
import numpy as np

plain_stage = gn.stage


def stage(m):
    states = m.fmin._src.__getstate__()[2]
    trace = [[float(s.fval), float(s.edm), int(s.nfcn)] for s in states]
    return plain_stage(m) | {"trace": trace, "goal": float(m.fmin.edm_goal), "errordef": float(m.errordef)}


gn.stage = stage


def work(job):
    warnings.simplefilter("ignore")
    np.seterr(all="ignore")
    part, args, done = job
    case = (gn.corpus_case if part == "corpus" else gn.collection_case)(*args)
    if case.info["key"] in done or case.info["side"]:
        return ""
    return json.dumps(case.info | {"f0": float(case.value(case.x0))} | gn.solve("M", case)) + "\n"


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
                done.add(json.loads(line)["key"])
                good.append(line)
            except ValueError:
                print("dropped a broken line", file=sys.stderr)
        path.write_text("".join(g + "\n" for g in good))
    todo = [(a.part, j, done) for j in gn.jobs(a.part)[:: a.every]]
    with open(path, "a") as out, get_context("spawn").Pool(a.procs, maxtasksperchild=200) as pool:
        for text in pool.imap_unordered(work, todo, chunksize=1):
            out.write(text)
            out.flush()
