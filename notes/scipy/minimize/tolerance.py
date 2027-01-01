# what does `tol` give: distance from the minimum in sigma, for the same tol, all methods, 3 problems; and which options each method knows
import numpy as np, warnings; warnings.simplefilter("ignore")
from scipy.optimize import minimize
import scipy.optimize as so, inspect
n=5
rng=np.random.default_rng(0); Q=np.linalg.qr(rng.normal(size=(n,n)))[0]; H=Q@np.diag(np.logspace(0,2,n))@Q.T; C=np.linalg.inv(H); t=np.arange(1.,6)
M="Nelder-Mead Powell CG BFGS Newton-CG L-BFGS-B TNC SLSQP COBYLA COBYQA trust-constr trust-ncg".split()
NG={"Nelder-Mead","Powell","COBYLA","COBYQA"}
print(f"{'method':13s}"+"".join(f"{'tol='+str(tl)+' f*'+format(sc,'g'):>20s}" for tl in (None,1e-3,1e-6,1e-9) for sc in (1,1e-4)))
for m in M:
    row=f"{m:13s}"
    for tl in (None,1e-3,1e-6,1e-9):
        for sc in (1,1e-4):
            c=[0]
            def f(x): c[0]+=1; d=x-t; return sc*(.5*d@H@d+.01*np.sum(d**4))
            g=lambda x:sc*(H@(x-t)+.04*(x-t)**3); h=lambda x:sc*(H+np.diag(.12*(x-t)**2))
            kw={} if m in NG else dict(jac=g)
            if m in("Newton-CG","trust-ncg"): kw["hess"]=h
            r=minimize(f,np.zeros(n),method=m,tol=tl,**kw); d=r.x-t
            row+=f"{('ok ' if r.success else 'FAIL ')+format(np.sqrt(d@H@d),'.0e')+' '+str(c[0]):>20s}"
    print(row)
print()
import scipy.optimize._minimize as mm
fs=dict(zip("Nelder-Mead Powell CG BFGS Newton-CG L-BFGS-B TNC SLSQP COBYLA COBYQA trust-constr trust-*".split(),[mm._minimize_neldermead,mm._minimize_powell,mm._minimize_cg,mm._minimize_bfgs,mm._minimize_newtoncg,mm._minimize_lbfgsb,mm._minimize_tnc,mm._minimize_slsqp,mm._minimize_cobyla,mm._minimize_cobyqa,mm._minimize_trustregion_constr,so._trustregion._minimize_trust_region]))
for k,fn in fs.items():
    p=inspect.signature(fn).parameters; print(f"{k:13s}",", ".join(f"{a}={q.default if not isinstance(q.default,float) else format(q.default,'.3g')}" for a,q in p.items() if q.default is not q.empty and a not in("args","jac","hess","hessp","bounds","constraints","callback")))
print("\nresult keys on rosen")
for m in M+["dogleg","trust-krylov","trust-exact"]:
    kw={} if m in NG else dict(jac=so.rosen_der)
    if m in("Newton-CG","trust-ncg","trust-krylov","trust-exact","dogleg"): kw["hess"]=so.rosen_hess
    r=minimize(so.rosen,[1.1,1.2],method=m,**kw); print(f"{m:13s}"," ".join(sorted(r.keys())), "| hess_inv:",type(r.get("hess_inv")).__name__, "| jac:",type(r.get("jac")).__name__)
