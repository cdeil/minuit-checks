"""gh-27227: Nelder-Mead with bounds. Start on a bound, near a bound, inside the box; share of wrong results with success."""
import numpy as np, warnings
from scipy.optimize import minimize
warnings.simplefilter("ignore")
def run(kind, n, where, N=300, seed=0):
    r = np.random.default_rng(seed); bad = calls = degenerate = 0
    for i in range(N):
        B = r.normal(size=(n, n)); A = B@B.T+.3*np.eye(n); c = r.uniform(.2, .8, n)*2-1
        if kind == "corner": c = np.where(r.random(n) < .5, 1., c)
        f = lambda x: .5*(x-c)@A@(x-c)
        x0 = {"lower": np.full(n, -1.), "upper": np.full(n, 1.), "near lower": np.full(n, -.99), "inside": r.uniform(-.9, .9, n)}[where]
        first = []
        def g(x):
            if len(first) <= n: first.append(x.copy())
            return f(x)
        R = minimize(g, x0, method="Nelder-Mead", bounds=[(-1, 1)]*n, options=dict(xatol=1e-6, fatol=1e-10, maxfev=20000, maxiter=20000))
        calls += R.nfev; bad += R.success and np.max(abs(R.x-c)) > 1e-3
        degenerate += np.linalg.matrix_rank(np.array(first[1:n+1])-first[0], 1e-12) < n
    return bad, degenerate, calls
for n in (1, 2, 4):
    for w in ("lower", "upper", "near lower", "inside"): print("n", n, "start", w, "of 300: wrong with success, flat first simplex, calls", run("inside", n, w))
S = lambda lo, hi, x0, f: minimize(f, x0, method="Nelder-Mead", bounds=list(zip(lo, hi)))
q = lambda x: np.sum((np.asarray(x)-.3)**2)
for lo, hi, x0 in (([0, 0], [1, 1], [0., 0.]), ([-1], [1], [-1.]), ([-np.inf], [-1], [-1.]), ([1e-6], [1], [1e-6]), ([-1e-3], [5], [-1e-3]), ([-5.], [np.inf], [-5.])):
    R = S(lo, hi, x0, q); print(lo, hi, x0, "->", R.x, "want", np.clip(.3, lo, hi), R.success, R.nfev)
# fit of the issue type: start on the lower bound with a parameter that is negative there
print("minimum on some lower bounds, start on all lower bounds: wrong with success, wrong by more than 0.01 in f, calls")
for n in (2, 3, 5):
    r = np.random.default_rng(n); b = w = c_ = 0
    for i in range(400):
        B = r.normal(size=(n, n)); A = B@B.T+.3*np.eye(n); lo = r.random(n) < .5; lo[0] = True; c = np.where(lo, -1., r.uniform(-.6, .9, n))
        g = np.where(lo, r.uniform(0, 1, n), 0); f = lambda x: .5*(x-c)@A@(x-c)+g@(x-c)
        R = minimize(f, np.full(n, -1.), method="Nelder-Mead", bounds=[(-1, 1)]*n, options=dict(xatol=1e-6, fatol=1e-10, maxfev=20000, maxiter=20000))
        # c is the exact minimum: gradient at c is g >= 0 on the bound coordinates, 0 inside
        b += R.success and np.max(abs(R.x-c)) > 1e-3; w += f(R.x) > .01; c_ += R.nfev
    print("n", n, "of 400", b, w, c_)
h = lambda x: 0.01*(x[0]+1)**2+(x[1]+.75)**2
R = minimize(h, [-1., 0.], method="Nelder-Mead", bounds=[(-1, 1)]*2); print("case of the issue (minimum 0 at [-1, -0.75]):", R.x, R.fun, R.success)
