import numpy as np, warnings
from iminuit import Minuit
from iminuit.cost import ExtendedUnbinnedNLL
warnings.simplefilter("ignore"); np.seterr(all="ignore")
def model(x,s,b,mu,w,t):
    return s+b, s*np.exp(-.5*((x-mu)/w)**2)/(np.sqrt(2*np.pi)*w)+b*np.exp(-x/t)/(t*(1-np.exp(-10/t)))
for n in (300,3000,30000,300000):
    rng=np.random.default_rng(2); y=rng.exponential(4,3*n); x=np.r_[rng.normal(3,.3,n//5),y[y<10][:n-n//5]]
    c=ExtendedUnbinnedNLL(x,model); L=dict(s=(0,None),b=(0,None),mu=(0,10),w=(.05,3),t=(.5,50))
    r=Minuit(c,s=n/5,b=.8*n,mu=3,w=.3,t=4); 
    for k,v in L.items(): r.limits[k]=v
    r.strategy=2; r.migrad(); r.hesse(); ref=np.array(r.errors)
    for me in ("Nelder-Mead","L-BFGS-B","SLSQP","migrad"):
        m=Minuit(c,s=n/4,b=.7*n,mu=3.2,w=.4,t=3)
        for k,v in L.items(): m.limits[k]=v
        m.migrad() if me=="migrad" else m.scipy(method=me)
        print(f"{n:7d} {me:12s} fval {m.fval:11.1f} valid {m.valid:d} accurate {m.accurate:d} nfcn {m.nfcn:4d} max |error/ref-1| {np.max(np.abs(np.array(m.errors)/ref-1)):.4f}")
