"""fmin_tnc: which C messages each value of messages and disp prints."""
import os, tempfile, sys, ctypes
import numpy as np
from scipy.optimize import fmin_tnc
def f(x): return (x[0]-1)**4+abs(x[1]-.5)**3, np.array([4*(x[0]-1)**3, 3*(x[1]-.5)**2*np.sign(x[1]-.5)])
libc=ctypes.CDLL(None)
def cap(**k):
    sys.stdout.flush(); old=[os.dup(1),os.dup(2)]; t=tempfile.TemporaryFile()
    os.dup2(t.fileno(),1); os.dup2(t.fileno(),2); fmin_tnc(f,[-3.,1.],bounds=[(-5,.9),(-1,1)],**k); sys.stdout.flush(); libc.fflush(None); os.dup2(old[0],1); os.dup2(old[1],2)
    t.seek(0); s=t.read().decode(); it=sum(l.strip()[:1].isdigit() for l in s.splitlines()); ex='tnc: ' in s
    return len(s.splitlines()), 'iter lines',it, [l for l in s.splitlines() if not l.strip()[:1].isdigit()][:5]
for v in (0,1,2,3,4,5,8,15,-1): print('messages',v,cap(messages=v)); 
for v in (0,1,2,3,4,5,6): print('disp',v,cap(disp=v))
