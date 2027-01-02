"""Armijo step below amin in the nonlinear solvers: effect of the accepted step on success, calls and |F|."""
import warnings, numpy as np, sys
from scipy.optimize import root, newton_krylov, _nonlin as nl
from scipy.linalg import hilbert
warnings.simplefilter('ignore'); np.seterr(all='ignore')
steps=[]; o=nl._nonlin_line_search
def ls(func,x,Fx,dx,*a,**k):
    r=o(func,x,Fx,dx,*a,**k); steps.append((r[0], r[3]/nl.norm(Fx))); return r
nl._nonlin_line_search=ls
def rosen(x): return np.array([10*(x[1]-x[0]**2),1-x[0]])
def powell(x): return np.array([1e4*x[0]*x[1]-1,np.exp(-x[0])+np.exp(-x[1])-1.0001])
def helical(x):
    t=np.arctan2(x[1],x[0])/(2*np.pi); return np.array([10*(x[2]-10*t),10*(np.hypot(x[0],x[1])-1),x[2]])
def trig(x): n=len(x); return n-np.sum(np.cos(x))+np.arange(1,n+1)*(1-np.cos(x))-np.sin(x)
def broyd(x): y=np.r_[0,x,0]; return (3-2*x)*x-y[:-2]-2*y[2:]+1
def bvp(x): n=len(x);h=1/(n+1);t=h*np.arange(1,n+1);y=np.r_[0,x,0]; return 2*x-y[:-2]-y[2:]+h*h*(x+t+1)**3/2
P={'rosen':(rosen,[-1.2,1]),'powell':(powell,[0,1]),'helical':(helical,[-1,0,0.1]),'trig':(trig,np.full(8,1/8)),'broyd':(broyd,-np.ones(20)),'bvp':(bvp,np.linspace(.1,-.1,15))}
tot={}
for m in ('broyden1','broyden2','anderson','diagbroyden','krylov'):
    c=[0,0,0]; steps.clear()
    for n,(f,x0) in P.items():
        for s in range(10):
            x=np.asarray(x0,float)+ (0 if s==0 else .3*np.random.default_rng(s).normal(size=len(x0)))
            try:
                r=root(f,x,method=m,options=dict(maxiter=300)); c[0]+=r.success and np.abs(f(r.x)).max()<1e-4; c[1]+=r.nfev if r.success else 0
            except Exception: c[2]+=1
    a=np.array(steps); print(f'{m:12s} solved {c[0]:3d}/60 calls(solved) {c[1]:6d} errors {c[2]} steps {len(a)} below 1e-2: {(a[:,0]<1e-2).sum()} |F| grew: {(a[:,1]>1).sum()}')
steps.clear(); n=10;A=hilbert(n); fin=[]
for s in range(100):
    b=np.random.RandomState(s).random(n)
    try: x=newton_krylov(lambda x:A@x-b,b,f_tol=1e-5,maxiter=30); fin.append(0)
    except nl.NoConvergence as e: fin.append(np.abs(A@e.args[0]-b).max())
    except Exception: fin.append(9)
a=np.array(steps); print('hilbert newton_krylov, 100 starts: solved',sum(v==0 for v in fin),'median |F| after 30:',np.median(fin),'steps',len(a),'below 1e-2:',(a[:,0]<1e-2).sum(),'grew',(a[:,1]>1).sum())
