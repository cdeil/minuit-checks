"""root: fun returns another number of values than x0 has; all methods."""
import warnings, numpy as np
from scipy.optimize import root
warnings.simplefilter('ignore')
M=['hybr','lm','broyden1','broyden2','anderson','linearmixing','diagbroyden','excitingmixing','krylov','df-sane']
cases={'1->2':(lambda x:np.ravel(np.array([1,2])*x),1.,{}),
'3->1':(lambda x:np.array([np.sum(x**2)-1]),np.ones(3),{}),
'3->scalar':(lambda x:np.sum(x)-1,np.ones(3),{}),
'2->3':(lambda x:np.r_[x-1,x.sum()],np.zeros(2),{}),
'ok 2->2':(lambda x:x-1,np.zeros(2),{}),
'ok 2d':(lambda x:np.asarray(x)-1,np.zeros((2,2)),{}),
'ok list':(lambda x:[x[0]-1,x[1]-2],[0.,0.],{}),
'ok scalar x0':(lambda x:x-1,0.,{}),
'(2,)->(1,2)':(lambda x:np.array([[x[0]-1,x[1]-2]]),[0.,0.],{}),
'complex':(lambda x:x**2+1,np.array([.5+.5j]),{})}
for c,(f,x0,k) in cases.items():
    for m in M:
        n=[0]
        def g(x): n[0]+=1; return f(x)
        try: r=root(g,x0,method=m,options={'maxiter':60} if m not in('hybr','lm','df-sane') else {}); s=f'ok={r.success} x={np.round(r.x,4).tolist()} calls={n[0]} nfev={r.get("nfev")}'
        except Exception as e: s=f'{type(e).__name__}: {str(e)[:70]}'
        print(f'{c:13s}{m:15s}{s}')
J=lambda x:np.eye(2)
for m in('hybr','lm'):
    for nm,f in(('jacTrue ok',lambda x:(x-1,J(x))),('jacTrue bad',lambda x:(np.r_[x-1,1.],J(x)))):
        try: r=root(f,[0.,0.],jac=True,method=m); print(nm,m,r.x)
        except Exception as e: print(nm,m,type(e).__name__,str(e)[:90])
