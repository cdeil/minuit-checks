import sys
from iminuit import Minuit
def f(x, y): return 10*(y-2-0.9*(x-1))**2+(x-1)**2
for s in (0,1,2):
    m=Minuit(f,0,0); m.limits["x"]=(0,None); m.strategy=s; m.migrad()
    print(s,m.valid,m.accurate,m.fval,tuple(m.values),tuple(m.errors),'edm',m.fmin.edm,'calls',m.nfcn)
    m.migrad(); print('   second migrad',m.valid,m.fval,tuple(m.values),m.nfcn)
if len(sys.argv)>1:
    m=Minuit(f,0,0); m.limits["x"]=(0,None); m.print_level=3; m.migrad()
