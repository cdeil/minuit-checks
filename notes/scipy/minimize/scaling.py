# finite differences and scaling
import numpy as np, warnings
warnings.simplefilter("ignore")
from scipy.optimize import minimize
from scipy.optimize._numdiff import approx_derivative
try:
    from iminuit import Minuit
except ImportError: Minuit=None
def sec(s): print("\n--",s)
def t(f):
    try: return f()
    except BaseException as e: return f"{type(e).__name__}: {str(e)[:70]}"
# 2-parameter chi2-like: f = .5*((p-t)/(s))^2 correlated, in units s for each parameter
C=np.array([[1,.5],[.5,1]]);Ci=np.linalg.inv(C)
def make(scale,off=0.,noise=0.,mult=1.,cub=.1):
    s=np.asarray(scale,float)
    c=[0]; rng=np.random.default_rng(0)
    def f(p):
        c[0]+=1
        z=np.asarray(p)/s-np.array([3.,5.])
        v=.5*z@Ci@z+cub*np.sum(np.cosh(.5*z)-1)+off
        if noise: v*=1+noise*rng.normal()
        return float(mult*v)
    return f,np.array([3.,5.])*s,s,c
GM="CG BFGS L-BFGS-B TNC SLSQP trust-constr".split(); NG="Nelder-Mead Powell COBYLA COBYQA".split()
def edm(x,t,s): z=(np.asarray(x)-t)/s; return .5*z@Ci@z    # in units of chi2/2: distance to the minimum; 0.5 = one sigma
def table(title,cases):
    sec(title); names=[n for n,_ in cases]; print(f"{'method':22s}"+"".join(f"{n:>24s}" for n in names)); print(" cells: ok? distance-in-sigma nfev")
    meths=[(m,None) for m in NG]+[(m,j) for m in GM for j in (None,"2-point","3-point")]
    if Minuit: meths.append(("migrad",None))
    for m,j in meths:
        row=f"{m+(' '+j if j else ''):22s}"
        for n,(kw,x0u) in cases:
            f,tr,s,c=make(**kw); x0=np.array(x0u)*s
            if m=="migrad":
                mi=Minuit(f,x0); mi.errordef=.5; mi.migrad(); r=None; ok=mi.valid; x=np.array(mi.values)
            else:
                r=t(lambda:minimize(f,x0,method=m,jac=j))
                if isinstance(r,str): row+=f"{r[:22]:>24s}"; continue
                ok=r.success; x=r.x
            d=np.sqrt(2*edm(x,tr,s)); row+=f"{('ok ' if ok else 'FAIL ')+('%.1g'%d)+' '+str(c[0]):>24s}"
        print(row)
x0=[1.,1.]
table("both parameters have scale s, start 2-4 sigma away",[(f"s={s:g}",(dict(scale=[s,s]),x0)) for s in (1e-9,1e-6,1e-3,1,1e3,1e6,1e9)])
table("one parameter scaled",[(f"s=(1,{s:g})",(dict(scale=[1,s]),x0)) for s in (1e-6,1e-3,1e3,1e6)])
table("function multiplied",[(f"mult={s:g}",(dict(scale=[1,1],mult=s),x0)) for s in (1e-10,1e-5,1e5,1e10)])
table("constant offset added",[(f"off={s:g}",(dict(scale=[1,1],off=s),x0)) for s in (1e2,1e4,1e6,1e8)])
table("relative noise",[(f"noise={n:g},off={o:g}",(dict(scale=[1,1],noise=n,off=o),x0)) for n,o in ((1e-14,0),(1e-10,0),(1e-10,1e2),(1e-10,1e4),(1e-7,1e2))])
