"""Shape of x that the user function gets for a scalar x0, per method."""
import scipy
from scipy import optimize
print("scipy", scipy.__version__)
for method in ["hybr", "lm", "broyden1", "broyden2", "anderson", "linearmixing",
               "diagbroyden", "excitingmixing", "krylov", "df-sane"]:
    shapes = []
    def f(x):
        shapes.append(x.shape)
        return 0*x
    optimize.root(f, x0=1, method=method)
    print(method, shapes[0])
