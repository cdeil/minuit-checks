"""gh-12584: absolute_sigma=True without sigma."""
import warnings, numpy as np, scipy
from scipy.optimize import curve_fit
print(scipy.__version__)
x = np.linspace(0, 1, 50); y = x + 100*np.sin(50*x)
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    for a in (False, True): print('absolute_sigma', a, np.sqrt(np.diag(curve_fit(lambda x, a, b: a*x + b, x, y, absolute_sigma=a)[1])))
print('warnings', len(w))
