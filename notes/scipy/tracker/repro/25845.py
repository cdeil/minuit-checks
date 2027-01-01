# gh-25845: shgo with minhgrd and minimize_every_iter=True (the default) always stops after one iteration
import numpy as np, scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__)
c, d = np.arange(10) + 0.5, np.linspace(0.9, 0.05, 10)
def f(x):
    i = int(np.clip(x[0], 0, 9.999))
    return d[i] + (x[0] - c[i]) ** 2
for minhgrd in (None, 0, 1):
    opt = {"minimize_every_iter": True, "local_iter": 1, "maxiter": 20}
    if minhgrd is not None:
        opt["minhgrd"] = minhgrd
    r = shgo(f, [(0, 10)], n=10, sampling_method="sobol", minimizer_kwargs={"method": "COBYQA"}, options=opt)
    print("minhgrd", minhgrd, "iterations", r.nit, "fun", r.fun, "local minima", len(r.xl))
