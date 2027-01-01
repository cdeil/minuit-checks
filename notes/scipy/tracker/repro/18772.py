"""gh-18772: derivative of a complex-valued function."""
import warnings, numpy as np, scipy
from scipy.optimize import check_grad, approx_fprime
warnings.simplefilter('ignore'); print(scipy.__version__)
try: print('approx_fprime', approx_fprime(np.array([1.]), lambda x: 1j*x))
except Exception as e: print(type(e).__name__, e)
try: print('check_grad', check_grad(lambda x: 1j*x[0], lambda x: np.array([1j]), np.array([1.])))
except Exception as e: print(type(e).__name__, e)
