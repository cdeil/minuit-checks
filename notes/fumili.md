# FUMILI, and whether iminuit should have it

FUMILI is a second minimizer in Minuit2, for sums over data points: least squares and likelihoods. iminuit compiles it but does not offer it. We found no reason for that and no request either. A [prototype](#prototype) shows what it would bring.

**Result.** With 11 to 20 parameters FUMILI needs 2.3 to 2.7 times fewer calls of the model than MIGRAD. If HESSE follows, 1.5 to 1.6 times fewer. With 3 to 5 parameters the gain is small. If the model does not describe the data, FUMILI is slower. One defect in Minuit2 has to be fixed first: FUMILI does not converge if a parameter ends at its limit.

## How it differs from MIGRAD

| | MIGRAD | FUMILI |
|---|---|---|
| Needs | the value of the function | also the prediction for each data point and its derivatives |
| Second derivatives | learned from step to step | computed in each step from the first derivatives of the model |
| Leaves out | nothing | the second derivatives of the model. They matter if the model does not fit |
| Works for | every function | sums over data points |
| Errors | from the learned matrix, or from HESSE | from the approximate matrix. Call HESSE for the final ones |

[How FUMILI works](https://christophdeil.com/minuit-checks/learn/#fumili), with an example.

## Measurements

814 fits on macOS arm64: the 27 NIST regressions from both starts, and simulated fits with 2 to 20 parameters. A fit is right if it is valid and within 0.01 of the best value that any method found. The number is the strategy. FUMILI 1 always ends with HESSE, FUMILI 0 never. "Fixed" has the three [changes to Minuit2](#defects-in-minuit2). Linux x86-64 agrees within five percentage points.

| Right fits | Number | MIGRAD 1 | FUMILI 1 | FUMILI 1, fixed | SciPy `least_squares` |
|---|---:|---:|---:|---:|---:|
| NIST | 54 | 72 % | 87 % | 91 % | 98 % |
| least squares, 3 to 11 parameters | 200 | 100 % | 100 % | 100 % | 100 % |
| least squares, 20 parameters | 40 | 98 % | 98 % | 100 % | 100 % |
| model does not fit | 40 | 98 % | 100 % | 100 % | 100 % |
| small peak at its limit of zero | 80 | 55 % | **32 %** | 74 % | |
| binned, 300 events | 120 | 96 % | 91 % | 92 % | |
| binned, many events | 120 | 100 % | 97 % | 99 % | |
| unbinned | 80 | 99 % | 96 % | 99 % | |
| templates | 80 | 100 % | **84 %** | 100 % | |

The small peak has several minima. MIGRAD often stops at a valid one that is not the best.

| Median calls of the model | MIGRAD 0 | FUMILI 0 | MIGRAD 1 | FUMILI 1 |
|---|---:|---:|---:|---:|
| least squares, 3 parameters | 49 | 24 | 65 | 52 |
| least squares, 11 parameters | 332 | 144 | 440 | 294 |
| least squares, 20 parameters | 912 | 336 | 1,136 | 694 |
| model does not fit | 127 | **288** | 154 | **337** |
| binned, 300 events | 92 | 96 | 124 | 145 |
| unbinned | 67 | 70 | 96 | 105 |
| small peak at its limit | 150 | **7,304** | 204 | **7,304** |
| the same, fixed | | 180 | | 228 |

Time of a fit with 20 parameters: 6 ms in place of 18 ms at strategy 0, and 14 in place of 22 ms at strategy 1.

Without HESSE the errors are off by 0.5 to 6 % if the model fits and there are many events, by about 10 % with 300 events, and by 30 % if the model does not fit.

## Prototype

`m.fumili()` works like `m.migrad()`, for all cost functions in `iminuit.cost` and their sums, also without a gradient from the user. It is a local branch `fumili` (`7e47b2b8`, 644 new lines with tests) on `develop`. The full test suite passes on macOS and Linux. It is not published here, because the final version would come in several small pull requests, after the fix in Minuit2.

**Decisions:** add a second gradient-based minimizer at all? Wait for a ROOT release with the fix?

## Defects in Minuit2

| Defect | Effect | Fix |
|---|---|---|
| One term is missing where a limit is converted | No convergence if a parameter ends at a limit: 3 of 50 fits valid, with the term 50 of 50. Everyday case: a yield at zero | [fumili-limit-curvature](../contributions/root-queue.md#fumili-limit-curvature) |
| A step to a point with NaN is repeated | Runs to the call limit | [fumili-nan-step](../contributions/root-queue.md#fumili-nan-step) |
| The option `trs` mixes two kinds of lengths | Most fits with this option fail | [fumili-scaled-region](../contributions/root-queue.md#fumili-scaled-region) |

Weighted and binned fits through ROOT have more problems: R41 to R43 in the [log](../contributions/README.md).

## Who offers it

The [implementations table](https://christophdeil.com/minuit-checks/implementations/) has the main codes. Others:

| Code | FUMILI | Another least-squares method |
|---|---|---|
| ROOT fits of histograms and graphs | yes, `Fumili2` and the old `Fumili` | `GSLMultiFit` |
| RooFit | not usable, from reading the code | no |
| pyminuit (pure Python) | yes, `m.fumili()` with a function that returns gradient and Hessian | no |
| minuit2-rs | no | `MnLeastSquares` |
| minuit2.net | no, exact second derivatives instead | no |
| rminuit2 | compiled, not offered | no |
| SciPy | no | `least_squares`, best for pure least squares in the table above |
