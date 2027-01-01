"""New in 2.0.0rc1, no issue found: line_search with scalar xk, pk raises TypeError, it worked up to 1.18."""
import scipy
from scipy.optimize import line_search
print(scipy.__version__)
try: print(line_search(lambda x: (x - 1)**2, lambda x: 2*(x - 1), 0., 1.))
except Exception as e: print(type(e).__name__, e)
