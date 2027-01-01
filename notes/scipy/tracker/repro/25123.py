"""gh-25123: LinearConstraint turns warnings of other threads into errors."""
import sys, threading, warnings, numpy as np, scipy
from scipy.optimize import LinearConstraint
print(scipy.__version__, 'context_aware_warnings', getattr(sys.flags, 'context_aware_warnings', None))
sys.setswitchinterval(1e-5); err = []; stop = threading.Event()
def build():
    while not stop.is_set(): LinearConstraint(np.eye(3), lb=0.0, ub=1.0)
def warn():
    for i in range(20000):
        try: warnings.warn('unrelated', UserWarning)
        except UserWarning: err.append(1)
    stop.set()
warnings.simplefilter('ignore')
ts = [threading.Thread(target=t) for t in (build, build, warn)]
[t.start() for t in ts]; [t.join() for t in ts]
print('unrelated warnings raised as errors:', len(err), 'of 20000')
