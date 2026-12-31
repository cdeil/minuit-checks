# Strategy, annotations and warnings in iminuit

Evidence for [#1395](https://github.com/scikit-hep/iminuit/pull/1395) and [#1390](https://github.com/scikit-hep/iminuit/pull/1390), both merged. Fit of an exponential to 30 counts, with a gradient from the user:

| Gradient | Strategy | Valid / accurate | Cost above the minimum | Calls of function / gradient |
|---|---|---|---:|---:|
| none | 1 | yes / yes | 4e-6 | 81 / 0 |
| correct | 0 | yes / no | 4e-6 | 29 / 9 |
| correct | 1 | yes / yes | 4e-6 | 47 / 9 |
| always zero | 1 | **yes / yes** | **680** | 31 / 2 |
| always zero | 2 | yes / yes | 0 | 184 / 8 |

No strategy compares the gradient with a numerical one. Strategy 2 finds the error only because it computes the Hessian numerically.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/jan01-b3) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
