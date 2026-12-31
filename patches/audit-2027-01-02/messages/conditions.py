"""For each condition: what does an iminuit user see at the default settings, and what is lost?

data: the FMin or MError attributes that differ from those of a good fit
shown: text on stdout and Python warnings at print_level 0
lost: messages of Minuit2 that appear only with print_level 1
"""

import io
import math
import warnings
from collections import Counter
from contextlib import redirect_stdout

import iminuit
from iminuit import Minuit

FMIN = (
    "is_valid has_reached_call_limit is_above_max_edm has_accurate_covar has_posdef_covar "
    "has_made_posdef_covar hesse_failed has_covariance has_parameters_at_limit"
).split()
MERR = (
    "lower_valid upper_valid at_lower_limit at_upper_limit at_lower_max_fcn at_upper_max_fcn "
    "lower_new_min upper_new_min"
).split()


def bowl(x, y):
    return x**2 + y**2


def flags(m):
    good = Minuit(bowl, 1, 1).migrad().fmin
    out = [] if m.fmin is None else [f"{k}={getattr(m.fmin, k)}" for k in FMIN if getattr(m.fmin, k) != getattr(good, k)]
    for me in m.merrors.values():
        out += [f"{me.name}.{k}={getattr(me, k)}" for k in MERR if getattr(me, k) != k.endswith("valid")]
        out.append(f"{me.name}: lower={me.lower:.3g} upper={me.upper:.3g} hesse={m.errors[me.name]:.3g}")
    return out


def limited(f, start, **limits):
    m = Minuit(f, *start)
    for k, v in limits.items():
        m.limits[k] = v
    return m


def do(m, *steps):
    for s in steps:
        s(m)


migrad = lambda m: m.migrad()  # noqa: E731
once = lambda m: m.migrad(iterate=1)  # noqa: E731
hesse = lambda m: m.hesse()  # noqa: E731
minos = lambda m: m.minos("x")  # noqa: E731
nan = lambda x, y: (x - 0.4) ** 2 + y**2 if x > 0.5 else math.nan  # noqa: E731
well = lambda x, y: (x * x - 1) ** 2 + 0.3 * x + y * y  # noqa: E731

CASES = [
    ("good fit", lambda: Minuit(bowl, 1, 1), [migrad]),
    ("call limit", lambda: Minuit(lambda x, y: 100 * (y - x * x) ** 2 + (1 - x) ** 2, -1.2, 1), [lambda m: m.migrad(ncall=30)]),
    ("parameter y not used by the function", lambda: Minuit(lambda x, y: x * x, 1, 1), [migrad]),
    ("hesse() at a saddle, diagonal", lambda: Minuit(lambda x, y: y * y - x * x, 0, 0), [hesse]),
    ("hesse() at a saddle, correlated", lambda: Minuit(lambda x, y: x * x + 3 * x * y + y * y, 0, 0), [hesse]),
    ("migrad starts at a saddle", lambda: Minuit(lambda x, y: (x * x - 1) ** 2 + y * y, 0, 1), [migrad]),
    ("offset 1e12, EDM below rounding", lambda: Minuit(lambda x, y: 1e12 + x * x + y * y, 1, 1), [migrad]),
    ("function is NaN on part of the range", lambda: Minuit(nan, 1, 1), [migrad]),
    ("start value moved into the limits", lambda: limited(bowl, (5, 1), x=(-1, 1)), [migrad]),
    ("minimum at a limit", lambda: limited(bowl, (1, 1), x=(0.5, None)), [migrad]),
    ("MINOS side at a limit", lambda: limited(bowl, (0.4, 1), x=(-0.3, None)), [migrad, minos]),
    ("MINOS call limit", lambda: Minuit(lambda x, y: x * x + (y - x) ** 4 + 0.01 * y * y, 1, 1), [migrad, lambda m: m.minos("x", ncall=5)]),
    ("MINOS finds a lower minimum", lambda: Minuit(well, 1, 1), [migrad, minos]),
    ("MINOS side does not exist", lambda: Minuit(lambda x, y: x * x / (1 + 2 * x * x) + y * y, 0.1, 0.1), [migrad, minos]),
    ("contour clipped by limits, 16 points", lambda: limited(lambda x, y: (x - 0.1) ** 2 + y * y, (0.1, 0), x=(0, 0.2), y=(-0.2, 0.2)),
     [migrad, lambda m: setattr(m, "_n", 0) if False else print("mncontour returns", len(m.mncontour("x", "y", size=16)), "points")]),
    ("migrad needs retries", lambda: Minuit(lambda x, y: abs(x) + abs(y - x), 1, 3), [migrad]),
    ("the same without retries", lambda: Minuit(lambda x, y: abs(x) + abs(y - x), 1, 3), [once]),
    ("supplied gradient is wrong", lambda: Minuit(bowl, 1, 1, grad=lambda x, y: (2 * x, 2 * y - 3)), [migrad]),
    ("constant function", lambda: Minuit(lambda x, y: 3.0, 1, 1), [migrad]),
]

print("iminuit", iminuit.__version__)
for name, make, steps in CASES:
    print(f"\n### {name}")
    seen = {}
    for level in (0, 1):
        m = make()
        m.print_level = level
        buf = io.StringIO()
        with warnings.catch_warnings(record=True) as w, redirect_stdout(buf):
            warnings.simplefilter("always")
            for s in steps:
                s(m)
        text = Counter(line[:150] for line in buf.getvalue().splitlines())
        seen[level] = text
        if level == 0:
            print("  data: ", "; ".join(flags(m)) or "as in a good fit", f"| x={m.values[0]:.4g} y={m.values[1]:.4g} fval={m.fval} edm={m.fmin.edm:.2g}")
            for t, n in text.items():
                print("  shown:", f"{n} x" if n > 1 else "", t)
            for x in w:
                print("  shown:", x.category.__name__, x.message)
    for t, n in seen[1].items():
        if t not in seen[0]:
            print("  lost: ", f"{n} x" if n > 1 else "", t)
