from typing import TYPE_CHECKING
import numpy as np
from iminuit import Minuit
from iminuit.cost import UnbinnedNLL
if TYPE_CHECKING:
    from numpy.typing import NDArray
def pdf(x: NDArray, mu: float, sigma: float):
    return np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * np.sqrt(2 * np.pi))
x = np.random.default_rng(1).normal(size=100)
try: print(Minuit(UnbinnedNLL(x, pdf), 0, 1).migrad().valid)
except Exception as e: print(type(e).__name__, e)
