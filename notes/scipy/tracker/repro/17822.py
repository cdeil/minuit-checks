"""gh-17822: the inner zoom loop is fixed to 10 iterations."""
import inspect, warnings, numpy as np, scipy
from scipy.optimize import line_search
warnings.simplefilter('ignore'); print(scipy.__version__)
f = lambda x: (x[0] - 1)**2; g = lambda x: 2*(x - 1); z = np.zeros(1); e = np.ones(1)
print('p=1', line_search(f, g, z, e)[0], 'p=1e5', line_search(f, g, z, 1e5*e)[0], 'p=1e5 maxiter=100', line_search(f, g, z, 1e5*e, maxiter=100)[0]); print(inspect.signature(line_search))
