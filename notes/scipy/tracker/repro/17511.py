"""newton_krylov on a linear system with a Hilbert matrix: step lengths below the documented minimum 1e-2."""
import io, re, contextlib
import numpy as np, scipy
from scipy.linalg import hilbert
from scipy.optimize import newton_krylov, NoConvergence, _nonlin
print("scipy", scipy.__version__)
def steps(seed, line_search="armijo", maxiter=5):
    b = np.random.RandomState(seed).random_sample(10)
    A = hilbert(10)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            newton_krylov(lambda x: A @ x - b, b, f_tol=1e-5, verbose=True, maxiter=maxiter, line_search=line_search)
        except (NoConvergence, ValueError):
            pass
    return [(float(a), float(s)) for a, s in re.findall(r"\|F\(x\)\| = (\S+); step (\S+)", out.getvalue())]
print("seed 66 (|F|, step):", steps(66))
small = [min(s for _, s in steps(seed)) for seed in range(100)]
print("100 seeds: runs with a step below 1e-2:", sum(s < 1e-2 for s in small), "smallest", min(small))
