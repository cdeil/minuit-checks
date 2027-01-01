"""gh-23944: BFGS with float32 x0 and an exact float32 gradient."""
import warnings, numpy as np, scipy
from scipy.optimize import minimize, rosen, rosen_der
print(scipy.__version__)
f = lambda x: np.float32((1 - x[0])**2 + 100*(x[1] - x[0]**2)**2)
g = lambda x: np.array([400*x[0]**3 - 400*x[0]*x[1] + 2*x[0] - 2, 200*(x[1] - x[0]**2)], dtype=np.float32)
for x0 in ([3., 21210.], [10., 10.], [-1.2, 1.]):
    for dt in (np.float32, np.float64):
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always')
            r = minimize(f if dt is np.float32 else rosen, np.array(x0, dtype=dt), jac=g if dt is np.float32 else rosen_der, method='BFGS', options={'gtol': 1e-3, 'maxiter': 100000})
        print(x0, dt.__name__, r.success, r.x, 'fun', r.fun, 'nit', r.nit, sorted({str(i.message)[:50] for i in w}))
r = minimize(rosen, np.array([10., 10.], np.float32), method='BFGS'); print('no gradient', r.success, r.x, r.nit)
