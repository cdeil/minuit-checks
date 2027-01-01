# gh-13813: list of usability points for shgo; the ones that can be measured
import numpy as np, scipy
from scipy.optimize import shgo, rosen
print("scipy", scipy.__version__)
b = [(-2, 2)] * 2
def count(x):
    count.n += 1
    return rosen(x)
for m in ("sobol", "halton", "simplicial"):
    for n, it in ((64, 1), (64, 2), (64, 3), (128, 2)):
        count.n = 0
        try:
            r = shgo(count, b, n=n, iters=it, sampling_method=m)
        except ValueError as e:
            print(m, e); break
        print(f"{m:10s} n {n:3d} iters {it}: nit {r.nit}, sampling calls {count.n - r.nlfev} (reported {r.nfev - r.nlfev}), local calls {r.nlfev}")
for opt in ({"maxfev": 100}, {"maxev": 100}, {"maxfev": 100, "maxev": 100}):
    r = shgo(rosen, b, n=64, sampling_method="sobol", options=opt)
    print("options", opt, "nfev", r.nfev, "nit", r.nit, "message", r.message)
calls = []
r = shgo(rosen, b, n=64, iters=3, sampling_method="sobol", callback=lambda x: calls.append(rosen(x)))
best = np.minimum.accumulate(calls)
print("callback calls with iters=3:", len(calls), "; calls with a value worse than an earlier one:", int(np.sum(calls > best)))
