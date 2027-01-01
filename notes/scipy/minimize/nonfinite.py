# domain and overflow problems without a guard by the user (NaN / inf outside). All start at a valid point.
import numpy as np, warnings, sys; warnings.simplefilter("ignore")
from scipy.optimize import minimize
try: from iminuit import Minuit
except ImportError: Minuit=None
rng=np.random.default_rng(5)
t=rng.exponential(2.,300); X=np.linspace(0,1000,50); n=rng.poisson(np.exp(1+.002*X)); gs=rng.normal(3,.5,200); c=rng.poisson(20,30); ga=rng.gamma(3,2,300)
from math import lgamma
def expo(p): return float(np.sum(np.log(p[0])+t/p[0]))
def gauss(p): return float(np.sum(np.log(p[1])+.5*((gs-p[0])/p[1])**2))
def pois(p): mu=np.exp(p[0]+p[1]*X); return float(np.sum(mu-n*(p[0]+p[1]*X)))
def rate(p): return float(np.sum(p[0]-c*np.log(p[0])))
def gam(p):
    k,th=p
    if k<=0: return float("nan")
    return float(np.sum(-(k-1)*np.log(ga)+ga/th+k*np.log(th))+len(ga)*lgamma(k))
def frac(p): # mixture fraction with log
    return float(-np.sum(np.log(p[0]*np.exp(-.5*(gs-3)**2/.25)/.5+(1-p[0])*.1)))
def guard(f):
    def g(x):
        v=f(x); return v if np.isfinite(v) else np.inf
    return g
P=dict(expo=(expo,[[.5],[1],[5],[20]]),gauss=(gauss,[[0,1],[2,2],[3,5],[10,1]]),poisson_loglin=(pois,[[0,0],[1,0],[2,.001]]),rate=(rate,[[1.],[5],[100],[1000]]),gamma=(gam,[[1,1],[2,5],[10,1]]),fraction=(frac,[[.1],[.5]]))
M="Nelder-Mead Powell CG BFGS L-BFGS-B TNC SLSQP COBYLA COBYQA trust-constr".split()
for inf in (False,True):
  print("outside domain:", "user returns inf" if inf else "NaN as it comes"); tot={}
  for name,(f,xs) in P.items():
    F=guard(f) if inf else f
    best=min(minimize(lambda x,f=f: np.nan_to_num(f(x),nan=np.inf),x0,method="Nelder-Mead",options=dict(xatol=1e-9,fatol=1e-9,maxiter=5000,maxfev=5000)).fun for x0 in xs)
    for m in M+(["migrad"] if Minuit else []):
      for x0 in xs:
        if m=="migrad":
            k=Minuit(F,x0); k.errordef=.5
            try: k.migrad(); ok,fv=k.valid,k.fval
            except Exception: ok,fv=False,np.inf
        else:
            try: r=minimize(F,x0,method=m); ok,fv=r.success,F(r.x)
            except Exception: ok,fv=False,np.inf
        good=fv-best<1e-3    # 0.04 sigma
        s=tot.setdefault(m,[0,0,0,0]); s[0 if good and ok else 1 if good else 2 if ok else 3]+=1
  print(f"{'method':14s} good+ok  good+fail  WRONG+ok  wrong+fail")
  for m,s in tot.items(): print(f"{m:14s} {s[0]:7d} {s[1]:9d} {s[2]:9d} {s[3]:10d}")
