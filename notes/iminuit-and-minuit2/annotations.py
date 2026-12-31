"""Which ways to write a limit as annotation work, by Python version and future import."""
import sys, types, typing, warnings
from iminuit import Minuit
src = '''
{future}
import numpy as np
from typing import Annotated, TYPE_CHECKING
from iminuit.typing import Gt, PositiveFloat
if TYPE_CHECKING:
    from nowhere import Vector
Positive = Annotated[float, Gt(0)]
def direct(a: Annotated[float, Gt(0)]): return a
def builtin(a: PositiveFloat): return a
def alias(a: Positive): return a
def slice_(a: Annotated[float, 0:]): return a
def npinf(a: Annotated[float, 0:np.inf]): return a
def other_undefined(a: Annotated[float, Gt(0)], b: "Vector"): return a
def quoted(a: "Annotated[float, Gt(0)]"): return a
class C:
    def __call__(self, a: Positive): return a
obj = C()
'''
names = "direct builtin alias slice_ npinf other_undefined quoted obj".split()
print(sys.version.split()[0])
for fut in ("", "from __future__ import annotations"):
    ns = types.ModuleType("m"); sys.modules["m"] = ns
    try: exec(compile(src.format(future=fut), "m", "exec", dont_inherit=True), ns.__dict__)
    except Exception as e: print("future" if fut else "plain", "module fails:", type(e).__name__, e); continue
    row = []
    for n in names:
        f = getattr(ns, n); k = 2 if n == "other_undefined" else 1
        try: m = Minuit(f, *[1.0] * k); row.append(f"{n}={'ok' if m.limits[0][0] == 0 else 'LOST'}")
        except Exception as e: row.append(f"{n}={type(e).__name__}")
    print("future" if fut else "plain ", *row)
