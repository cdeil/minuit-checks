"""gh-23161: L-BFGS-B with ftol=0 stops early on a flat Rosenbrock function (platform dependent)."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
def f(x):
    return 10*(x[1] - x[0]**2)**2 + (1 - x[0])**2, np.array([-40*x[0]*(x[1] - x[0]**2) - 2*(1 - x[0]), 20*(x[1] - x[0]**2)])
def g(x):
    return 10*(x[1] - x[0]**2)**2 + (1 - x[0])**2, np.array([-20*x[0]*(x[1] - x[0]**2) - 2*(1 - x[0]), 20*(x[1] - x[0]**2)])
for name, fun in (('gradient of the issue (wrong by a factor 2)', g), ('right gradient', f)):
    r = minimize(fun, [-1., 1.], jac=True, method='L-BFGS-B', options={'ftol': 0})
    print(name, r.success, r.x, r.fun, 'nfev', r.nfev, r.message)
rng = np.random.default_rng(1)
bad = [sum(minimize(fun, rng.uniform(-2, 2, 2), jac=True, method='L-BFGS-B', options={'ftol': 0, 'gtol': 1e-5}).fun > 1e-6 for _ in range(500)) for fun in (g, f)]
print('random starts that end above 1e-6, of 500: issue gradient', bad[0], 'right gradient', bad[1])
