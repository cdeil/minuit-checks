import time, sys, numpy as np
from scipy.optimize._numdiff import approx_derivative
from scipy.optimize import rosen, minimize
T=time.process_time
def best(f,n,r=25):
    b=9e9
    for _ in range(r):
        t=T(); [f() for _ in range(n)]; b=min(b,(T()-t)/n)
    return b*1e6
c=lambda x:x[0]
for n in(1,3,10,100): 
    x=np.ones(n)*3; print(f'cheap n={n}',best(lambda:approx_derivative(c,x,method='2-point'),100)); print(f'bounds n={n}',best(lambda:approx_derivative(c,x,method='2-point',bounds=(0,10)),100))
print('BFGS rosen5',best(lambda:minimize(rosen,np.zeros(5)),2,12)); print('L-BFGS-B rosen5 bounds',best(lambda:minimize(rosen,np.zeros(5),method='L-BFGS-B',bounds=[(-2,2)]*5),3,12))
