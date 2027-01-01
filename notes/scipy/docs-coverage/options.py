import inspect, re, importlib
from scipy.optimize import show_options
import scipy; print(scipy.__version__)
from scipy.optimize import _optimize as o, _minimize as m
T = {'Nelder-Mead': m._minimize_neldermead,'Powell':m._minimize_powell,'CG':m._minimize_cg,'BFGS':m._minimize_bfgs,'Newton-CG':m._minimize_newtoncg,
'L-BFGS-B':m._minimize_lbfgsb,'TNC':m._minimize_tnc,'COBYLA':m._minimize_cobyla,'COBYQA':m._minimize_cobyqa,'SLSQP':m._minimize_slsqp,'trust-constr':m._minimize_trustregion_constr,
'dogleg':m._minimize_dogleg,'trust-ncg':m._minimize_trust_ncg,'trust-krylov':m._minimize_trust_krylov,'trust-exact':m._minimize_trustregion_exact}
S={'brent':m._minimize_scalar_brent,'bounded':m._minimize_scalar_bounded,'golden':m._minimize_scalar_golden}
common={'fun','x0','args','jac','hess','hessp','bounds','constraints','callback','func','brack','x1','x2'}
for solver,t in (('minimize',T),('minimize_scalar',S)):
  for k,f in t.items():
    f=inspect.unwrap(f)
    sig={n:p for n,p in inspect.signature(f).parameters.items()}
    var=[n for n,p in sig.items() if p.kind==p.VAR_KEYWORD]
    acc={n:p.default for n,p in sig.items() if n not in common and n not in var}
    d=show_options(solver,k.lower(),disp=False)
    # parameter names: lines "name : type"
    doc={}
    for l in d.splitlines():
        mm=re.match(r'^(\s*)([\w, ]+?) : (.*)$',l)
        if mm:
            for n in mm.group(2).split(','): doc[n.strip()]=mm.group(3)
    print(f'## {solver} {k}  varkw={var}')
    print('  accepted, not documented:',{n:v for n,v in acc.items() if n not in doc})
    print('  documented, not accepted:',[n for n in doc if n not in sig])
    print('  defaults:',acc)
