import numpy as np, warnings
from iminuit import Minuit
from iminuit.cost import *
from scipy.stats import norm
warnings.simplefilter("ignore")
print("-- masked BinnedNLL gradient in tail: value, analytic grad, numeric grad")
xe=np.linspace(-3,3,13); n=np.arange(1,13)
def cdf(x,mu,s): return norm.cdf(x,mu,s)
def grad(x,mu,s):
    z=(x-mu)/s; p=norm.pdf(z)/s; return np.array([-p,-z*p])
for mu in (0,10,20,25,26,28,29,30,32,35):
    c=BinnedNLL(n,xe,cdf,grad=grad); c.mask=np.arange(12)<8
    h=1e-4; num=[(c(mu+h,1)-c(mu-h,1))/2/h,(c(mu,1+h)-c(mu,1-h))/2/h]
    print(mu,c(mu,1),c.grad(mu,1),np.array(num), "psum",cdf(xe[8],mu,1))
for st in ((0.5,1.),(20,1.),(28,1.),(30.,1.),(33,1.)):
    m=Minuit(BinnedNLL(n,xe,cdf,grad=grad),*st); m.fcn; c=BinnedNLL(np.random.default_rng(1).poisson(1000*np.diff(norm.cdf(xe))),xe,cdf,grad=grad); c.mask=np.arange(12)<8
    m=Minuit(c,*st); m.limits[1]=(.1,10); m.migrad(); print("fit",st,m.valid,[round(v,4) for v in m.values],m.nfcn)
print("-- parameterless")
xe=np.arange(4.)
fix=lambda x:x/3; g0=lambda x:np.empty((0,len(x)))
for C in (BinnedNLL,ExtendedBinnedNLL):
  for w in (0,1):
    d=np.array([1,3,5]); d=np.column_stack([d,d]) if w else d
    c=C(d,xe,fix,grad=g0)
    try: print(C.__name__,w,c(),c.grad())
    except Exception as e: print(C.__name__,w,repr(e)[:80])
for C in (UnbinnedNLL,): 
    c=C(np.ones(3),lambda x:x*0+1,grad=g0); print("unb",c(),c.grad())
try: c=LeastSquares(np.ones(3),np.ones(3),1,lambda x:x,grad=g0); print("lsq",c(),c.grad())
except Exception as e: print("lsq",repr(e)[:80])
print("-- template shapes")
for data,xe_,tpl in (([1,2],[0,1,2],np.arange(6.).reshape(2,3)+1),([1,2],[0,1,2],np.ones((2,1))),([1,2],[0,1,2],np.ones((2,2)))):
    try: c=Template(data,xe_,[tpl]); print(tpl.shape,"accepted",c(3.))
    except Exception as e: print(tpl.shape,repr(e)[:80])
for d in (np.ones((2,3)),np.ones((2,1))):
    for f in (lambda:Template(d,[0,1,2],[[1,2]]),lambda:BinnedNLL(d,[0,1,2],lambda x,a:x)):
        try: f(); print("data",d.shape,"accepted")
        except Exception as e: print("data",d.shape,repr(e)[:80])
print("-- weighted template ranges")
rng=np.random.default_rng(3)
for unit in (1e-155,1e-100,1e-20,1,1e20,1e100,1e155):
  for me in ("da","jsc","asy"):
    w=np.array([4.,9,6,5]); v=np.array([7.,12,5,6]); tp=[[2,1,1,3],[1,3,1,2]]
    c=Template(np.column_stack([unit*w,unit**2*v]),np.arange(5.),tp,method=me)
    try: m=Minuit(c,10*unit,10*unit,grad=True); m.errors=unit; m.migrad(); print(f"{unit:g}",me,m.valid,(np.array(m.values)/unit).round(3),m.nfcn)
    except Exception as e: print(unit,me,repr(e)[:80])
