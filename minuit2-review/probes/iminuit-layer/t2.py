import warnings, numpy as np
warnings.simplefilter("ignore")
from iminuit import Minuit
from iminuit.util import *
def fs(x,y):
    x=np.float32(x); y=np.float32(y)
    return float(np.float32(np.float32(1e3)+(x-np.float32(1))**2+((y-np.float32(2))/np.float32(3))**2+np.float32(0.3)*x*y))
rec=[]
def mk():
    m=Minuit(fs,x=1,y=1); m.precision=1.2e-7; return m
m=mk(); 
print("precision after migrad", m.migrad()._last_state.precision, "want 1.2e-7", m.valid, m.fmin.edm, list(m.values), list(m.errors))
m.hesse(); print("after hesse", m._last_state.precision, m.valid, m.accurate, list(m.errors))
m.errordef=1; print("after errordef=", m._last_state.precision)
m=mk().migrad(); m.minos(); print("minos as is", {k:(v.lower,v.upper,v.is_valid) for k,v in m.merrors.items()}, m.nfcn)
m=mk().migrad(); m._fmin._src.state.precision=1.2e-7; m.minos(); print("minos with prec", {k:(v.lower,v.upper,v.is_valid) for k,v in m.merrors.items()}, m.nfcn)
for p in (False,True):
    m=mk().migrad(); 
    if p: m._fmin._src.state.precision=1.2e-7
    try:
        c=m.mncontour("x","y",size=12); print("contour prec",p,len(c), np.ptp(c,axis=0))
    except Exception as e: print("contour prec",p,type(e).__name__, e)
# scan / hesse seeds
for p in (False,True):
    m=mk(); m.values=[0.88,1.6]
    if p: m._last_state.precision=1.2e-7
    m.scan(ncall=100) if False else m.hesse()
    print("hesse w/o fit, state prec set",p,m.valid,m.accurate,m.fmin.edm,list(m.errors),m.nfcn)
