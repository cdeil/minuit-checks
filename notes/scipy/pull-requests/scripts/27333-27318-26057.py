# dual_annealing: restart bookkeeping, maxfun, callbacks, unchanged ordinary results
import warnings, numpy as np, scipy
from scipy.optimize import dual_annealing as da, rosen
warnings.simplefilter("ignore"); print("scipy", scipy.__version__)
rast = lambda x: float(np.sum(x * x - 10 * np.cos(2 * np.pi * x)) + 10 * x.size)
for name, kw in (("default", {}), ("maxiter 3000 (restarts)", {"maxiter": 3000}), ("no local", {"no_local_search": True}), ("no local, restarts", {"no_local_search": True, "maxiter": 3000})):
    out = []; lost = 0; n = 0
    for s in range(10):
        v = []
        def f(x): v.append(rast(x)); return v[-1]
        r = da(f, [(-5.12, 5.12)] * 3, rng=s, **kw); out.append(r.fun); lost += r.fun > min(v); n += len(v); assert r.nfev == len(v)
    print(f"{name:26s} sum of results {np.sum(out).hex()} calls {n} result worse than best call: {lost} of 10")
# small maxfun with local search and without
for nl in (True, False):
    print("no_local_search", nl, [(m, da(rosen, [(-2, 2)] * 2, rng=0, maxfun=m, no_local_search=nl).nfev) for m in (1, 2, 3, 10, 100)])
r = da(rosen, [(-2, 2)] * 2, rng=0, maxfun=1); print("maxfun 1:", r.success, r.status, r.message, r.nit, r.fun)
for m in (0,):
    try: r = da(rosen, [(-2, 2)] * 2, rng=0, maxfun=m); print("maxfun", m, r.nfev, r.success, r.message)
    except Exception as e: print("maxfun", m, type(e).__name__, e)
# callback values must fall
up = 0; first = None; miss = 0
for s in range(200):
    ev = []; v = []
    def f(x): v.append(float(x[0] ** 2)); return v[-1]
    r = da(f, [(-1, 1)], rng=s, maxiter=10, restart_temp_ratio=.9, no_local_search=True, callback=lambda x, e, c: ev.append(float(e)) and None)
    bad = any(b > a for a, b in zip(ev, ev[1:])); up += bad; miss += min(v) < min(ev + [v[0]])
    if bad and first is None: first = (s, ev)
print("callback reports a worse value after a better one:", up, "of 200 seeds; first", first, "| best call not reported", miss)
# NaN / inf at the start, then restart into NaN
g = lambda x: np.nan if x[0] < 0 else float(x[0] ** 2)
print("half NaN", [(round(float(r.fun), 12), r.nfev) for r in (da(g, [(-1, 1)], rng=s, x0=[-.5], maxiter=200, restart_temp_ratio=.5) for s in range(3))])
