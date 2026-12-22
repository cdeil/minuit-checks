import warnings, pickle, copy, numpy as np
warnings.simplefilter("ignore")
from iminuit import Minuit
from iminuit._core import MnUserParameterState, FunctionMinimum, MnStrategy
def f(x,y): return (x-1)**2+((y-2)/3)**2+0.3*x*y+5
f.errordef=1
def g(x,y): return (x-1)**2+((y-2)/3)**2+0.3*x*y+5
def T(n,fn):
    print("==",n)
    try: fn()
    except Exception as e: print("  EXC",type(e).__name__,e)
def t():
    m=Minuit(g,x=1,y=1).migrad(); m.minos()
    print(" before", list(m.errors), m.merrors["x"].upper, m.fmin.edm_goal, m._edm_goal(True), m.fmin.errordef)
    m.errordef=4
    print(" after ", list(m.errors), m.merrors["x"].upper, m.params[0].merror, m.fmin.edm_goal, m._edm_goal(True), m.fmin.errordef)
T("errordef change after minos",t)
def t():
    m=Minuit(g,x=1,y=1); m.limits["x"]=(-3,3)
    try: m.limits["x"]=(3,1)
    except ValueError as e: print("  ",e)
    print("  limits now",m.limits["x"])
    m=Minuit(g,x=1,y=1); m.limits["x"]=(-3,3); m.migrad(); c=m.fmin
    try: m.limits["x"]=(3,1)
    except ValueError as e: pass
    print("  after fit:",m.limits["x"], m._fmin_does_not_exist_or_last_state_was_modified())
T("failed limit assignment",t)
def t():
    m=Minuit(g,x=1,y=1).migrad(); print(m.fval,m.valid,m.accurate)
    m.values["x"]=10; print("  stale:",m.fval,m._fcn(list(m.values)) if 0 else g(*m.values),m.valid,m.accurate,m.covariance is not None, m.fmin.is_valid)
    m.fixed[:]=True; m.hesse(); print("  all fixed+hesse:",m.valid,m.covariance is not None, m.merrors)
    m.migrad(); print("  migrad all fixed: edm",m.fmin.edm,"fval",m.fval, "valid",m.valid,"goal",m.fmin.edm_goal, m.covariance, m.fmin.has_covariance)
T("stale",t)
def t():
    for algo in("simplex","scan"):
        m=Minuit(g,x=1,y=1); getattr(m,algo)()
        print(" ",algo,"cov",m.covariance is None,"fmin.has_covariance",m.fmin.has_covariance,"state.has_cov",m._last_state.has_covariance,"valid",m.valid)
        m.errordef=2; print("   after errordef cov None?",m.covariance is None)
T("simplex/scan cov",t)
def t():
    m=Minuit(g,x=1,y=1); m.migrad(); n=m.nfcn
    m.mncontour("x","y",size=10); print("  nfcn",m.nfcn,"fmin.nfcn",m.fmin.nfcn)
    m.minos(); print("  nfcn",m.nfcn,"fmin.nfcn",m.fmin.nfcn)
    m.mnprofile("x"); print("  nfcn",m.nfcn,"fmin.nfcn",m.fmin.nfcn)
T("counters",t)
def t():
    m=Minuit(g,x=1,y=1); m.precision=1e-6
    print("  init state eps",m._last_state.precision); m.migrad(); print("  after migrad",m._last_state.precision, m._fmin._src.state.precision)
    m.hesse(); print("  after hesse",m._last_state.precision)
T("precision",t)
def t():
    m=Minuit(g,x=1,y=1); m.values["x"]=7; m.reset(); print("  reset after value change w/o fit:",list(m.values), [p.value for p in m.init_params])
    m=Minuit(g,x=1,y=1); m.migrad(); m.reset(); m.values["x"]=7; m.migrad(); m.reset(); print("  value set after reset sticks:",list(m.values))
    m=Minuit(g,x=1,y=1); m.migrad(); m.values["x"]=7; m.fixed["y"]=True;  m.reset(); print("  value set after fit:",list(m.values),list(m.fixed))
T("reset",t)
def t():
    calls=[0]
    def h(x,y):
        calls[0]+=1
        if calls[0]>lim[0]: raise KeyboardInterrupt
        return g(x,y)
    lim=[1e9]
    for algo in ("migrad","hesse","minos","scan","simplex"):
        lim[0]=1e9
        m=Minuit(h,x=1,y=1).migrad(); v=list(m.values); 
        if algo in("scan",): m.reset(); m.values=[5,5]
        else: m.values["x"]=3
        calls[0]=0; lim[0]=15; b=list(m.values)
        a=(m.fmin.algorithm if m.fmin else None, m.covariance is not None)
        try: getattr(m,algo)()
        except KeyboardInterrupt: pass
        print("  ",algo,"before",b,a,"after",list(m.values),m.fmin and (m.fmin.algorithm,m.fmin.is_valid,m.fval),m.covariance is not None,m._last_state is m._init_state, m.errordef)
    m=Minuit(h,x=1,y=1)
T("interrupt",t)
def t():
    m=Minuit(g,x=1,y=1).migrad(); s=m._last_state
    m2=pickle.loads(pickle.dumps(m)); print("  same", m2._last_state is m2._fmin._src.state)
    m=Minuit(lambda x: np.nan,x=1).migrad(); m2=copy.deepcopy(m); print("  nan: modified?",m._fmin_does_not_exist_or_last_state_was_modified(),m2._fmin_does_not_exist_or_last_state_was_modified())
T("pickle nan",t)
def t():
    m=Minuit(g,x=1,y=1); m.limits["x"]=(2,2); print("  fixed",m.fixed["x"],m.limits["x"]); m.limits["x"]=None; print("  fixed",m.fixed["x"])
T("low==high",t)
def t():
    m=Minuit(g,x=1,y=1).migrad().minos(); m.fixed["x"]=True; print("  merrors kept",list(m.merrors),"cov[x,x]",m.covariance["x","x"],"ndof/nfit",m.nfit, m.fmin.reduced_chi2)
T("fixed after minos",t)
