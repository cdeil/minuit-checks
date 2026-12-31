import sys, inspect, typing
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import mod_alias as m, functools, mod_other as o
from iminuit import typing as it
F = m.Functor()
cases = {k: getattr(m, k) for k in "alias qualified direct constant shadow wrapped part text arr".split()} | {"functor": F, "method": F.method, "derived-other": o.OtherDerived(), "partial-functor": functools.partial(F, 1.), "wrapped-call": m.WrappedCall(), "class-alias": m.Local()}
def sig(f): return inspect.signature(f, eval_str=True, locals=vars(it)).parameters["b"].annotation
def hints(f): return typing.get_type_hints(f, localns=vars(it), include_extras=True).get("b", "no hints")
for k, f in cases.items():
    out = []
    for g in (sig, hints):
        try: out.append(str(g(f)))
        except Exception as e: out.append(f"{type(e).__name__}: {e}")
    print(f"{k:16s} eval_str: {out[0][:60]:60s} hints: {out[1][:60]}")
