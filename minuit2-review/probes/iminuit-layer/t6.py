import warnings, numpy as np
warnings.simplefilter("ignore")
from iminuit import Minuit
def info(m,t):
    f=m.fmin; print("  ",t,"valid",m.valid,"src.valid",f._src.is_valid,"edm",f.edm,"goal",f.edm_goal,"above",f.is_above_max_edm,"limit",f.has_reached_call_limit,"hesse_failed",f.hesse_failed,"state edm",m._last_state.edm,"alg",f.algorithm)
for off in (0,1e3):
    f=lambda x,y: x**2+y**2+x*y+off
    m=Minuit(f,x=1,y=1).simplex(); info(m,"simplex"); print("     true edm",m.fval-off,list(m.values)); m.hesse(); info(m,"hesse")
    m.values=list(m.values); m.hesse(); info(m,"hesse from External")
    m=Minuit(f,x=1,y=1); m.limits=(-3,3); m.scan(ncall=100); info(m,"scan"); m.hesse(); info(m,"hesse")
# precision with simplex/migrad retry
print("minos after simplex with one parameter"); m=Minuit(lambda x:(x-1)**2,x=0).simplex().minos(); print(m.merrors[0].is_valid,m.merrors[0].lower,m.merrors[0].upper)
