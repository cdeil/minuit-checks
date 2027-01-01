"""gh-22544 and gh-20340: which warning comes when the line search hits amax."""
import warnings, scipy
from scipy.optimize._linesearch import scalar_search_wolfe2
print(scipy.__version__)
n = []
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    r = scalar_search_wolfe2(lambda x: (n.append(x), (1000 - x)**1)[1], lambda x: -1., amax=2)
print(r[0], [str(i.message) for i in w], 'evaluated at', n)
