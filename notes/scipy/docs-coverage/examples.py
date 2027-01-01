import doctest, sys, warnings, re, matplotlib; matplotlib.use('Agg')
warnings.simplefilter('ignore')
import scipy.optimize as so
import numpy as np
names='minimize minimize_scalar OptimizeResult Bounds LinearConstraint NonlinearConstraint least_squares curve_fit leastsq approx_fprime check_grad line_search BFGS SR1 HessianUpdateStrategy fmin fmin_powell fmin_cg fmin_bfgs fmin_ncg fmin_l_bfgs_b fmin_tnc fmin_slsqp fmin_cobyla fminbound brent golden bracket rosen rosen_der rosen_hess rosen_hess_prod LbfgsInvHessProduct lsq_linear nnls'.split()
class R(doctest.DocTestRunner):
    def report_failure(self,out,test,ex,got):
        n=lambda s: re.sub(r'\s+',' ',s.replace('# may vary','')).strip()
        if n(ex.want)!=n(got): out(f'--- {test.name}:{ex.lineno}\n>>> {ex.source}WANT {ex.want}GOT  {got}')
    def report_unexpected_exception(self,out,test,ex,ei): out(f'!!! {test.name} {ex.source} {ei[1]!r}\n')
f=doctest.DocTestFinder(recurse=False); p=doctest.DocTestParser()
fl=doctest.NORMALIZE_WHITESPACE
if len(sys.argv)>1:
    t=p.get_doctest(open(sys.argv[1]).read(),{},'tutorial',sys.argv[1],0); R(optionflags=fl,verbose=False).run(t)
else:
  for nm in names:
    for t in f.find(getattr(so,nm),nm,globs={}): R(optionflags=fl,verbose=False).run(t,clear_globs=True)
