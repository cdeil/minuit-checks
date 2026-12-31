# `Minuit.scipy` without free parameters

Evidence for [#1404](https://github.com/scikit-hep/iminuit/pull/1404). F = (x − 1)² + (y − 2)² from (3, 4), both fixed. The right function value is 8.

| Method | Before | After |
|---|---|---|
| L-BFGS-B, also the default with limits | **valid, 0** | valid, 8 |
| SLSQP | ends Python on macOS | valid, 8 |
| 11 of the 16 methods | an exception | valid, 8 |

`migrad` and `simplex` already returned the start point.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/scipy-all-fixed) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
