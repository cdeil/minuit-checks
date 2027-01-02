"""approx_derivative on many NumPy inputs: write all results (or error texts) to a file for a bitwise comparison."""
import sys, pickle, itertools, warnings, numpy as np
from scipy.optimize._numdiff import approx_derivative
warnings.simplefilter('ignore')
F={'vec':lambda x:np.array([np.sin(x[0])*x[-1],x[0]**2+x[-1],np.exp(.1*x[0])]),'scalar':lambda x:np.sum(x**3)+x[0],'pyfloat':lambda x:float(np.real(np.sum(x**2))),'list':lambda x:[x[0]**2,x[-1]],'int':lambda x:np.array([int(np.real(x[0]))]),'f32':lambda x:(x**2).astype(np.complex64 if np.iscomplexobj(x) else np.float32),'nan':lambda x:x*np.nan,'1x1':lambda x:np.array([x[0]**2])}
X={'f64':np.array([.3,-2.,0.]),'f32':np.array([.3,-2.,0.],dtype=np.float32),'f16':np.array([.3,-2.,0.],dtype=np.float16),'int':np.array([1,2,0]),'n1':np.array([1.5]),'scalar':1.5,'list':[1.,2.],'big':np.array([1e10,-1e-10]),'ld':np.array([.3,1.],dtype=np.longdouble),'bigend':np.array([.3,1.],dtype='>f8'),'noncontig':np.arange(6.)[::2]}
B={'none':(-np.inf,np.inf),'tight':None,'one':(-3,np.inf),'at':'at'}
O=[{},dict(rel_step=1e-4),dict(rel_step=0.),dict(abs_step=1e-3),dict(abs_step=0.),dict(rel_step='vec'),dict(as_linear_operator=True),dict(full_output=True),dict(sparsity=1),dict(f0=1),dict(f0='list')]
out={}
for (fn,f),(xn,x),(bn,b),m,(i,o) in itertools.product(F.items(),X.items(),B.items(),('2-point','3-point','cs'),enumerate(O)):
    o=dict(o); xa=np.atleast_1d(np.asarray(x))
    if b is None: b=(xa.astype(float)-1e-9,xa.astype(float)+1e-9)
    elif isinstance(b,str): b=(xa.astype(float),np.inf)
    if o.get('rel_step')=='vec': o['rel_step']=np.full(len(xa),1e-5)
    seen=[]
    def g(y): seen.append(np.asarray(y).tobytes()); return f(y)
    try:
        if 'f0' in o: o['f0']=f(xa.astype(float)) if o['f0']==1 else np.atleast_1d(f(xa.astype(float))).tolist()
        if 'sparsity' in o: o['sparsity']=np.ones((np.atleast_1d(f(xa.astype(float))).size,len(xa)))
        r=approx_derivative(g,x,method=m,bounds=b,**o)
        if 'full_output' in o: r,d=r; seen.append(str(sorted(d.items())))
        if 'as_linear_operator' in o: r=r.dot(np.linspace(1,2,len(xa)))
        if 'sparsity' in o: r=r.toarray()
        r=(type(r).__name__,np.asarray(r).dtype.str,np.shape(r),np.asarray(r).tobytes())
    except Exception as e: r=type(e).__name__+': '+str(e)[:80]
    out[fn,xn,bn,m,i]=(r,seen)
pickle.dump(out,open(sys.argv[1],'wb')); print(len(out), 'cases', sum(isinstance(v[0],str) for v in out.values()),'errors')
