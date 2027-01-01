"""gh-9812: line_search_wolfe1 finds no step when amax < 1 although the step 0.49995 is allowed."""
import numpy as np, scipy
from scipy.optimize._linesearch import line_search_wolfe1, line_search_wolfe2
print(scipy.__version__)
f = lambda x: x @ x; df = lambda x: 2*x; x = np.array([4., 5.])
for a in (0.5, 0.999999, 1, 50): print('amax', a, 'wolfe1', line_search_wolfe1(f, df, x, -df(x), amax=a)[0], 'wolfe2', line_search_wolfe2(f, df, x, -df(x), amax=a)[0])
