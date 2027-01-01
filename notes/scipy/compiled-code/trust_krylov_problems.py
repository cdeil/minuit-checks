# how often does trust-krylov solve ordinary problems
import numpy as np, scipy, warnings, sys
from scipy.optimize import minimize
warnings.simplefilter('ignore')
def huber(r,n):
    c=r.normal(size=n)*10; d=1.
    f=lambda x: np.where(abs(x-c)<d,.5*(x-c)**2,d*(abs(x-c)-.5*d)).sum()
    return f,lambda x:np.clip(x-c,-d,d),lambda x:np.diag((abs(x-c)<d)*1.),np.zeros(n)
def saddle(r,n):
    f=lambda x: x[0]*x[1]+.25*(x**4).sum(); 
    def g(x): v=x**3; v=v.copy(); v[0]+=x[1]; v[1]+=x[0]; return v
    def h(x): H=np.diag(3*x**2); H[0,1]+=1; H[1,0]+=1; return H
    return f,g,h,np.eye(n)[0]*0+np.r_[0.,1e-9+0*r.normal(),np.zeros(n-2)]*1e9*(0.5)
def rosen(r,n):
    from scipy.optimize import rosen,rosen_der,rosen_hess
    return rosen,rosen_der,rosen_hess,r.normal(size=n)
def quartic(r,n):
    c=r.normal(size=n); return lambda x:((x-c)**4).sum(),lambda x:4*(x-c)**3,lambda x:np.diag(12*(x-c)**2),np.zeros(n)
def illq(r,n):
    U=np.linalg.qr(r.normal(size=(n,n)))[0]; H=(U*10.**r.uniform(-4,4,n))@U.T; H=(H+H.T)/2; b=H@r.normal(size=n)
    return lambda x:.5*x@H@x-b@x+np.sqrt(1+x@x),lambda x:H@x-b+x/np.sqrt(1+x@x),lambda x:H+np.eye(n)/np.sqrt(1+x@x)-np.outer(x,x)/(1+x@x)**1.5,np.zeros(n)
print(scipy.__version__)
for p,dims in ((huber,(1,2,5,20)),(saddle,(2,3,6)),(rosen,(2,5,10)),(quartic,(1,3,10)),(illq,(5,20,40))):
    out=[]
    for m in ('trust-krylov','trust-ncg','trust-exact'):
        ok=N=ev=0
        for n in dims:
            for s in range(25):
                f,g,h,x0=p(np.random.default_rng(s),n)
                try: r=minimize(f,x0,jac=g,hess=h,method=m,options=dict(maxiter=1000,gtol=1e-5)); good=r.success; ev+=r.nfev
                except Exception as e: good=False
                ok+=good; N+=1
        out.append(f'{m} {ok}/{N} ({ev/N:.1f} calls)')
    print(f'{p.__name__:8s}','  '.join(out))
