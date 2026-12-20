# Count and bound the last SciPy evaluations

[Independent patch with tests](probes.patch) · [iminuit e030ff1](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/minuit.py#L1423-L1431)

When a SciPy method returns no gradient, iminuit estimates one for the EDM calculation. The evaluations happen after the optimizer reports its count. A forward difference can cross an upper limit, even when all of the solver's own evaluations respected it.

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

Use the [same pinned sources](README.md#reproduce). Apply just `probes.patch` before building and run `python -m pytest -o addopts="" -q tests/test_scipy.py`. The six new cases failed on unmodified macOS. All 120 tests passed with this patch alone. With all three SciPy patches, all 128 focused tests passed on macOS and Linux. The full suites had 918 passes with 14 skips and 919 passes with 13 skips, respectively.
