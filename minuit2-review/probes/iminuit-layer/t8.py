import warnings; warnings.simplefilter("ignore")
from iminuit import Minuit
m = Minuit(lambda x: x**2, x=1); m.limits["x"] = (-3, 3)
try: m.limits["x"] = (3, 1)
except ValueError: pass
print(m.limits["x"])
