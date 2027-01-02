"""root_scalar(newton) without fprime, complex start: which points does f see?"""
import warnings, numpy as np
from scipy.optimize import root_scalar
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always'); pts=[]
    def f(z): pts.append(z); return z**3-1
    r=root_scalar(f,x0=1+1j,method='newton'); print(pts[:6], r.converged, r.root); print({str(x.message) for x in w})
warnings.simplefilter('ignore')
rng=np.random.default_rng(1); n=0; ok=[]
for i in range(200):
    c=rng.normal(size=4)+1j*rng.normal(size=4); x0=complex(*rng.normal(size=2))
    try: r=root_scalar(lambda z:np.polyval(c,z),x0=x0,method='newton'); ok.append(bool(r.converged and abs(np.polyval(c,r.root))<1e-6))
    except Exception: ok.append(False)
print('random complex cubics solved', sum(ok),'of 200')
ok=[]
for i in range(200):
    c=rng.normal(size=4); x0=complex(*rng.normal(size=2))
    try: r=root_scalar(lambda z:np.polyval(c,z),x0=x0,method='newton'); ok.append(bool(r.converged and abs(np.polyval(c,r.root))<1e-6))
    except Exception: ok.append(False)
print('real cubics, complex start', sum(ok),'of 200')
