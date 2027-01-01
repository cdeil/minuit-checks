"""gh-12291: stop least_squares when the cost is small: possible with the callback."""
import numpy as np, scipy
from scipy.optimize import least_squares
print(scipy.__version__)
def cb(intermediate_result):
    if intermediate_result.cost < 1e-3: raise StopIteration
f = lambda x: np.asarray(x)**2  # converges slowly
for m in ('trf', 'dogbox', 'lm'):
    try:
        a = least_squares(f, [-1.2, 1.], method=m); b = least_squares(f, [-1.2, 1.], method=m, callback=cb)
        print(m, 'nfev', a.nfev, 'cost %.1e' % a.cost, '| with callback: nfev', b.nfev, 'cost %.1e' % b.cost, 'status', b.status, b.message)
    except Exception as e: print(m, type(e).__name__, e)
