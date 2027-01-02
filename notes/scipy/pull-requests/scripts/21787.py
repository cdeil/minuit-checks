"""BFGS: inverse Hessian update with products of matrices (main) against symv/syr/syr2 (pull request)."""
import time, warnings, sys, numpy as np
from scipy.optimize import minimize, rosen, rosen_der
warnings.simplefilter('ignore')
T=time.process_time
rng=np.random.default_rng(0)
def quad(n,cond):
    Q=np.linalg.qr(np.random.default_rng(n).normal(size=(n,n)))[0]; A=Q@np.diag(np.geomspace(1,cond,n))@Q.T; A=(A+A.T)/2
    return (lambda x:.5*x@A@x),(lambda x:A@x),A
print('problem, success, nit, nfev, |g|, cpu ms, asymmetry of hess_inv, error of hess_inv')
for n,c in((5,1e2),(5,1e8),(20,1e4),(20,1e8),(100,1e4)):
    f,g,A=quad(n,c); x=np.ones(n); t=T(); r=minimize(f,x,jac=g,method='BFGS',options=dict(gtol=1e-8)); t=T()-t
    print(f'quad n={n} cond={c:.0e}',r.success,r.nit,r.nfev,f'{abs(r.jac).max():.1e} {t*1e3:.1f} {abs(r.hess_inv-r.hess_inv.T).max():.0e} {np.linalg.norm(r.hess_inv@A-np.eye(n)):.2e} min eig {np.linalg.eigvalsh(r.hess_inv).min():.1e}')
ok=nf=0
for s in range(200):
    n=[2,5,10,20][s%4]; x=np.random.default_rng(s).normal(size=n); r=minimize(rosen,x,jac=rosen_der,method='BFGS',options=dict(gtol=1e-8)); ok+=r.success; nf+=r.nfev
print('rosen 200 starts gtol 1e-8: success',ok,'nfev',nf)
ok=nf=0
for s in range(100):
    n=[2,5,10,20][s%4]; x=np.random.default_rng(s).normal(size=n); r=minimize(rosen,x,method='BFGS'); ok+=r.success; nf+=r.nfev
print('rosen 100 starts numerical gradient: success',ok,'nfev',nf)
for n in (2,10,50,200,1000):
    x=np.full(n,1.3); best=9e9
    for _ in range(7 if n<1000 else 3):
        t=T(); r=minimize(rosen,x,jac=rosen_der,method='BFGS',options=dict(maxiter=50)); best=min(best,(T()-t)/r.nit)
    print(f'n={n} cpu per iteration {best*1e6:.0f} us (nit {r.nit})')
for o in 'CF':
    H=np.array(np.eye(3)*.5,order=o); H0=H.copy(); minimize(rosen,np.zeros(3),jac=rosen_der,method='BFGS',options=dict(hess_inv0=H)); print('hess_inv0 order',o,'changed:',not np.array_equal(H,H0))
x=np.zeros(3,np.float32); r=minimize(lambda x:((x-1)**4).sum(),x,jac=lambda x:4*(x-1)**3,method='BFGS'); print('f32',r.success,r.x,r.hess_inv.dtype)
