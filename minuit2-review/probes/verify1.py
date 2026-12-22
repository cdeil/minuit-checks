import iminuit, copy, warnings
from iminuit import Minuit
print(iminuit.__version__, iminuit.__file__)
f = lambda x, y: (x-1)**2 + ((y-2)/3)**2 + 0.3*x*y + 5
# B1
m = Minuit(f, x=1, y=1); m.throw_nan = True
m.simplex(); print("B1 valid after simplex:", m.valid, "has_cov:", m.fmin.has_covariance)
try:
    m.minos(); print("B1 minos ok", m.merrors["x"].is_valid)
except Exception as e: print("B1 minos raised:", type(e).__name__, e)
m = Minuit(f, x=1, y=1); m.simplex()
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); m.minos()
print("B1 no throw: merrors valid:", [me.is_valid for me in m.merrors.values()])
m = Minuit(f, x=1, y=1); m.simplex(); m.hesse(); m.minos(); print("B1 with hesse:", [me.is_valid for me in m.merrors.values()])
# B2
m = Minuit(lambda x: x**2, x=1); m.limits["x"] = (-3, 3)
try: m.limits["x"] = (3, 1)
except ValueError as e: print("B2 raised", e)
print("B2 limits now:", m.limits["x"])
# B3
m = Minuit(f, x=1, y=1); m.migrad(); m.minos()
print("B3 before:", m.errors[0], m.merrors["x"].upper)
m.errordef = 4
print("B3 after errordef=4:", m.errors[0], m.merrors["x"].upper)
# B5
m = Minuit(f, x=1, y=1); m2 = copy.copy(m); m2.values["x"] = 7; print("B5 original x after editing copy:", m.values["x"])
