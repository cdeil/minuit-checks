"""gh-15178: least_squares(lm) with an analytic Jacobian ends in a bad valley, without it in the minimum."""
import numpy as np, scipy
from scipy.optimize import least_squares
print(scipy.__version__)
t = np.linspace(0, 10, 30)
y = np.array([2.26078179, 1.96391777, 1.66533995, -0.07954095, 1.0060831, 0.72601824, 0.13634783, 0.72144495, 0.70525769, 0.48501715, 0.76650089, 0.51864698, 0.55396628, 0.57393478, 0.93975919, -0.06165061, 1.29712054, 0.49880005, 0.4397061, 0.47215873, 0.48129919, 0.4407803, 0.58769724, 0.54077544, 0.70404637, -0.45951084, 0.66401282, 0.64295117, 0.53575624, 0.48682764])
res = lambda x: x[0] + x[1]*np.exp(x[2]*t) - y
def jac(x):
    e = np.exp(x[2]*t)
    return np.stack([np.ones_like(t), e, t*x[1]*e], axis=1)
x0 = np.array([1., 1., 0.])
print('singular values of J(x0)', np.linalg.svd(jac(x0))[1])
for name, kw in {'no jac': {}, 'jac': {'jac': jac}, 'jac x_scale=1': {'jac': jac, 'x_scale': 1.}, 'trf jac': {'jac': jac, 'method': 'trf'},
                 'jac, x0 + 1e-9': {'jac': jac, 'x0': x0 + [0, 0, 1e-9]}}.items():
    kw = {'method': 'lm', 'x_scale': 'jac', 'x0': x0} | kw
    r = least_squares(res, **kw)
    print(f'{name:16s} cost {r.cost:.6f} nfev {r.nfev} status {r.status} x {r.x}')
