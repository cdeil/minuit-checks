"""line_search in one thread, unrelated warnings in another: does the line search turn them into errors or lose its filter state."""
import sys, threading, time, warnings
import numpy as np
from scipy.optimize import minimize, rosen, rosen_der
sys.setswitchinterval(1e-5); warnings.simplefilter("ignore"); before = list(warnings.filters); end = time.time()+6; bad = []; n = [0, 0]
def a():
    r = np.random.default_rng(0)
    while time.time() < end: minimize(rosen, r.uniform(-2, 2, 4), jac=rosen_der, method="CG"); n[0] += 1
def b():
    while time.time() < end:
        n[1] += 1
        try: warnings.warn("unrelated", RuntimeWarning)
        except RuntimeWarning: bad.append(1)
T = [threading.Thread(target=f) for f in (a, b)]; [t.start() for t in T]; [t.join() for t in T]
print("fits, warnings", n, "| warnings raised as errors in the other thread", len(bad), "| filters restored", list(warnings.filters) == before)
