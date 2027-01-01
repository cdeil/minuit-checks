"""Which of the requested arguments / functions exist (issues 14439, 15367, 21535, 21126, 22084, 24721)."""
import inspect, scipy
from scipy import optimize
from scipy.optimize import elementwise, _nonlin, _root, _root_scalar, _minimize
print("scipy", scipy.__version__)
print("root:", inspect.signature(optimize.root))
print("root methods:", _root.ROOT_METHODS)
print("root_scalar methods:", _root_scalar.ROOT_SCALAR_METHODS)
print("newton_krylov:", inspect.signature(optimize.newton_krylov))
print("KrylovJacobian:", inspect.signature(_nonlin.KrylovJacobian.__init__))
print("find_root:", inspect.signature(elementwise.find_root))
print("minimize_scalar methods:", _minimize.MINIMIZE_SCALAR_METHODS)
print("names with root/zero:", [n for n in dir(optimize) if "root" in n or "zero" in n or "muller" in n])
