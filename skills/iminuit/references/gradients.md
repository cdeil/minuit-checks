# Check a supplied gradient

Use this check for a new or suspect derivative. A wrong gradient can give a valid fit with EDM zero, even at strategy 1. Use the same scalar objective and gradient in external parameter order. Check that the scalar value itself includes every term, especially parameter-dependent normalizations. Agreement between a function and its derivative cannot detect a mistake shared by both.

## Two directions at two step sizes

For a smooth double-precision objective, compare the projected gradient at the start with two central differences. Choose directions in the parameters' own units and set components of fixed parameters to zero. This example spends one gradient and eight objective calls before fitting. The calls through `m.fcn` and `m.grad` count towards the totals.

```python
import numpy as np
from iminuit import Minuit

def f(x, y):
    return (x - 3) ** 2 + ((y - 0.02) / 0.01) ** 2

def grad(x, y):
    return 2 * (x - 3), 2 * (y - 0.02) / 0.01**2

m = Minuit(f, 1.0, 0.03, grad=grad)
p = np.array(list(m.values))
g = np.asarray(m.grad(p))
for direction in ([1.0, -0.01], [0.4, 0.01]):
    d = np.asarray(direction)
    for h in (1e-4, 5e-5):
        slope = (m.fcn(p + h*d) - m.fcn(p - h*d)) / (2*h)
        np.testing.assert_allclose(slope, g @ d, rtol=1e-6)
assert (m.nfcn, m.ngrad) == (8, 1)
```

The steps and tolerance above apply to this example. In C++ pass external parameter vectors to the objective and project `Gradient` in the same order. Check the derivative of the scalar cost being minimized, with its sign and scale.

- With many parameters, choose two reproducible random directions with continuous components, then check suspect coordinates individually. Errors in different components can cancel in a projection.
- Near a bound, choose a feasible direction `d`. If a central step would cross a limit, use `(-3 f(p) + 4 f(p+h d) - f(p+2h d)) / (2h)` with both steps inside the domain. A constrained minimum can have a nonzero external gradient.
- If the objective barely changes, try a nearby point with measurable slope. If the two steps disagree, check resolution, noise and smoothness. Use a larger step when rounding dominates and a smaller one when curvature changes rapidly. Record an inconclusive check as such. See [precision](precision.md).
- If the mismatch persists, isolate the term and check the parameter order, transformations and chain rule. Try numerical derivatives as a control with the same limits and start. In iminuit, `grad=False` disables automatic gradient detection.
