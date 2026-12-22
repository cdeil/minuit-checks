import warnings, numpy as np
warnings.simplefilter("ignore")
from iminuit import Minuit
nan=[0]
def g(x,y):
    if x!=x or y!=y: nan[0]+=1
    return (x-1)**2+((y-2)/3)**2+0.3*x*y+5
print("== minos/mncontour directly after simplex / scan")
for pre in ("migrad","simplex","scan"):
    def mk():
        m=Minuit(g,x=1,y=1)
        if pre=="scan": m.limits=(-10,10); m.scan(ncall=4000)
        else: getattr(m,pre)()
        return m
    m=mk(); nan[0]=0
    try: m.minos(); print(pre,"valid",m.valid,{k:(round(v.lower,3),round(v.upper,3),v.is_valid) for k,v in m.merrors.items()},"nan calls",nan[0],"cov",m.covariance is not None)
    except Exception as e: print(pre,"minos",type(e).__name__,str(e)[:80])
    m=mk(); nan[0]=0
    try: c=m.mncontour("x","y",size=8); print("   contour",len(c),"nan calls",nan[0], np.ptp(c,axis=0))
    except Exception as e: print("   contour",type(e).__name__,str(e)[:80])
    m2=mk(); m2.hesse(); nan[0]=0
    try:
        m2.minos(); print("   with hesse first",{k:(round(v.lower,3),round(v.upper,3),v.is_valid) for k,v in m2.merrors.items()},"nan",nan[0])
    except Exception as e: print("   with hesse first",type(e).__name__)
print("== hesse after simplex, offsets; exact error 1.155")
for off in (0,1,1e3,1e5,1e6,1e7):
    f=lambda x,y: x**2+y**2+x*y+off
    r=[]
    for pre in ("migrad","simplex",None):
        m=Minuit(f,x=1,y=1)
        if pre: getattr(m,pre)()
        else: m.values=[1e-5,1e-5]
        v=m.valid; m.hesse(); r.append((pre,v,m.valid,m.fmin.hesse_failed,[round(e,3) for e in m.errors]))
    print(off,r)
