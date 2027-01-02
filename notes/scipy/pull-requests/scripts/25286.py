"""gh-25123: LinearConstraint turns warnings of other threads into errors. Invalid input to milp and LinearConstraint before and after."""
import numpy as np, threading, warnings
from scipy.optimize import LinearConstraint, milp, minimize
import time, sys
err, other, n = [], [], [0, 0]; end = time.time()+5; sys.setswitchinterval(1e-5)
def a():
    while time.time() < end:
        n[0] += 1
        try: LinearConstraint([[1.]], [0.], [1.])
        except Exception as e: err.append(repr(e))
def b():
    while time.time() < end:
        n[1] += 1
        try: warnings.warn("unrelated", UserWarning)
        except Exception as e: other.append(repr(e))
warnings.simplefilter("ignore"); T = [threading.Thread(target=t) for t in (a, b)]; [t.start() for t in T]; [t.join() for t in T]
print("calls", n, "errors in the constraint thread", len(err), "| warnings turned into errors in the other thread", len(other), set(other))
warnings.simplefilter("always")
for name, A in (("ragged", [[1, 2], [3]]), ("complex", [[1+1j, 2]]), ("string", [["a", 1]]), ("object", np.array([[1, None]], dtype=object)), ("nan", [[np.nan, 1]])):
    for w, c in (("LinearConstraint", lambda: LinearConstraint(A, 0, 1).A), ("milp", lambda: milp([1, 1], constraints=(A, 0, 1)).message)):
        with warnings.catch_warnings(record=True) as W:
            warnings.simplefilter("always")
            try: o = c()
            except Exception as e: o = type(e).__name__+": "+str(e)[:110]
        print(name, w, "|", str(o)[:130], "| warnings:", [str(x.message)[:60] for x in W])
