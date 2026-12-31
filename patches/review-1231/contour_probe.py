import sys, warnings, numpy as np
from iminuit import Minuit
rng = np.random.default_rng(int(sys.argv[1]))
n=int(sys.argv[2]); raised=0; tiny=0; material=0; ok=0; other=0; maxviol=0
for i in range(n):
    x0 = rng.normal()*10.0**rng.integers(-3,7); y0 = rng.normal()*10.0**rng.integers(-3,4)
    sx = 10.0**rng.uniform(-3,3); sy = 10.0**rng.uniform(-3,3); rho = rng.uniform(-0.9,0.9)
    def make(x0,y0,sx,sy,rho):
        def f(x,y):
            u=(x-x0)/sx; v=(y-y0)/sy
            return (u*u+v*v-2*rho*u*v)/(1-rho*rho)
        return f
    f = make(x0,y0,sx,sy,rho)
    m = Minuit(f, x0+0.3*sx*rng.normal(), y0+0.3*sy*rng.normal())
    lo = x0-sx*rng.uniform(0.2,3); hi = x0+sx*rng.uniform(0.2,3)
    m.limits["x"]=(lo,hi)
    if rng.random()<0.5: m.limits["y"]=(y0-sy*rng.uniform(0.2,3), y0+sy*rng.uniform(0.2,3))
    m.migrad()
    if not m.valid: other+=1; continue
    viol=np.nan
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            raw = m.mncontour("x","y",cl=0.393,size=12)
            lower, upper = np.asarray(m.limits[["x","y"]]).T
            viol = np.max(np.maximum(lower-raw, raw-upper)/np.maximum(np.abs(raw).max(axis=0),1e-300))
            pts = m.mncontour("x","y",cl=0.393,size=12,interpolated=60)
        assert np.all((pts>=lower)&(pts<=upper)), "outside"
        ok+=1
        if viol>0: tiny+=1; maxviol=max(maxviol,viol)
    except RuntimeError as e:
        raised+=1
        if viol>1e-9: material+=1
        else: print("ROUNDING-LEVEL RAISE", viol, x0, lo, hi)
    except Exception as e:
        other+=1; print(type(e).__name__, e)
print(dict(n=n, ok=ok, raised=raised, material=material, ok_with_tiny_violation=tiny, maxviol=maxviol, other=other))
