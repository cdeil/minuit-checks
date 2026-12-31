"""A failing print inside a destructor of Minuit2 (TimingScope logs from its destructor)."""
import sys
from iminuit import Minuit


class Broken:
    def write(self, s):
        if sys.argv[1] in s:
            raise KeyboardInterrupt("in print")
        return sys.__stdout__.write(s)

    def flush(self):
        pass


m = Minuit(lambda x, y: x**2 + y**2, 1, 1)
m.print_level = 3
sys.stdout = Broken()
try:
    m.migrad()
except BaseException as e:
    sys.stdout = sys.__stdout__
    print("raised", repr(e))
sys.stdout = sys.__stdout__
print("alive")
