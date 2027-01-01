# gh-12384: dual_annealing accepts visit in (1, 3] but small values do not work
import warnings, numpy as np, scipy
from scipy.optimize import dual_annealing
print("scipy", scipy.__version__)
def rastrigin(x):
    return float(np.sum(x * x - 10 * np.cos(2 * np.pi * x)) + 10 * x.size)
for visit in (1.0, 1.01, 1.05, 1.1, 1.2, 1.4, 1.7, 2.62, 2.9, 3.0):
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        funs, err = [], None
        for seed in range(10):
            try:
                try:
                    r = dual_annealing(rastrigin, [(-5.12, 5.12)] * 4, visit=visit, rng=seed, no_local_search=True, maxiter=500)
                except TypeError:
                    r = dual_annealing(rastrigin, [(-5.12, 5.12)] * 4, visit=visit, seed=seed, no_local_search=True, maxiter=500)
                funs.append(r.fun)
            except Exception as e:
                err = f"{type(e).__name__}: {e}"
    print(f"visit {visit:<5} median fun {np.median(funs) if funs else None} warnings {sorted({str(x.message)[:45] for x in w})} error {err}")
