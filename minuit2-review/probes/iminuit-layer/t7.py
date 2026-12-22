import warnings; warnings.simplefilter("ignore")
from iminuit import Minuit
# minimal reproducers
f=lambda x,y:(x-1)**2+((y-2)/3)**2+0.3*x*y+5
def rec(x,y):
    if x!=x: rec.n+=1
    return f(x,y)
rec.n=0
m=Minuit(rec,x=1,y=1); m.throw_nan=True
m.simplex(); print(m.valid)
try: m.minos(); print("ok",m.merrors)
except Exception as e: print(type(e).__name__,e)
m=Minuit(f,x=1,y=1); m.precision=1e-6; m.values=[0.88,0.81]; m.hesse(); print("ignored precision nfcn",m.nfcn)
