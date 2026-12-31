from iminuit import Minuit, __version__


print("iminuit", __version__)
m = Minuit(lambda x, y: 5 + (x - 0.2) ** 2 + y**2, 0.4, 0.3)
m.limits["x"] = (0, None)
m.migrad().hesse().minos("x")
e = m.merrors["x"]
print(
    "MINOS",
    e.is_valid,
    e.at_lower_limit,
    e.nfcn,
    type(e.lower_new_min).__name__,
    e.min,
    m.values["x"],
    m.fval,
)

m = Minuit(lambda x, y: x**2 + y**2, 0.0, 0.0)
m.limits = (-0.2, 0.2)
m.migrad()
before = m.nfcn
fmin_before = m.fmin.nfcn
contour = m.mncontour("x", "y", size=16)
print(
    "CONTOUR",
    "closed points",
    len(contour),
    "live callback delta",
    m.nfcn - before,
    "fmin callback delta",
    m.fmin.nfcn - fmin_before,
)
