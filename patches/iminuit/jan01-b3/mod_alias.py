from __future__ import annotations
import functools
from typing import TYPE_CHECKING, Annotated
import annotated_types as at
import numpy as np
from pydantic import PositiveFloat
if TYPE_CHECKING:
    from numpy.typing import NDArray
Pos = Annotated[float, at.Gt(0)]
LO = 0.5
Gt = at.Gt                       # same name as in iminuit.typing
Model = Annotated[float, at.Lt(7)]  # name also defined in iminuit.typing

def pydantic(x: NDArray, a: float, b: PositiveFloat): return a + b
def alias(x: NDArray, a: float, b: Pos): return a + b
def qualified(x: NDArray, a: float, b: Annotated[float, at.Gt(0)]): return a + b
def direct(x, a: float, b: Annotated[float, Gt(0)]): return a + b
def sliced(x, a: float, b: Annotated[float, 0:]): return a + b
def constant(x, a, b: Annotated[float, LO:np.inf]): return a + b
def shadow(x, a, b: Model): return a + b
def deco(f):
    @functools.wraps(f)
    def w(*args): return f(*args)
    return w
wrapped = deco(alias)
part = functools.partial(alias, 1.0)
class Functor:
    def __call__(self, x, a, b: Pos): return a + b
    def method(self, x, a, b: Pos): return a + b
    @classmethod
    def cm(cls, x, a, b: Pos): return a + b
    @staticmethod
    def sm(x, a, b: Pos): return a + b
class Derived(Functor): pass
class WrappedCall:
    @deco
    def __call__(self, x, a, b: Pos): return a + b
class Local:
    Own = Annotated[float, at.Gt(0)]
    def __call__(self, x, a, b: Own): return a + b
class DerivedLocal(Local):
    Own = Annotated[float, at.Gt(-1)]
class Slots:
    __slots__ = ()
    def __call__(self, x, a, b: Pos): return a + b
def text(x, a: "slope (must be > 0)", b: "0 < b"): return a
ARR = np.array([1., 2.])
def arr(x, a: ARR, b: Pos): return a
class Getattr:
    def __getattr__(self, name):
        if name.startswith("__"): raise AttributeError(name)
        return 1.0
    def __call__(self, x, a, b: Pos): return a
