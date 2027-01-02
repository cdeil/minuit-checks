# warnings of HiGHS while it loads a model: when do they appear, and what do they cost?
import warnings, time, sys, numpy as np, scipy
from scipy.sparse import csc_array, random_array
from scipy.optimize import linprog, milp, LinearConstraint
print("scipy", scipy.__version__)
def w(name, f):
    with warnings.catch_warnings(record=True) as rec:
        warnings.simplefilter("always")
        try: r = f(); s = (r.status, None if r.x is None else np.round(r.x, 6).tolist())
        except Exception as e: s = type(e).__name__, str(e)[:80]
    print(f"{name:38s}", s, [(str(x.message)[:120], x.filename.split("/")[-1]) for x in rec])
z = csc_array((np.array([1.0, 0.0, 0.0]), np.array([0, 0, 1]), np.array([0, 1, 3]))[0:0] or (np.array([1.0, 0.0]), np.array([0, 0]), np.array([0, 1, 2])), shape=(1, 2))
w("dense zero", lambda: linprog([1, 2], A_eq=[[1, 0]], b_eq=[1]))
w("sparse, stored zero, linprog", lambda: linprog([1, 2], A_eq=z, b_eq=[1]))
w("sparse, stored zero, milp", lambda: milp([1, 2], constraints=LinearConstraint(z, 1, 1)))
w("rounding noise 1e-17", lambda: linprog([1, 2], A_eq=[[1, 0.1 + 0.2 - 0.3]], b_eq=[1]))
w("large bound 1e25", lambda: linprog([1, 2], A_eq=[[1, 1]], b_eq=[1], bounds=[(0, 1e25)] * 2))
w("large cost 1e21", lambda: linprog([1, 1e21], A_eq=[[1, 1]], b_eq=[1]))
w("large coefficient 1e14", lambda: linprog([1, 1], A_eq=[[1, 1e14]], b_eq=[1]))
w("large coefficient 1e16", lambda: linprog([1, 1], A_eq=[[1, 1e16]], b_eq=[1]))
w("lower > upper bound, milp", lambda: milp([1, 1], bounds=([2, 0], [1, 1]) and __import__("scipy.optimize").optimize.Bounds([2, 0], [1, 1])))
w("integer with fractional bounds", lambda: milp([1, 1], integrality=1, bounds=__import__("scipy.optimize").optimize.Bounds([.5, .5], [1.5, 2.5])))
w("semi-continuous", lambda: milp([1, -1], integrality=[2, 3], bounds=__import__("scipy.optimize").optimize.Bounds([1, 1], [3, 5])))
w("semi-continuous, no upper", lambda: milp([1, 1], integrality=[2, 3], bounds=__import__("scipy.optimize").optimize.Bounds([1, 1], [np.inf, np.inf])))
from scipy.optimize import quadratic_assignment  # noqa
rng = np.random.default_rng(0)
for size, rep in (((3, 4), 400), ((60, 80), 40), ((400, 500), 5)):
    A = rng.uniform(size=size); b = A.sum(1); c = rng.uniform(size=size[1]) - 0.2
    t = []
    for _ in range(5):
        t0 = time.perf_counter()
        for _ in range(rep): r = linprog(c, A, b, bounds=(0, 1))
        t.append((time.perf_counter() - t0) / rep)
    print("time", size, f"{min(t) * 1e3:.3f} ms", repr(r.fun), r.nit)
