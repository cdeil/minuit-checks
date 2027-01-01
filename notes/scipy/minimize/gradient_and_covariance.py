import numpy as np, warnings; warnings.simplefilter("ignore")
from scipy.optimize import minimize
from scipy.optimize._numdiff import approx_derivative
try: from iminuit import Minuit
except ImportError: Minuit=None
# A: gradient error. f = (x/s-3)^2/2 * ... at x = s: exact derivative known. off = constant added
print("relative gradient error at z=1, f=cosh(z-3)+off, x=z*s"); print(f"{'case':26s} {'abs 1.5e-8':>11s} {'2-point':>9s} {'3-point':>9s} {'rel 2p*':>9s} {'rel 3p*':>9s}  (*finite_diff_rel_step set)")
for s in (1e-9,1e-6,1e-3,1,1e3,1e6):
  for off in (0,1e4):
    f=lambda x:np.cosh(x[0]/s-3)+off; x=np.array([s]); g=np.sinh(-2)/s
    e=lambda **k: abs(float(approx_derivative(f,x,**k)[0])/g-1)
    print(f"s={s:<8g} off={off:<8g}    {e(method='2-point',abs_step=1.49e-8):11.1e} {e(method='2-point'):9.1e} {e(method='3-point'):9.1e} {e(method='2-point',rel_step=1.49e-8):9.1e} {e(method='3-point',rel_step=6e-6):9.1e}")
# B: hess_inv as covariance. Poisson-ish fits / random correlated problems of n parameters
print("\nhess_inv against true inverse Hessian, standard errors: median and worst |ratio-1|, 40 random problems; nll-like, n parameters, errors between 1e-2 and 1")
def prob(rng,n):
    Q=np.linalg.qr(rng.normal(size=(n,n)))[0]; A=Q@np.diag(np.logspace(0,2,n) if n>1 else [1.])@Q.T; d=10**rng.uniform(-1,0,n); H=A/np.outer(d,d)*.1; t=rng.normal(size=n)
    c=rng.normal(size=(3,n))/d*.3
    f=lambda x:.5*(x-t)@H@(x-t)+np.sum((c@(x-t))**4)*.02
    g=lambda x:H@(x-t)+.08*((c@(x-t))**3)@c
    return f,g,np.linalg.inv(H),t
for n in (2,5,10,30):
  R={}
  for k in range(40):
    rng=np.random.default_rng(k); f,g,C,t=prob(rng,n); x0=t+np.sqrt(np.diag(C))*rng.normal(size=n)*3
    def rec(name,V,x,ok): 
        R.setdefault(name,[]).append((np.max(np.abs(np.sqrt(np.abs(np.diag(V))/np.diag(C))-1)),np.max(abs((x-t)/np.sqrt(np.diag(C)))),ok))
    for nm,kw in (("BFGS grad",dict(method="BFGS",jac=g)),("BFGS no grad",dict(method="BFGS")),("L-BFGS-B grad",dict(method="L-BFGS-B",jac=g)),("L-BFGS-B grad maxcor=100",dict(method="L-BFGS-B",jac=g,options=dict(maxcor=100)))):
        r=minimize(f,x0,**kw); V=r.hess_inv.todense() if "L-" in nm else r.hess_inv; rec(nm,V,r.x,r.success)
    if Minuit:
        for nm,gr in(("MIGRAD",None),("MIGRAD grad",g)):
            m=Minuit(f,x0,grad=gr); m.errordef=.5; m.migrad(); rec(nm,np.array(m.covariance),np.array(m.values),m.valid)
            m.hesse(); rec(nm+"+HESSE",np.array(m.covariance),np.array(m.values),m.valid)
  for k,v in R.items(): v=np.array(v,float); print(f"n={n:3d} {k:26s} error ratio-1: median {np.median(v[:,0]):.2g} worst {v[:,0].max():.2g} | distance to min (sigma) worst {v[:,1].max():.1g} | success {int(v[:,2].sum())}/40")
