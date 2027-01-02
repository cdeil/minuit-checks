import math,warnings
from scipy.optimize import root_scalar
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    for f,x in ((lambda z:math.cos(z)-z,(1,1.5,2)),(lambda z:math.cos(z)-z,(0,1,2)),(lambda z:math.exp(z)+z*z-.5,(0,1,2))):
        try: r=root_scalar(f,x0=x[0],x1=x[1],x2=x[2],method='muller'); print(r.root,r.converged)
        except Exception as e: print(type(e).__name__,e)
print({str(x.message)[:80] for x in w})
