import sys, functools, timeit
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mod_alias as m, mod_other as o
from iminuit import cost, Minuit
from iminuit.util import describe
import iminuit
print(sys.version.split()[0], iminuit.__file__.split("/")[-4])
cases = {k: getattr(m, k) for k in "pydantic alias qualified direct sliced constant shadow wrapped part text arr".split()}
F = m.Functor()
cases |= {"functor": F, "method": F.method, "classmethod": F.cm, "staticmethod": F.sm, "partial-method": functools.partial(F.method, 1.),
  "partial-functor": functools.partial(F, 1.), "derived": m.Derived(), "derived-other-module": o.OtherDerived(),
  "wrapped-call": m.WrappedCall(), "class-alias": m.Local(), "class-alias-shadowed": m.DerivedLocal(), "slots": m.Slots(),
  "class-ctor": m.Slots, "builtin-max": max, "math.hypot": __import__("math").hypot, "lambda": lambda x, a, b: a}
try:
    import numba; cases["njit"] = numba.njit(m.alias)
except ImportError: pass
for k, f in cases.items():
    try: r = describe(f, annotations=True)
    except Exception as e: r = f"{type(e).__name__}: {e}"[:70]
    print(f"  {k:22s}", r if isinstance(r, str) else {a: b for a, b in r.items() if a != 'x'})
if sys.version_info >= (3, 14):
    src = """
from typing import Annotated
from iminuit.typing import Gt
def d1(x: Undefined, a: float, b: Annotated[float, Gt(0)]): return a
def d2(x, a: "Undefined", b: Annotated[float, Gt(UNDEF)]): return a
class C:
    A = Annotated[float, Gt(0)]
    def __call__(self, x: Undefined, a, b: A): return a
"""
    ns = {}; exec(src, ns)
    for k, f, kw in (("d1", ns["d1"], True), ("d2", ns["d2"], True), ("class", ns["C"](), True), ("d1 names", ns["d1"], False)):
        try: r = describe(f, annotations=kw)
        except Exception as e: r = f"{type(e).__name__}: {e}"
        print("  deferred", k, r)
g = lambda x, a, b: a
print("  time us", {k: round(min(timeit.repeat(lambda: describe(f, annotations=True), number=1000, repeat=5)) * 1e3, 1) for k, f in (("alias", m.alias), ("direct", m.direct), ("plain", g))})
