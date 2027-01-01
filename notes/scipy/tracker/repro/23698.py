"""gh-23698: COBYLA with a parameter fixed by its bounds plus a constraint."""
import numpy as np, scipy
from scipy.optimize import minimize, LinearConstraint, NonlinearConstraint
print(scipy.__version__)
lc = LinearConstraint(np.ones((1, 3)), 9, 15); nlc = NonlinearConstraint(lambda x: x[2]**2, 9, 15)
nlc2 = NonlinearConstraint(lambda x: x[-1]**2, 9, 15)
for fixed in (0, 2):
    b = [(None, None)]*3; b[fixed] = (-1, -1)
    for name, c in (('linear', lc), ('nonlinear x[2]', nlc), ('nonlinear x[-1]', nlc2)):
        for m in ('COBYLA', 'COBYQA'):
            try:
                r = minimize(lambda x: np.sum(x**2), np.ones(3), method=m, constraints=c, bounds=b)
                print('fixed', fixed, name, m, r.success, r.x.round(3))
            except Exception as e:
                print('fixed', fixed, name, m, type(e).__name__, e)
