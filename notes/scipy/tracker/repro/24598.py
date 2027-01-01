"""gh-24598: the last COBYLA callback does not get the final point."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
for m in (4, 5, 1000):
    xs = []
    r = minimize(lambda x: x @ x, [2., 2.], method='COBYLA', callback=lambda xk: xs.append(xk.copy()), options={'maxiter': m})
    print('maxiter', m, 'callbacks', len(xs), 'last', xs[-1] if xs else None, 'result', r.x)
