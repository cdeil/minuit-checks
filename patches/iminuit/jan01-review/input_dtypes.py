import numpy as np, warnings, sys
if "nonumba" in sys.argv: sys.modules["numba"]=None
from iminuit import Minuit
import iminuit.cost as ic
from iminuit.cost import *
from scipy.stats import norm
rng=np.random.default_rng(1)
n,xe=np.histogram(rng.normal(size=1000),bins=20,range=(-3,3))
print("numba", hasattr(ic,"_chi2_nb"))
def t(label,f):
    try:
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter("always"); r=f()
        print(label,r,[str(i.message)[:60] for i in w])
    except Exception as e: print(label,"ERR",type(e).__name__,str(e).splitlines()[0][:80])
def fit(c,*s,**k):
    m=Minuit(c,*s,**k); m.limits[1]=(0.01,None); m.migrad(); return m.valid,[round(v,5) for v in m.values],m.nfcn
def model(x,mu,s): return norm.cdf(x,mu,s)
def native(x,mu,s): return norm.cdf(x.astype(float),mu,s)
for dt in (">f8",">f4",">i4",">i8","f2","f4","i2","u1","g"):
    nn=np.minimum(n,250).astype(dt)
    for name,mod in (("asis",model),("native",native)):
        t(f"BinnedNLL n {dt} {name}",lambda: fit(BinnedNLL(nn,xe,mod),0.1,1.1))
    t(f"Extended n {dt}",lambda: fit(ExtendedBinnedNLL(nn,xe,lambda x,mu,s:1000*native(x,mu,s)),0.1,1.1))
    t(f"BinnedNLL weighted {dt}",lambda: fit(BinnedNLL(np.column_stack([nn,nn]),xe,native),0.1,1.1))
    t(f"BinnedNLL mask {dt}",lambda: (lambda c:(setattr(c,'mask',np.arange(20)<15),fit(c,0.1,1.1)))(BinnedNLL(nn,xe,native))[1])
    y=(np.arange(20)*0.5+1).astype(dt); ye=np.ones(20,dt); x=np.arange(20).astype(dt)
    for loss in ("linear","soft_l1"):
        t(f"LSQ {dt} {loss}",lambda: fit(LeastSquares(x,y,ye,lambda x,a,b:a+b*x.astype(float),loss=loss),0.1,1.1))
    t(f"Template {dt}",lambda: fit(Template(nn,xe,[np.diff(norm.cdf(xe))*1e4,np.ones(20)],method="da"),500,100))
    t(f"Unbinned {dt}",lambda: fit(UnbinnedNLL(rng.normal(size=100).astype(dt) if dt not in("u1","i2",">i4",">i8") else np.arange(5).astype(dt),lambda x,mu,s:norm.pdf(x,mu,s)),0.1,1.1))
    t(f"poisson_chi2 {dt}",lambda: float(poisson_chi2(nn,np.full(20,50.))))
    t(f"chi2 {dt}",lambda: float(chi2(y,ye,np.full(20,5.))))
