"""No issue found: SLSQP and TNC refuse a float32 start vector without a gradient."""
import numpy as np, scipy
from scipy.optimize import minimize, rosen, rosen_der
print(scipy.__version__, np.__version__)
for m in ('SLSQP', 'TNC'):
    for name, jac in (('no jac', None), ('jac', rosen_der), ('float64 jac', lambda x: rosen_der(x).astype(float))):
        try: r = minimize(rosen, np.array([1.3, .7], dtype=np.float32), method=m, jac=jac); print(m, name, r.success, r.x)
        except Exception as e: print(m, name, type(e).__name__, e)
