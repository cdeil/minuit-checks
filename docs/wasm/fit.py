import json

import iminuit
from iminuit import Minuit

assert iminuit.__version__ == "2.33.0"


def fit(method, x, y):
    calls = []

    def f(x, y):
        z = (y - 0.45 * x - 0.18 * x * x) / 0.55
        value = x * x + z * z
        calls.append([x, y, value])
        return value

    m = Minuit(f, x=x, y=y)
    m.errors = 0.1
    if method in ("hesse", "minos"):
        m.migrad()
        calls.clear()
    getattr(m, method)()
    v = m.covariance
    cov = None if v is None else [float(v[0, 0]), float(v[0, 1]), float(v[1, 1])]
    intervals = [[e.lower, e.upper] for e in m.merrors.values()] or None
    valid = m.valid and all(e.is_valid for e in m.merrors.values())
    return json.dumps(
        {
            "valid": valid,
            "calls": calls,
            "values": list(m.values),
            "fval": m.fval,
            "errors": list(m.errors),
            "covariance": cov,
            "minos": intervals,
        }
    )


def convert(x, lo, hi):
    m = Minuit(lambda x: x * x, x)
    m.limits[0] = (lo, hi)
    t = m._last_state.trafo
    return t.int2ext(0, t.ext2int(0, x))


def minimize(start, upper, target):
    calls = []

    def f(x):
        calls.append(x)
        return (x - target) ** 2

    m = Minuit(f, x=start, grad=lambda x: (2 * (x - target),))
    m.errors[0] = 0.1
    m.limits[0] = 0, upper
    m.migrad()
    return json.dumps(
        {
            "first": calls[0], "x": m.values[0], "fval": m.fval, "calls": len(calls), "valid": m.valid
        }
    )
