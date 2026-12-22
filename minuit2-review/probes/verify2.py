import math
from iminuit import Minuit
f = lambda x, y: (x*x - 1)**2 * math.exp(x/2) + y*y
for strat in (0, 1, 2):
    for start in (-1.0, -1.001):
        m = Minuit(f, x=1.2, y=0.3); m.strategy = strat
        m.migrad(); m.hesse()
        e1 = m.errors["x"]
        m.values["x"] = start
        m.migrad()
        e2 = m.errors["x"]; acc = m.accurate
        m.hesse()
        print(f"strategy {strat} start {start}: error at +1 {e1:.3f}; after refit x={m.values['x']:.4f} error {e2:.3f} accurate={acc}; after hesse {m.errors['x']:.3f}")
