"""gh-8065: SLSQP reports success at a maximum."""
import numpy as np, scipy
from scipy.optimize import minimize
print(scipy.__version__)
for m in ('SLSQP', 'BFGS', 'L-BFGS-B'):
    bad = [x0 for x0 in np.linspace(20.41, 20.43, 100) if (r := minimize(lambda x: np.sin(x[0]), x0, method=m)).success and r.fun > 0.9]
    print(m, 'success at the maximum for', len(bad), 'of 100 starts', bad[:3])
