import numpy as np, sys
from iminuit import Minuit
from lbfgsb_stall import problem, minimum
bad=[];val=0;calls=0
for seed in range(2000):
    f,g,A,c,lo,up,x0=problem(seed,3,quartic=False); low=f(minimum(A,c,lo,up))
    m=Minuit(f,x0); m.limits=list(zip(lo,up)); m.migrad(); val+=m.valid; calls+=m.nfcn
    if m.valid and (m.fval-low)/max(1,abs(low))>1e-3: bad.append((round(m.fval-low,3),seed))
bad.sort(reverse=True); print('valid',val,'false',len(bad),bad[:8],'calls',calls)
