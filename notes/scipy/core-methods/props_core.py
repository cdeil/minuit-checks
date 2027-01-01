"""Property tests of BFGS, CG, Newton-CG, Nelder-Mead and Powell. Prints a table."""

import warnings
import numpy as np
import scipy
from scipy.optimize import Bounds, minimize, rosen, rosen_der, rosen_hess
warnings.simplefilter('ignore')
GM=['BFGS','CG','Newton-CG']; DF=['Nelder-Mead','Powell']
TIGHT={'BFGS':dict(gtol=1e-8),'CG':dict(gtol=1e-8),'Newton-CG':dict(xtol=1e-10),'Nelder-Mead':dict(xatol=1e-8,fatol=1e-12,maxfev=20000,maxiter=20000),'Powell':dict(xtol=1e-8,ftol=1e-12)}
def quad(n,cond,rng):
    Q,_=np.linalg.qr(rng.normal(size=(n,n))); H=(Q*np.geomspace(1,cond,n))@Q.T
    return (H+H.T)/2, rng.normal(size=n)
def run(m,f,x0,g,h,**kw):
    k=dict(method=m,options=TIGHT[m]); 
    if m in GM:k['jac']=g
    if m=='Newton-CG':k['hess']=h
    k.update(kw); return minimize(f,x0,**k)
class Rec:
    def __init__(s,f): s.f=f; s.X=[]; s.F=[]
    def __call__(s,x): v=s.f(x); s.X.append(x.copy()); s.F.append(v); return v
def problems():
    rng=np.random.default_rng(3)
    for i in range(20):
        n=2+i%4; H,m=quad(n,10.**(i%4),rng)
        yield 'quad',lambda x,H=H,m=m:.5*(x-m)@H@(x-m),lambda x,H=H,m=m:H@(x-m),lambda x,H=H:H,np.zeros(n)
    for i in range(20):
        n=2+i%3; yield 'rosen',rosen,rosen_der,rosen_hess,rng.uniform(-1.5,1.5,n)
out={}
def chk(m,p,ok,info=''): out.setdefault((p,m),[]).append(bool(ok)); 
if __name__=='__main__':
  print(scipy.__version__)
  for m in GM+DF:
    for name,f,g,h,x0 in problems():
        n=len(x0); R=Rec(f); cb=[]
        r=run(m,R,x0,g,h,callback=lambda intermediate_result:cb.append(intermediate_result.fun))
        chk(m,'success',r.success); chk(m,'fun is f(x)',r.fun==f(r.x))
        chk(m,'x is best evaluated point',r.fun<=min(R.F))
        chk(m,'f never rises between iterations',all(np.diff([f(x0)]+cb)<=0))
        if m in GM: chk(m,'jac is gradient at x',np.array_equal(r.jac,g(r.x)))
        pr=np.random.default_rng(n).permutation(n); ip=np.argsort(pr)
        if name=='quad' or m in GM+DF:
            q=run(m,lambda y:f(y[ip]),x0[pr],lambda y:g(y[ip])[pr],lambda y:h(y[ip])[np.ix_(pr,pr)])
            chk(m,'permutation: same nfev within 10 %',abs(q.nfev-r.nfev)<=.1*r.nfev+2); chk(m,'permutation: same minimum',abs(q.fun-r.fun)<1e-7)
        sh=np.full(n,8.); q=run(m,lambda y:f(y-sh),x0+sh,lambda y:g(y-sh),lambda y:h(y-sh))
        chk(m,'shift of x: same nfev within 10 %',abs(q.nfev-r.nfev)<=.1*r.nfev+2)
        q=run(m,lambda y:f(y)+1.,x0,g,h); chk(m,'constant added: same minimum',abs(q.fun-1-r.fun)<1e-7)
        if m in GM:
            o={k:(v*64 if k=='gtol' else v) for k,v in TIGHT[m].items()}
            q=run(m,lambda y:64*f(y),x0,lambda y:64*g(y),lambda y:64*h(y),options=o)
            chk(m,'f and gtol times 64: same nfev within 10 %',abs(q.nfev-r.nfev)<=.1*r.nfev+2)
        if name=='quad':
            if m=='Newton-CG':
                chk(m,'few Newton steps on quadratic (<=8)',r.nit<=8)
    for nm,f,g,h,x0 in [('min',lambda x:x@x,lambda x:2*x,lambda x:2*np.eye(2),[0.,0.]),('flat',lambda x:0.,lambda x:0*x,lambda x:np.zeros((2,2)),[1.,2.])]:
        r=run(m,f,np.array(x0),g,h); chk(m,'start at minimum, flat function: stays, success',r.success and np.allclose(r.x,x0,atol=1e-3))
    fs=lambda x:x[0]**2-x[1]**2+x[1]**4/2; gs=lambda x:np.array([2*x[0],-2*x[1]+2*x[1]**3]); hs=lambda x:np.diag([2,-2+6*x[1]**2])
    r=run(m,fs,np.array([1.,0.]),gs,hs); chk(m,'leaves a saddle',r.fun<-.49)
    r=run(m,lambda x:np.cosh(x[0]-3),np.array([0.]),lambda x:np.sinh(x-3),lambda x:np.cosh(x).reshape(1,1)); chk(m,'dimension 1',abs(r.x[0]-3)<1e-4)
  # exact line search
  from scipy.optimize import _optimize as O
  orig=O._line_search_wolfe12
  for cond in (10,1e3):
    for s in range(30):
      n=6; H,mm=quad(n,cond,np.random.default_rng(s)); f=lambda x:.5*(x-mm)@H@(x-mm); g=lambda x:H@(x-mm)
      def ex(ff,fp,xk,pk,gfk,a,b,**k):
          al=-(gfk@pk)/(pk@H@pk); return al,1,1,ff(xk+al*pk),a,fp(xk+al*pk)
      O._line_search_wolfe12=ex
      for m in ('BFGS','CG'):
        r=minimize(f,np.zeros(n),jac=g,method=m,options=dict(gtol=1e-7,return_all=True)); chk(m,'exact line search: <= n+1 iterations',r.nit<=n+1)
        if m=='BFGS' : chk(m,'exact line search: hess_inv is inverse (1e-4)',np.linalg.norm(r.hess_inv@H-np.eye(n))<1e-4)
      O._line_search_wolfe12=orig
  # minimum inside a box
  for s in range(100):
    r_=np.random.default_rng(s); H,_=quad(3,30,r_); mm=r_.uniform(.2,.8,3); x0=r_.uniform(.1,.9,3)
    for m in DF:
      for sc,l in ((1,'1'),(1e-6,'1e-6')):
        f=lambda x:(x/sc-mm)@H@(x/sc-mm)
        o={} if m=='Powell' else dict(xatol=1e-6*sc,fatol=1e-9,maxfev=9999,maxiter=9999)
        r=minimize(f,x0*sc,method=m,bounds=Bounds(np.zeros(3),np.full(3,sc)),options=o)
        chk(m,f'box around the minimum, parameters of size {l}: no false success',not r.success or r.fun<1e-2)
  props=list(dict.fromkeys(k[0] for k in out)); ms=GM+DF
  print('| Property | '+' | '.join(ms)+' |\n|---|'+'---|'*5)
  for p in props: print(f'| {p} | '+' | '.join('-' if (p,m) not in out else ('holds' if all(out[p,m]) else f'{sum(out[p,m])}/{len(out[p,m])}') for m in ms)+' |')
