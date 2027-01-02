"""Finite-difference step of fsolve/root/leastsq seen from the function calls."""
import numpy as np
from scipy.optimize import root, fsolve, leastsq
E=np.finfo(float).eps
def steps(solve,x0):
    c=[]
    def f(x): c.append(x.copy()); return np.array([x[0]**2-2,x[1]-1+x[0]*0,x[2]+x[0]*.1,x[3]**3-8])
    solve(f,x0); x0=np.asarray(x0); out=np.zeros(len(x0))
    for p in c:
        d=p-x0
        if 0<np.count_nonzero(d)<=2 and np.abs(d).max()<.5:
            for i in np.nonzero(d)[0]:
                if out[i]==0: out[i]=d[i]
    return out
x0=[1.,-100.,0.,1e-3]
for e in (1e-10,1e-4,0.,1e-20,None):
    h=np.sqrt(max(e or 0,E)); doc=np.where(np.array(x0)!=0,h*np.abs(x0),h)
    print('eps',e,'documented',doc)
    for n,s in (('fsolve',lambda f,x:fsolve(f,x,epsfcn=e,maxfev=6)),('hybr',lambda f,x:root(f,x,options=dict(eps=e,maxfev=6))),('leastsq',lambda f,x:leastsq(f,x,epsfcn=e,maxfev=6)),('lm',lambda f,x:root(f,x,method='lm',options=dict(eps=e if e is not None else 0.,maxiter=6)))):
        try: print('   ',n,steps(s,x0))
        except Exception as q: print('   ',n,type(q).__name__,q)
def cnt(method,jac,**o):
    c=[0]
    def f(x): c[0]+=1; return np.array([np.exp(-x[0])+1e-3*np.sin(50*x[1]), np.exp(-x[1])+1])
    r=root(f,[0.,0.],method=method,jac=jac,options=o); return r.nfev,r.message[:90]
print('maxfev default hybr no jac (200*(N+1)=600):'); 
import warnings; warnings.simplefilter('ignore')
def hard(x): hard.c+=1; return np.array([np.cos(hard.c*1.7)+2, np.sin(hard.c)+3.])
for m in ('hybr','lm'):
    hard.c=0
    r=root(hard,[1.,1.],method=m,options={'xtol':0.} if m=='hybr' else {'xtol':0.,'ftol':0.}); print(m,r.nfev,r.message)
