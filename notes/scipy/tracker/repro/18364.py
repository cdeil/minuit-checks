"""brentq with the brackets and function values given in the report (linear model through them)."""
import scipy
from scipy.optimize import brentq
print("scipy", scipy.__version__)
cases = {"CoefficientTest": (161.03571231734225, 181.16517635701, -1045804.0154572881, 1502552.572851392),
         "DesignerTest": (168.01702932531956, 181.16517635701, -1212608.502586904, 1125107.2821577087),
         "low_pitch": (221.07503860777777, 240.8554368, -631420.6739104916, -487065.5995495316)}
for name, (a, b, fa, fb) in cases.items():
    def f(x):
        return fa if x == a else fb if x == b else fa + (fb-fa)*(x-a)/(b-a)
    try:
        x = brentq(f, a, b)
        print(name, "root", x, "f", f(x))
    except ValueError as e:
        print(name, "f(a)", fa, "f(b)", fb, "ValueError:", e)
