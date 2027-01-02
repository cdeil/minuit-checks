# ordinary shgo problems: result and number of calls
import warnings, json, sys, numpy as np, scipy
from scipy.optimize import shgo, rosen
warnings.simplefilter("ignore")
F = {"sphere": (lambda x: float(np.sum((x - .3) ** 2)), (-1, 2), 0), "rosen": (lambda x: float(rosen(x)), (-2, 2), 0),
 "rastrigin": (lambda x: float(10 * len(x) + np.sum((x - .3) ** 2 - 10 * np.cos(2 * np.pi * (x - .3)))), (-3, 4), 0),
 "ackley": (lambda x: float(-20 * np.exp(-.2 * np.sqrt(np.mean((x - .3) ** 2))) - np.exp(np.mean(np.cos(2 * np.pi * (x - .3)))) + 20 + np.e), (-5, 6), 0),
 "styblinski": (lambda x: float(np.sum(x ** 4 - 16 * x ** 2 + 5 * x) / 2), (-5, 5), None), "schwefel": (lambda x: float(418.9829 * len(x) - np.sum(x * np.sin(np.sqrt(np.abs(x))))), (-500, 500), 0)}
out = {}
for k, (f, b, best) in F.items():
    for d in (1, 2, 3, 4, 5):
        if k == "rosen" and d == 1: continue
        for m, n, it in (("simplicial", 100, 1), ("simplicial", None, 3), ("sobol", 64, 1), ("sobol", 64, 2), ("halton", 50, 1)):
            if d == 5 and it == 3: continue
            c = [0]
            def g(x): c[0] += 1; return f(x)
            r = shgo(g, [b] * d, n=n, iters=it, sampling_method=m)
            xb = -39.16616570377142 * d if best is None else best
            out[f"{k} {d} {m} {n} {it}"] = (r.fun, c[0], r.nfev, bool(r.fun - xb < 1e-4), len(r.xl) if "xl" in r else 0)
print("scipy", scipy.__version__, "solved", sum(v[3] for v in out.values()), "of", len(out), "calls", sum(v[1] for v in out.values()), "nfev wrong in", sum(v[1] != v[2] for v in out.values()))
if len(sys.argv) > 1:
    json.dump(out, open(sys.argv[1], "w"))
