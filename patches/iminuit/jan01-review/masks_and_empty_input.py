import numpy as np, warnings, sys
from iminuit import Minuit
from iminuit.cost import *
warnings.simplefilter("ignore")
print("-- template small counts minos")
for method in ("da","jsc","asy"):
  for n in ([0,1],[1,2],[0,0,1,0,3]):
    x=np.arange(len(n)+1.)
    for st in (0.5,3.):
      m=Minuit(Template(n,x,[100*np.ones(len(n))],method=method),st).migrad(); 
      try: m.minos(); me=m.merrors[0]; r=(round(me.lower,4),round(me.upper,4),me.is_valid)
      except Exception as e: r=repr(e)[:60]
      print(method,n,st,m.valid,round(m.values[0],4),r,m.nfcn)
print("-- mask alias")
from numba_stats import norm
rng=np.random.default_rng(1)
n,xe=np.histogram(rng.normal(size=1000),bins=20,range=(-3,3))
def cdf(x,mu,s): return norm.cdf(x,mu,s)
for C in ("binned","ext","lsq","unb"):
    if C=="binned": c=BinnedNLL(n,xe,cdf)
    elif C=="ext": c=ExtendedBinnedNLL(n,xe,lambda x,mu,s:1000*cdf(x,mu,s))
    elif C=="lsq": c=LeastSquares(np.arange(20.),n,n**.5+1,lambda x,mu,s: mu+s*x)
    else: c=UnbinnedNLL(rng.normal(size=20),lambda x,mu,s:norm.pdf(x,mu,s))
    ma=np.ones(20,bool); ma[5:8]=False
    c.mask=ma; a=c(0.1,1.1)
    ma[:]=True; ma[2]=False   # user reuses the array for the next cost
    try: b=c(0.1,1.1); s=f"{a:.6f} {b:.6f} same={a==b}"
    except Exception as e: s=repr(e)[:90]
    print(C,s,"ndata",c.ndata,"mask",int(np.sum(c.mask)))
print("-- empty-cost sum")
try:
    c=CostSum(); print(c(), c.npar); 
    try: m=Minuit(c); m.migrad(); print(m.valid)
    except Exception as e: print("Minuit",repr(e)[:100])
except Exception as e: print(repr(e)[:80])
try: print(sum([NormalConstraint("a",1,1)])(1.))
except Exception as e: print(repr(e))
print("-- empty mask")
c=BinnedNLL(n,xe,cdf); c.mask=np.zeros(20,bool)
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always"); print(c(0,1),c.prediction((0,1))[:2],[str(i.message)[:50] for i in w])
s=c+NormalConstraint(("mu","s"),[0,1],[1,1]); m=Minuit(s,mu=.4,s=1.5).migrad(); print(m.valid,list(m.values))
