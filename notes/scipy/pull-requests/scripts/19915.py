# shgo logs to the root logger: side effect on the program that calls it
import logging, scipy
from scipy.optimize import shgo
print("scipy", scipy.__version__, "| root handlers before", logging.getLogger().handlers)
shgo(lambda x: x[0] ** 2, [(-1, 2)]); print("after shgo without disp:", logging.getLogger().handlers)
