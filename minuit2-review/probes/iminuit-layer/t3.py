import warnings, numpy as np, copy, pickle
warnings.simplefilter("ignore")
from iminuit import Minuit
def g(x,y): return (x-1)**2+((y-2)/3)**2+0.3*x*y+5
def r(x,y): return 100*(y-x**2)**2+(1-x)**2
print("-- copy.copy")
m=Minuit(g,x=1,y=1); m2=copy.copy(m); m2.values["x"]=7; print(list(m.values),list(m2.values)); print("same state",m2._last_state is m._last_state)
m.migrad(); m3=copy.copy(m); m3.values["x"]=7; print("after fit: m",m._last_state[0].value,"m3",m3._last_state[0].value, "m3.values", list(m3.values))
print("-- deepcopy alias"); m=Minuit(g,x=1,y=1); m2=copy.deepcopy(m); print(m2._last_state is m2._init_state, m2.values._minuit is m2)
m2=pickle.loads(pickle.dumps(m));print(m2._last_state is m2._init_state, m2.values._minuit is m2)
print("-- hesse both flags")
m=Minuit(r,x=-3,y=4); m.hesse(ncall=1); f=m.fmin; print("above",f.is_above_max_edm,"limit",f.has_reached_call_limit,"hesse_failed",f.hesse_failed,"src",f._src.has_reached_call_limit, f.nfcn)
print("-- hesse invalid state & precision")
m=Minuit(lambda x,y:x**2,x=1,y=1); m.migrad(); print("state valid",m._last_state.is_valid,m.fmin.hesse_failed)
s=m._fmin._src; s.state.precision=1e-7; print("precision survives?", s.state.precision, s.state.is_valid)
m.hesse(); print(m._last_state.is_valid,m.fmin.hesse_failed); s=m._fmin._src; s.state.precision=1e-7; print("precision survives?", s.state.precision, s.state.is_valid)
print("-- errors view after hesse failed", list(m.errors), m.covariance)
print("-- print level minos cl"); m=Minuit(g,x=1,y=1).migrad(); m.print_level=2; m.minos("x",cl=0.9); m.print_level=0
print("-- tol change"); m=Minuit(g,x=1,y=1).migrad(); m.tol=1e-9; print(m.fmin.edm,m.fmin.edm_goal,m._edm_goal(True),m.valid)
print("-- values set, covariance reuse"); 
m=Minuit(r,x=-1,y=1).migrad(); print(m._last_state.has_covariance); m.values[:]=(-1,1); print("after set value state.has_cov",m._last_state.has_covariance); n=m.nfcn; m.migrad(); print("second fit calls",m.nfcn-n,m.fmin.edm,list(m.values)); 
m=Minuit(r,x=-1,y=1).migrad(); print("fresh fit calls",m.nfcn)
print("-- simplex after migrad merrors"); 
m=Minuit(g,x=1,y=1).migrad(); m.minos(); m.hesse(); print("merrors survive hesse",list(m.merrors))
m.values["x"]=5; print("params merror with changed value",m.params[0])
print("-- numpy sizes"); 
from iminuit._core import FunctionMinimum
m=Minuit(g,x=1,y=1)
try: FunctionMinimum(m._last_state.trafo,[1.],[[1.]],[0.],1.,1.,1.,1,1,True)
except Exception as e: print(type(e).__name__,e)
print("-- failed limits via list"); m=Minuit(g,x=1,y=1); 
try: m.limits=[(0,2),(2,1)]
except ValueError as e: print(e, list(m.limits))
print("-- error after fixing"); m=Minuit(g,x=1,y=1).migrad(); e=list(m.errors); m.fixed["x"]=True; print(e,list(m.errors)); m.migrad(); m.fixed["x"]=False; print(list(m.errors), m._last_state.has_covariance)
m=Minuit(g,x=1,y=1).migrad(); m.fixed["x"]=True; print("state cov nrow",m._last_state.covariance.nrow,m.covariance.shape,m._last_state.covariance[0,0],m.covariance["y","y"])
