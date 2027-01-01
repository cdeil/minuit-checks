# Newton-CG: scan of function scales and problems, calls and distance
import numpy as np, warnings; warnings.simplefilter("ignore")
from scipy.optimize import minimize, rosen, rosen_der, rosen_hess, rosen_hess_prod
rng=np.random.default_rng(0); n=20; X=rng.normal(size=(200,n)); w=rng.normal(size=n); y=(rng.uniform(size=200)<1/(1+np.exp(-X@w)))
def lf(b): z=X@b; return float(np.sum(np.logaddexp(0,z)-y*z)+.5*b@b)
def lg(b): return X.T@(1/(1+np.exp(-X@b))-y)+b
def lh(b): p=1/(1+np.exp(-X@b)); return (X.T*(p*(1-p)))@X+np.eye(n)
P=[("rosen2",rosen,rosen_der,rosen_hess,np.array([-1.2,1])),("rosen10",rosen,rosen_der,rosen_hess,np.full(10,.3)),("logistic20",lf,lg,lh,np.zeros(n))]
for N,f,g,h,x0 in P:
    for s in (1e-12,1e-10,1e-8,1e-4,1,1e4,1e8):
        c=[0,0]
        def F(x): c[0]+=1; return s*f(x)
        r=minimize(F,x0,jac=lambda x:s*g(x),hess=lambda x:s*h(x),method="Newton-CG",options=dict(xtol=1e-8))
        print(f"{N:10s} s={s:.0e} ok={r.success} st={r.status} nit={r.nit} nfev={r.nfev} njev={r.njev} |g|/s={np.max(abs(g(r.x))):.2g}")
