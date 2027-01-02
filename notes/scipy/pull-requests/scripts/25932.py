"""isotonic_regression: empty input and its shapes."""
import numpy as np
from scipy.optimize import isotonic_regression as ir
for n,y,w in (('[]',[],None),('[] w=[]',[],[]),('(0,3)',np.empty((0,3)),None),('(3,0)',np.empty((3,0)),None),('(2,2)',np.ones((2,2)),None),('[] w=[1]',[],[1.]),('one',[2.],None)):
    for inc in (True,False):
        try: r=ir(y,weights=w,increasing=inc); print(n,inc,r.x.shape,r.weights,r.blocks,r.blocks.dtype)
        except Exception as e: print(n,inc,type(e).__name__,str(e)[:80])
