"""Independent problems in several threads at once, and the same result as alone."""
# arguments: first seed, number of seeds, threads, and solvers to leave out.
# ThreadSanitizer stops at the longjmp of a raising callback, so leave out zeros there.
import sys
import sysconfig
import threading
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

import fuzz

warnings.simplefilter("ignore")
np.seterr(all="ignore")
names = [n for n in fuzz.BY_NAME if n not in ["cobyla", "cobyqa", "linprog"] + sys.argv[4:]]


def one(job):
    name, seed = job
    try:
        res, F = fuzz.BY_NAME[name](np.random.default_rng([sum(map(ord, name)), seed]))
        return fuzz.touch(res)
    except Exception as e:
        return type(e).__name__


first, count, workers = (int(a) for a in sys.argv[1:4])
jobs = [(n, s) for s in range(first, first + count) for n in names]
with ThreadPoolExecutor(workers, initializer=np.seterr, initargs=()) as pool:
    together = list(pool.map(one, jobs))
alone = [one(j) for j in jobs]
bad = [j for j, a, b in zip(jobs, alone, together) if a != b]
print("free-threaded" if sysconfig.get_config_var("Py_GIL_DISABLED") else "with GIL", "gil on:", getattr(sys, "_is_gil_enabled", lambda: True)(),
      len(jobs), "jobs in", workers, "threads,", len(bad), "differ from the serial run", bad[:12])
