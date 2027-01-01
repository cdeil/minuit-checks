"""Minimal reproducers. Run: uv run --with "scipy==1.18.1" python reproducers.py"""
import warnings

import numpy as np
import scipy
from scipy.optimize import minimize, rosen, rosen_der, rosen_hess
from scipy.optimize._numdiff import approx_derivative

warnings.simplefilter("ignore")
print("scipy", scipy.__version__)


def attempt(call):
    try:
        return call()
    except Exception as e:
        return f"{type(e).__name__}: {str(e)[:80]}"


# 1. L-BFGS-B: success at x=2 with gradient 0.5, the minimum is at 1
r = minimize(lambda x: x[0] - np.log(x[0]) if x[0] > 0 else np.inf, [3.0],
             jac=lambda x: 1 - 1/x, method="L-BFGS-B")
print("1", r.success, r.x, r.jac)

# 2. BFGS: ends at NaN from a valid start, if the function is NaN outside its domain
r = minimize(lambda x: np.sum(x - 3*np.log(x)), [20.0, 30.0], method="BFGS")
print("2", r.success, r.x, r.fun)

# 3. trust-constr: repeats the same step for 1000 iterations
r = minimize(lambda x: x[0] - np.log(x[0]), [3.0], method="trust-constr")
print("3", r.success, r.x, r.nit, r.nfev)

# 4. Newton-CG: success at the start, if the function is multiplied by 1e-8
s = 1e-8
r = minimize(lambda x: s*rosen(x), [-1.2, 1], jac=lambda x: s*rosen_der(x),
             hess=lambda x: s*rosen_hess(x), method="Newton-CG")
print("4", r.success, r.x, r.nit)

# 5. Newton-CG: res.jac is the gradient of the previous point, allvecs has one point
r = minimize(rosen, [-1.2, 1], jac=rosen_der, hess=rosen_hess, method="Newton-CG",
             options={"return_all": True})
print("5", r.jac, rosen_der(r.x), len(r.allvecs), len({tuple(v) for v in r.allvecs}))

# 6. L-BFGS-B: hess_inv does not fulfill H y = s for the last pair after > maxcor updates
xs = [np.full(6, 0.5)]
r = minimize(rosen, xs[0], jac=rosen_der, method="L-BFGS-B", options={"maxcor": 5},
             callback=lambda x: xs.append(x.copy()))
step, y = xs[-2] - xs[-3], rosen_der(xs[-2]) - rosen_der(xs[-3])
print("6 relative error", np.linalg.norm(r.hess_inv @ y - step)/np.linalg.norm(step))

# 7. gradient function that returns the same array each time
buffer = np.zeros(2)


def grad(x):
    buffer[:] = rosen_der(x)
    return buffer


for m in "BFGS", "CG", "trust-constr":
    r = minimize(rosen, [-1.2, 1], jac=grad, method=m)
    print("7", m, r.success, r.x)

# 8. callback that keeps intermediate_result.x
kept = []


def callback(intermediate_result):
    kept.append(intermediate_result.x)


minimize(rosen, [-1.2, 1], jac=rosen_der, method="L-BFGS-B", callback=callback)
print("8", len(kept), len({tuple(v) for v in kept}))

# 9. finite-difference Hessian product for large x, should be 2
H = approx_derivative(lambda p: 2*(p - 3), np.array([1e9, 1e9]), method="2-point",
                      as_linear_operator=True)
print("9", H @ np.ones(2))

# 10. fixed variable and one step per variable; all variables fixed
q = lambda x: np.sum((x - 0.5)**2)
print("10", attempt(lambda: minimize(q, [1., 2.], method="L-BFGS-B",
      bounds=[(0, 3), (2, 2)], options={"eps": np.array([1e-8, 1e-8])}).x))
print("10", attempt(lambda: minimize(q, [1., 2.], bounds=[(1, 1), (2, 2)]).status))

# 11. TNC: start outside the bounds, scale as list
print("11", attempt(lambda: minimize(q, [2., 2.], method="TNC", bounds=[(0, 1)]*2).x))
print("11", attempt(lambda: minimize(q, [2., 2.], method="TNC",
                                     options={"scale": [1., 1.]}).x))
