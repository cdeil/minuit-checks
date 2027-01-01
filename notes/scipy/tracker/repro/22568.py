"""gh-22568: curve_fit with trf drops small singular values of the unscaled Jacobian, so the covariance of badly scaled parameters is wrong."""
import numpy as np, scipy
from scipy.optimize import curve_fit
print(scipy.__version__)
rng = np.random.default_rng(1); x = np.linspace(0, 1, 50); y = 2 + 3*x + rng.normal(0, .1, 50)
A = np.stack([np.ones(50), x], axis=1)
for scale in (1, 1e10, 1e14, 1e16):
    f = lambda x, a, b: a + b*x/scale
    true = np.sqrt(np.diag(np.linalg.inv(A.T @ A)))*.1*[1, scale]
    for m in ('lm', 'trf', 'dogbox'):
        p, c = curve_fit(f, x, y, p0=[1., scale], sigma=np.full(50, .1), absolute_sigma=True, method=m, **({} if m == 'lm' else {'x_scale': [1., scale]}))
        print(f'scale {scale:.0e} {m:6s} error / right error', np.sqrt(np.diag(c))/true)
