import gc, weakref, resource, sys
import iminuit
from iminuit import Minuit
print("iminuit", iminuit.__version__, iminuit.__file__)

class Model:
    def __init__(self):
        self.data = bytearray(10**6)
        self.m = Minuit(self.cost, x=1.0)
    def cost(self, x):
        return (x - 1) ** 2

class Separate:  # the Minuit object is not stored in the object that owns the function
    def __init__(self):
        self.data = bytearray(10**6)
    def cost(self, x):
        return (x - 1) ** 2

def run(make, n=20):
    refs = []
    for i in range(n):
        obj = make()
        refs.append(weakref.ref(obj))
        del obj
    gc.collect(); gc.collect()
    return sum(r() is None for r in refs), n

print("method of a class that stores its Minuit object: freed %d of %d" % run(Model))
def sep():
    s = Separate(); m = Minuit(s.cost, x=1.0); m.migrad(); return s
print("the same without storing the Minuit object:      freed %d of %d" % run(sep))
def closure():
    class Box: pass
    b = Box(); b.data = bytearray(10**6)
    def cost(x): return (x - 1) ** 2 + 0 * len(b.data)
    b.m = Minuit(cost, x=1.0); return b
print("closure over an object that stores Minuit:       freed %d of %d" % run(closure))
print("peak memory MB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20)
