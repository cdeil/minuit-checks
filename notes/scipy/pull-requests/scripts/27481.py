"""gh-27480: gradients of wrong length, shape, type or memory layout in minimize."""
import numpy as np, warnings, timeit
from scipy.optimize import minimize
warnings.simplefilter("ignore"); c = np.arange(1., 5); f = lambda x: np.sum((x-c)**2)
S = {"scalar": lambda g: g[0], "long": lambda g: np.append(g, 0), "(4,1)": lambda g: g[:, None], "list": list, "None": lambda g: None, "object": lambda g: g.astype(object), "float32": lambda g: g.astype("f4"), "strided": lambda g: np.stack([g, g+9], 1)[:, 0], "readonly": lambda g: (g.setflags(write=False), g)[1], "matrix": lambda g: np.matrix(g), "nan": lambda g: g*np.nan, "short": lambda g: g[:-1]}
for m in ("BFGS", "CG", "L-BFGS-B", "TNC", "SLSQP", "trust-constr"):
    for k, t in S.items():
        try: R = minimize(f, np.zeros(4), jac=lambda x: t(2*(x-c)), method=m); o = f"success {R.success} err {np.max(abs(R.x-c)):.1e}"
        except Exception as e: o = type(e).__name__+": "+str(e)[:100]
        print(m, k, "|", o, flush=True)
R = minimize(lambda x: x**2, 1., jac=lambda x: 2*x, method="L-BFGS-B"); print("n=1 scalar", R.x, R.success)
for m in ("L-BFGS-B", "SLSQP"):
    print("time ms", m, min(timeit.repeat(lambda: minimize(f, np.zeros(4), jac=lambda x: 2*(x-c), method=m), number=300, repeat=5))/300*1e3)
