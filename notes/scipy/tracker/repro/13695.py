"""gh-13695: sign error in _zoom when a_lo > a_hi."""
import warnings, numpy as np, scipy
from scipy.optimize import line_search
print(scipy.__version__); warnings.simplefilter('ignore')
phi = lambda x: (1.001 + np.cos(np.pi*(x + 0.01)))**3
der = lambda x: -3*np.pi*np.sin(np.pi*(x + 0.01))*(1.001 + np.cos(np.pi*(x + 0.01)))**2
print('alpha', line_search(lambda x: phi(x[0]), lambda x: np.array([der(x[0])]), np.zeros(1), np.ones(1), c1=1e-8, c2=1e-7)[0], '(a valid step is 0.98760692)')
