import warnings, numpy as np
warnings.simplefilter("ignore")
from iminuit import Minuit
f32=np.float32
for off in (1e3,1e4,1e5):
  def fs(x,y):
    x=f32(x); y=f32(y)
    return float(f32(off)+(x-f32(1))**2+((y-f32(2))/f32(3))**2+f32(0.3)*x*y)
  def mk():
    m=Minuit(fs,x=1,y=1); m.precision=1.2e-7; return m
  print("off",off,"exact err 1.1198 3.3594")
  for p in (False,True):
    m=mk(); m.values=[0.88,0.81]
    if p: m._last_state.precision=1.2e-7
    m.hesse(); a=(m.valid,m.accurate,[round(e,3) for e in m.errors],m.nfcn)
    m=mk().migrad(); v=m.valid
    if p: m._fmin._src.state.precision=1.2e-7
    try: m.minos(); b={k:(round(q.lower,3),round(q.upper,3),q.is_valid) for k,q in m.merrors.items()}
    except Exception as e: b=type(e).__name__
    print("  prec kept",p,"hesse",a,"migrad valid",v,"minos",b,m.nfcn)
