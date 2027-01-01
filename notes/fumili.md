# FUMILI, and when to use it

FUMILI is a second minimizer in Minuit2, for sums over data points: least squares and likelihoods. It is a Gauss-Newton method, like Levenberg-Marquardt. iminuit compiles it but does not offer it. `Minuit.fumili()` is now [built and tested](#the-changes-for-iminuit), and waits for a decision.

**Result.** FUMILI needs 0.58 times the model calls of MIGRAD with HESSE at the end, and 0.33 times without. MIGRAD stays the default. One defect in Minuit2 has to be fixed first: FUMILI does not converge if a parameter ends at its limit, for example a yield at zero.

## When to use it

| Situation | Choice | Measured |
|---|---|---|
| Default, 3 to 5 parameters, fast model | MIGRAD | FUMILI saves less than a millisecond |
| Slow model, more than about 0.1 ms per call | FUMILI | 0.6 times the calls, with errors from HESSE |
| 7 or more parameters | FUMILI | 0.44 times the calls for 7 to 10 parameters, 0.77 for 11 to 24, where HESSE takes most of them |
| Many similar fits, approximate errors are enough | FUMILI, strategy 0 | 0.33 times the calls. Errors off by 2 % (median), and by 15 % or more in one fit of ten |
| You have the gradient of the model | FUMILI | 20 parameters, strategy 0: 0.6 ms, MIGRAD 3.0 ms |
| The model does not describe the data | MIGRAD | FUMILI needs 1.1 to 1.2 times the calls |
| A parameter may end at its limit | MIGRAD, until Minuit2 is fixed | 67 % solved, MIGRAD 100 %. With the fix 100 % |
| Few events per bin | MIGRAD | 83 % solved, MIGRAD 89 % |
| Only least squares, no MINOS | SciPy or lmfit are as good | SciPy `trf` with `x_scale="jac"` solves 89 %, FUMILI and MIGRAD 83 % |

**How it was measured.** 87 problems with 2 to 24 parameters, 620 fits: from ROOT, NIST, MINPACK, lmfit, Sherpa and typical fits in particle physics, from near and far starts, with and without limits. A fit is solved if it is valid and within 0.01 of the reference. macOS arm64 and Linux x86-64 agree within five percentage points, except for small groups. FUMILI solves 82 % of all fits, MIGRAD 87 %, FUMILI with the fix 87 %.

The 548 fits that all tools can do, compared with MIGRAD at strategy 1:

| | Solved | Calls | Time |
|---|---:|---:|---:|
| MIGRAD, strategy 0 / 1 | 82 % / 85 % | 0.77 / 1 | 0.79 / 1 |
| FUMILI, strategy 0 / 1 | 80 % / 79 % | 0.24 / 0.58 | 0.40 / 0.76 |
| FUMILI with the fix, strategy 0 / 1 | 85 % / 85 % | 0.25 / 0.58 | 0.40 / 0.75 |
| SciPy `trf` / `trf` scaled / `dogbox` | 87 % / 90 % / 81 % | 0.30 / 0.29 / 0.30 | 0.76 / 0.74 / 0.74 |
| lmfit | 87 % | 0.30 | 0.74 |
| Sherpa `levmar` (Linux only) | 82 % | 0.26 | 0.26 |
| without limits: SciPy `lm` / minuit2-rs `MnLeastSquares` | 81 % / 88 % | 0.30 / 0.78 | 0.50 / 0.97 |

Each tool uses its own default tolerance. The least-squares tools do not run HESSE, and cannot do unbinned likelihoods.

## Does it need the cost functions of iminuit?

**No.** FUMILI needs the prediction for each data point, its derivatives, and how the cost depends on the prediction. A function that returns only the sum cannot supply this. But any object can, with two more methods:

```python
class PoissonCost:
    def __call__(self, *par): return self.derivatives(self.predict(*par))[0]
    def predict(self, *par): return model(*par)
    def derivatives(self, mu):  # cost, first and second derivative for each prediction
        return 2 * np.sum(mu - n * np.log(mu)), 2 * (1 - n / mu), 2 / mu
```

iminuit computes the derivatives of the model if you do not give them, and takes care of limits.

**Gammapy works.** 26 lines connect its statistics `cash` and `wstat` (version 2.2). Three spectra fitted together, three parameters, strategy 1:

| Statistic | MIGRAD | FUMILI |
|---|---:|---:|
| `cash` | 136 calls, 159 ms | 68 calls, 80 ms |
| `wstat`, background profiled in each bin | 119 calls, 144 ms | 54 calls, 61 ms |

Any other package with its own Poisson likelihood needs the same: the predicted counts as an array, and a cost that is a sum over them.

**What does not fit:** a cost that is not a sum over independent points, for example with correlated errors. Transform it to independent residuals first. Models in single precision need `Minuit.precision = 1e-7`.

## How other packages ask for it

| Package | The user supplies | Derivatives | Likelihoods |
|---|---|---|---|
| ROOT Minuit2, `FumiliFCNBase` | value, gradient and approximate Hessian | by the user | any |
| ROOT fits of histograms and data | model and data | of the model, or numerical | χ², binned and unbinned Poisson |
| pyminuit (pure Python) | gradient and approximate Hessian, or its data classes | by the user, or numerical | χ², binned Poisson |
| SciPy `least_squares`, lmfit | residuals, and the Jacobian if wanted | numerical, or by the user | least squares only |
| Sherpa `levmar` | model and statistic | numerical | χ², C statistic as square roots |
| minuit2-rs `MnLeastSquares` | residuals | numerical | least squares only |
| NativeMinuit.jl | cost classes like those of iminuit | of the cost | no method uses the single terms |
| **iminuit, as prepared** | predictions, and the derivatives of the cost for each | numerical, or by the user | any sum over points |

Residuals exclude unbinned likelihoods. A Hessian from the user leaves the hard work to each user. Predictions cover all cases. RooFit cannot use FUMILI, from reading its code.

## Are the cost functions robust enough?

**Mostly yes. The recent fixes are for rare cases, and one problem that matters is open.**

| Problem | Does it happen in real fits? |
|---|---|
| Empty bins | everyday, handled |
| **Prediction zero or negative in a bin with counts** | **yes, open** |
| Density underflows to zero for one event ([#1391](https://github.com/scikit-hep/iminuit/pull/1391)) | yes, from bad starts |
| All template yields zero ([#1399](https://github.com/scikit-hep/iminuit/pull/1399)) | sometimes, at a limit |
| Single precision and integers ([#1393](https://github.com/scikit-hep/iminuit/pull/1393)) | rare, solved by one conversion at the entrance |
| Prediction almost equal to the count ([#1389](https://github.com/scikit-hep/iminuit/pull/1389), [#1400](https://github.com/scikit-hep/iminuit/pull/1400)) | no, above 1e10 counts per bin |
| Tiny or infinite predictions | no |

**The open one.** If the prediction is negative in a bin with counts, the cost is too low in place of very high, and has no lower bound. ROOT, Sherpa and Gammapy put a tiny positive number there. In the benchmark, 5 of 160 binned fits with MIGRAD ended at a negative prediction. With such a floor it was one, and three more fits were solved. This changes documented behavior and has no branch yet. [Sherpa handles a prediction of zero in the same way](lmfit-sherpa.md#lessons).

**How to stop the series of small fixes.** One function per statistic for value and derivatives, in double precision, used by everything. One test with random numbers over many orders of magnitude against 60 digits. And a list of what is not supported: infinite or NaN predictions, and HESSE in single precision. The branch `poisson-kernel` does this for the Poisson costs.

## The changes for iminuit

Four pull requests on top of each other. The first is filed, the others are local. All tests pass with and without Numba on macOS; the three new branches were not run on Linux yet.

| | Branch | Commit | Lines in `src` | What |
|---|---|---|---|---|
| 0 | Minuit2: [fumili-limit-curvature](../contributions/root-queue.md#fumili-limit-curvature) | `bbb2110c98` | +8 | The fix that is needed first |
| 1 | [#1411](https://github.com/scikit-hep/iminuit/pull/1411) | `959c1101` | +74 −58 | Separate the prediction from the cost. No change for users: the cost is identical in every bit, the speed the same within 5 %. Independent of [#1389](https://github.com/scikit-hep/iminuit/pull/1389) |
| 2 | `fumili-minimizer-2` | `6c25251a` | +408 | `Minuit.fumili()` |
| 3 | `fumili-user-costs-2` | `33afc937` | +89 −5 | Cost functions that are not from iminuit |
| 4 | `docs-minimizers-2` | `9eea680b` | docs | Which minimizer to use |

The first step was rebuilt on 2027-01-01 without `poisson-kernel`: the accuracy for large counts is the subject of #1389, and the kernel made a cost call up to three times slower. On the new base the mean ratios are the same, 0.33 and 0.58 times the calls of MIGRAD without and with HESSE. 47 of the 620 fits at strategy 0 and 57 at strategy 1 have other call counts than before, all among the 160 binned likelihood fits, and 507 and 506 fits are solved in place of 508 and 507. The differences come from negative predictions, which develop treats differently, and from the rounding of the cost near `n ≈ mu`.

Until Minuit2 has the fix, a fit that ends at a limit is invalid, and the documentation says to run `migrad()`.

**Against it:** a second minimizer to explain and maintain. It is not more robust than MIGRAD, and FUMILI in Minuit2 is rarely used and had more defects.

**Decisions**

1. Carry the fix in the copy of Minuit2 that iminuit uses, or wait for a ROOT release?
2. ~~`poisson-kernel`, or #1389?~~ Decided: #1389. The steps to FUMILI do not need the kernel.
3. The public names `predict`, `derivatives` and `predict_grad`.
4. A floor for negative predictions, as its own change?

## Defects in Minuit2

| Defect | Effect | Fix |
|---|---|---|
| One term is missing where a limit is converted | No convergence if a parameter ends at a limit: 3 of 50 fits valid, with the term 50 of 50 | [fumili-limit-curvature](../contributions/root-queue.md#fumili-limit-curvature) |
| A step to a point with NaN is repeated | Runs to the call limit | [fumili-nan-step](../contributions/root-queue.md#fumili-nan-step) |
| The option `trs` mixes two kinds of lengths | Most fits with this option fail | [fumili-scaled-region](../contributions/root-queue.md#fumili-scaled-region) |

Weighted and binned fits through ROOT have more problems: R41 to R43 in the [log](../contributions/README.md).

## Why iminuit does not have it

We found no reason against it and no request for it. Our guess: FUMILI needs values for each data point, and before the cost functions of iminuit 2 no object could supply them. In ROOT it is `Fumili2` or the algorithm `fumili`. Its present step method is from 2025 (ROOT 6.36). [How FUMILI works](https://christophdeil.com/minuit-checks/learn/#fumili), with an example.
