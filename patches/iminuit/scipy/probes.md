# Count and bound the last SciPy evaluations

[Independent patch with tests](probes.patch) · [Tested commit](https://github.com/cdeil/iminuit/commit/c82b89054fc6b6e5563b08c1bbe9ccf6b272c0c7) · [iminuit e030ff1](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/minuit.py#L1423-L1431)

When a SciPy method returns no gradient, iminuit estimates one for the EDM calculation. The evaluations happen after the optimizer reports its count. A forward difference can cross an upper limit, even when all of the solver's own evaluations respected it.

## Can a small overstep matter?

Yes. Minimize the squared angular distance to a direction, using its cosine as the parameter. All inputs in [0, 1] are valid. Even a small excursion above 1 makes the angle undefined.

```python
from math import acos
from iminuit import Minuit

m = Minuit(lambda x: acos(x)**2, 0.8)
m.limits[0] = (0, 1)
m.scipy(method="Nelder-Mead")
```

With the default step and strategy, Nelder–Mead succeeds in eight calls. Its final x is 0.9999999404. The Python wrapper then tries 1.0000000204, raising `ValueError`. The finite difference step here is 0.008 × 10⁻⁵. This is a deliberate displacement, much larger than the rounding error at 1. With the patch the fit succeeds and all 20 calls, including HESSE, are counted on macOS arm64 with SciPy 1.18.0.

## What if the model accepts values beyond the bound?

```python
from iminuit import Minuit

calls = []

def cost(x):
    calls.append(x)
    return (x - 2) ** 2

m = Minuit(cost, 0.8)
m.limits[0] = (0, 1)
m.errors[0] = 0.1
m.strategy = 0
m.scipy(method="Nelder-Mead")
print(max(calls), len(calls), m.nfcn)
```

With SciPy 1.18.0 on macOS, the largest x is **1.00000094**. The cost runs 10 times. The counter shows 8. The proposal reuses the cost at the returned point, takes a feasible step for each free variable and uses the existing FCN counter. The largest x is 0.99999994 and both counts are 9.

| Method for x² + y² from (1, 1) | Original actual / reported | Proposed actual / reported |
|---|---:|---:|
| BFGS | 9 / 9 | 9 / 9 |
| Nelder-Mead | 72 / 69 | 71 / 71 |
| Powell | 35 / 32 | 34 / 34 |
| COBYLA | 35 / 32 | 34 / 34 |

This addresses **iminuit's own** extra evaluations. Methods such as COBYLA can also try infeasible points during the SciPy search. The solver call limit still applies to that search. Neither this patch nor its tests promise that every SciPy method will obey a hard budget.

Use the [same pinned sources](README.md#reproduce). Apply just `probes.patch` before building and run `python -m pytest -o addopts="" -q tests/test_scipy.py`. The six new cases failed on unmodified iminuit on macOS. All 120 SciPy tests passed with this patch alone. The full suite passed on macOS arm64 (910 passed, 14 skipped) and Linux x86-64 (911 passed, 13 skipped). Both platforms counted 20 calls for the angular example.
