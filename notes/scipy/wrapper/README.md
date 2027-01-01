# Audit of `Minuit.scipy`

Does a fit through `Minuit.scipy` tell the truth? We ran 594 fits with 15 methods on seven problems, each with SciPy 1.18.1 and 2.0.0rc1, and 572 with SciPy 1.9.2, which has no COBYQA.

## Result

- **The call counters are right** in every fit on macOS. On Linux this was checked with the fixes applied.
- **With the default strategy the valid flag is better than SciPy's.** In 21 of 217 fits SciPy reports success but the cost is more than 0.01 above the minimum. iminuit marks all 21 as invalid. No valid fit was that far off.
- **With strategy 0 do not use the errors.** Apart from BFGS, and methods with a user Hessian, they are the step sizes or a poor approximation. `has_accurate_covar` says so.
- **The errors after the default fit are off by 0.5 %, in bad cases by 20 to 40 %**, and are still called accurate. One more `m.hesse()` fixes this.

The 217 fits per strategy leave out two groups: the likelihood without limits, which has no useful minimum, and fits with limits by methods that ignore them.

## Default strategy, SciPy 1.18.1

"Error off" compares with MIGRAD and HESSE at strategy 2, for fits without a user Hessian.

| Method | Fits | SciPy success | iminuit valid | success, not valid | not success, valid | valid but > 0.01 up off | limit flag | error off: median | largest |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Nelder-Mead | 9 | 8 | 8 | 0 | 0 | 0 | 0 | 0.46 % | 38 % |
| Powell | 9 | 8 | 7 | 1 | 0 | 0 | 0 | 0.45 % | 0.98 % |
| CG | 14 | 7 | 10 | 0 | 3 | 0 | 0 | 0.51 % | 39 % |
| BFGS | 14 | 11 | 13 | 0 | 2 | 0 | 0 | 0.79 % | 21 % |
| Newton-CG | 21 | 21 | 15 | 6 | 0 | 0 | 0 | 0.51 % | 39 % |
| L-BFGS-B | 18 | 17 | 15 | 2 | 0 | 0 | 0 | 0.83 % | 21 % |
| TNC | 18 | 16 | 14 | 3 | 1 | 0 | 0 | 0.31 % | 39 % |
| COBYLA | 9 | 6 | 4 | 2 | 0 | 0 | 0 | 0.35 % | 0.98 % |
| COBYQA | 9 | 7 | 7 | 1 | 1 | 0 | 0 | 0.42 % | 39 % |
| SLSQP | 18 | 18 | 16 | 2 | 0 | 0 | 0 | 0.31 % | 39 % |
| trust-constr | 36 | 36 | 32 | 4 | 0 | 0 | 0 | 0.31 % | 39 % |
| dogleg | 7 | 5 | 6 | 0 | 1 | 0 | 0 | - | - |
| trust-ncg | 14 | 12 | 12 | 0 | 0 | 0 | 0 | - | - |
| trust-exact | 7 | 6 | 7 | 0 | 1 | 0 | 0 | - | - |
| trust-krylov | 14 | 12 | 12 | 0 | 0 | 0 | 0 | - | - |

## Problems found

| Problem | How often |
|---|---|
| Errors off by 0.5 to 40 % after the fit | every default fit |
| A reached call limit is not reported | every fit that hits the limit |
| `ncall` is ignored for lower-case names | common spelling in SciPy examples |
| A Hessian given to a method that ignores it: errors up to 24 times too large, called accurate | rare |
| A singular Hessian loses the fit with an exception | rare |
| Narrow limits raise an exception | rare |
| `jac` and `hess` of a constraint are called with the wrong arguments | rare |
| With strategy 0 the step sizes grow by 1.41 per call | strategy 0 |
| Limits are ignored by CG, BFGS and Newton-CG, then `fval` does not belong to `values` | when the minimum is outside the limits |
| Nelder-Mead and trust-constr can stay at a limit where they start, and the fit is valid | start on a limit |
| Fits with an active constraint are never valid | every such fit |

## Scripts

`python battery.py out.json` runs the fits (problems in `problems.py`), `python table.py out.json` prints the tables. `hesse_twice.py` compares the errors before and after one more `hesse()`. `callback.py` checks what the SciPy callbacks provide.
