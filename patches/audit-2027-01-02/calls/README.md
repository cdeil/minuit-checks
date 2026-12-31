# Do Minuit2 and iminuit report all function evaluations?

**iminuit: yes for the functions that Minuit2 calls, with one gap in `scipy()`.** The counters sit in the callback itself. In 89,760 operations with iminuit 2.34.0 they were wrong only in `Minuit.scipy`: gradient calls of TNC, all Hessian calls, and all counts if the solver raises.

**Minuit2: not on ROOT `5a24534344`, almost with the open pull requests, and in every tested case with one more branch.** Function calls were reported wrongly in 10,494 of 71,975 cells of the matrix below, in 744 with the eleven open and waiting branches merged, and in none with [`fit-call-counts`](patches/root-fit-call-counts.patch).

**What stays invisible.** Minuit2 has no counter for gradient, G2, Hessian or `EvaluateAll` calls. `Minimizer::NCalls()` leaves out MINOS, contours and scans. Call limits are much less strict than their names suggest, and mostly nobody is told. NaN results are only printed, and at the default print level of iminuit not even that. The work also found an endless loop in MIGRAD.

A cell is one operation, one counter, and one combination of objective, derivatives, strategy, limits, fixed parameters and call limit, summed over 1 to 3 parameters and repeated calls.

## Counters a user can read

"Function calls" never includes gradient, G2 or Hessian calls.

| Counter | Counts | Starts at zero |
|---|---|---|
| `MinimumState::NFcn`, `MinimumSeed::NFcn` | function calls of the minimization up to that state, HESSE inside MIGRAD included | each minimization |
| `FunctionMinimum::NFcn` | the same for the last state, plus every `MnHesse` applied to this minimum | each minimization |
| `MnUserParameterState::NFcn` | copy of the above. `MnHesse(fcn, state)` continues from the number in the input state, a minimizer started from that state does not | each minimization |
| `MnApplication::NumOfCalls` | all minimizations and `MnScan::Scan` with this object, plus the number given to the constructor | construction |
| `MnCross::NFcn`, `MinosError::NFcn` | all MIGRAD fits for one side, or for both | each call |
| `ContoursError::NFcn` | both MINOS runs, the four fits and all crossing searches | each call |
| `Minimizer::NCalls` (`Minuit2Minimizer`), `ROOT::Fit::FitResult::NCalls` | last `Minimize()` and the `Hesse()` calls since then. Not `GetMinosError`, `Contour`, `Scan` | `Minimize()`, also the one that MINOS starts after a new minimum |
| `Minimizer::NIterations` | returns `NCalls()`, not iterations | as above |
| `RooMinimizer::evalCounter` | every evaluation, all operations | `zeroEvalCount()` |
| `Minuit.nfcn`, `ngrad`, `ng2`, `nhessian` | every call of the function or derivative, also `m.fcn(x)` by the user | `Minuit.reset()` |
| `FMin.nfcn`, `ngrad`, `ng2`, `nhessian` | snapshot of these when the minimum was made or last updated by `hesse()` or `minos()` | not separate |
| `MError.nfcn` | `MinosError::NFcn`. A HESSE that `minos()` runs first is not included | each `minos()` |

`mncontour`, `mnprofile`, `profile`, `contour` and the `draw_*` methods return no count. The difference of `Minuit.nfcn` before and after gives it. The cost functions have no counters of their own.

Through ROOT ([fitter.cxx](fitter.cxx), master): a `Fitter` with MINOS makes 107 calls and reports 25, `RooMinimizer::minos` makes 74 and leaves `NCalls` unchanged, while `evalCounter` reports 74.

## Reported against counted, Minuit2

[matrix.cxx](matrix.cxx) runs nine objectives (among them flat directions, two minima, kinks, rounding, NaN and infinite values, a NaN gradient), five sets of analytical derivatives, 1 to 3 parameters, strategies 0 to 2, four kinds of limits, none, one or all parameters fixed, and limits of none, 1, 12 and 40 calls. Wrong cells on macOS arm64:

| Operation | Counter | master | + 11 branches | + this work |
|---|---|---:|---:|---:|
| MIGRAD | `FunctionMinimum::NFcn` | 66 of 6,336 | 36 | 0 |
| MIGRAD | `MnApplication::NumOfCalls` | 4,002 of 6,336 | 36 | 0 |
| Combined | `FunctionMinimum::NFcn` | 106 of 2,448 | 106 | 0 |
| SIMPLEX, SCAN | `MnApplication::NumOfCalls` | 1,440 of 2,304 | 0 | 0 |
| `MnScan::Scan` | `MnApplication::NumOfCalls` | 288 of 288 | 0 | 0 |
| FUMILI, line search | `FunctionMinimum::NFcn` | 203 of 1,008 | 203 | 0 |
| FUMILI, trust region | `FunctionMinimum::NFcn` | 0 of 2,016 | 0 | 0 |
| HESSE on a state | `MnUserParameterState::NFcn` | 1,728 of 6,336 | 0 | 0 |
| HESSE on a minimum | `FunctionMinimum::NFcn` | 0 of 6,116 | 0 | 0 |
| MINOS, one or both sides | `MnCross::NFcn`, `MinosError::NFcn` | 412 of 7,422 | 0 | 0 |
| Contour | `ContoursError::NFcn` | 354 of 909 | 0 | 0 |
| `Minimize()` | `Minimizer::NCalls` | 138 of 6,048 | 115 | 0 |
| `GetMinosError`, `Contour`, `Scan` | `Minimizer::NCalls` | not included | not included | not included |

[All rows, macOS](counts-macos.md) and [Linux x86-64](counts-linux.md). On Linux the last column is zero as well, except for `Minimize()` with SIMPLEX and all parameters fixed: 540 of 1,152 cells, also on master. It is [fixed in the queue](../../root/queue-0102/README.md#new-in-this-round). The combined minimizer with analytical second derivatives is only in the last column, because it crashes without the fix below.

OpenMP: with four threads 184 to 294 of 300 fits lose calls on master, none with the fix ([earlier measurement](../../audit-2026-12-31/parallel.md) repeated on both platforms). MPI was not run again. The [earlier audit](../../audit-2026-12-31/mpi/README.md) shows that ranks disagree about the count and can hang at the limit.

## Reported against counted, iminuit 2.34.0

[matrix.py](matrix.py), 89,760 operations, [all rows](iminuit-2.34.0.md). With the iminuit branches below, the four counters are right in [all of them](iminuit-branches.md).

| Operation | Runs | Wrong |
|---|---:|---|
| `migrad`, `simplex`, `scan`, `hesse`, `minos`, `mncontour`, `mnprofile`, `profile`, `contour`, `draw_*` | 51,744 | none in `Minuit.nfcn`, `ngrad`, `ng2`, `nhessian` |
| `scipy("TNC")` with a gradient | 2,592 | `ngrad` stays at zero |
| `scipy(hess=...)` | 7,776 | `nhessian` stays at zero |
| `scipy` that raises inside the solver | 576 | nothing is counted |
| `minos` | 4,752 | `MError.nfcn` is too small in some runs with a NaN gradient, from the MIGRAD gap in Minuit2. Other differences in the table are the HESSE before MINOS |

## Call limits

Longest overruns at a limit of 40 calls, with one to three parameters ([all rows](limits-macos.md)):

| Operation | What the limit applies to | Most calls | Reported? |
|---|---|---:|---|
| MIGRAD | total, checked between iterations. The initial HESSE of strategy 2 uses its own default, a second pass gets 30% more | 131 | mostly. 178 of 5,570 overruns are silent and valid |
| Combined | same, but SIMPLEX starts again from the seed after the limit | 131 | mostly |
| SIMPLEX | total | 42 | always |
| SCAN | ignored | 124 | never |
| HESSE on a minimum | calls of MIGRAD **plus** HESSE. In 1,635 of 8,103 runs HESSE stops although it used less than its limit | not above 40 | yes |
| HESSE on a state | same. Only the second derivatives on the diagonal are checked | 49 | covariance status only |
| MINOS | each MIGRAD of the search, not the sum | 462 for both sides | mostly silent |
| Contour | no argument | | |
| `m.migrad(ncall)` | each of up to five attempts and the SIMPLEX runs between them | 283 | often silent |
| `m.hesse(ncall)` | this HESSE | 65 | 17 of 25 overruns |
| `m.minos(ncall)` | each MIGRAD of the search | 4,376 for three parameters | 494 of 501 overruns silent |
| `m.mncontour(ncall)` | ignored unless `experimental=True`, as documented | | |
| `m.scipy(ncall)` | iterations for several methods, as documented | 626 (BFGS) | |

## Gaps and fixes

Every new test fails on the unmodified code. ROOT branches start at `5a24534344`, iminuit branches at `ab2994c5`.

| Gap | Cause | Fix |
|---|---|---|
| MIGRAD with an invalid error matrix drops the last line search | [`VariableMetricBuilder.cxx:343`](https://github.com/root-project/root/blob/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2/src/VariableMetricBuilder.cxx#L343) replaces the last state by an older one | [fit-call-counts](patches/root-fit-call-counts.patch) |
| FUMILI with a line search drops rejected trial points, for example 1 reported of 25 | `FumiliBuilder.cxx`, exit from the loop without a new state | same |
| Combined minimizer drops the second MIGRAD, for example 11 reported of 307 | `CombinedMinimumBuilder.cxx`, returns the SIMPLEX result | same |
| **MIGRAD never stops** if the gradient is NaN near the last good point, with an analytical Hessian at strategy 2. The call limit is not checked. Also in iminuit 2.34.0 ([C++](endless-loop.cxx), [Python](endless-loop.py)) | `VariableMetricBuilder.cxx:103` repeats a pass that ends early | [migrad-endless-loop](patches/root-migrad-endless-loop.patch) |
| **Out-of-bounds access** in the combined minimizer with an analytical G2 or Hessian | `SimplexBuilder.cxx` reads step sizes that such a seed does not have | [simplex-analytical-seed](patches/root-simplex-analytical-seed.patch) |
| Combined minimizer continues after the call limit and loses the better point | no check before SIMPLEX | [combined-call-limit](patches/root-combined-call-limit.patch) |
| OpenMP gradient loses calls | unprotected increment in `MnFcn.cxx` | [openmp-call-counts](patches/root-openmp-call-counts.patch) |
| HESSE limit includes earlier calls | `MnHesse.cxx`, cumulative counter against a new limit | [hesse-call-budget](../../audit-2026-12-31/budgets/hesse-call-budget.patch), existing branch |
| Counters and limits are not documented | headers | [call-limit-docs](patches/root-call-limit-docs.patch) |
| `Minuit.scipy` counts | relies on the SciPy result | [iminuit-scipy-call-counts](patches/iminuit-scipy-call-counts.patch) |
| `Minuit.migrad(ncall)` multiplies the limit | each attempt gets the full number | [iminuit-migrad-call-limit](patches/iminuit-migrad-call-limit.patch) |
| `FMin.nfcn` against `Minuit.nfcn`, limit of `minos` | not documented | [iminuit-docs-call-counts](patches/iminuit-docs-call-counts.patch) |

Checks: standalone Release, Debug with assertions and AddressSanitizer, and 14 CTests on macOS arm64 and Linux x86-64 (sanitizer there without leak detection), each branch alone and all together with the eleven open ones: 51 of 51 unit tests. 252,000 fits of the [paired comparison](../../root/validation-1231/README.md) are identical to master on both platforms, including MINOS, contours and HESSE. That comparison does not cover FUMILI, the combined minimizer or NaN gradients. For those, [unchanged.py](unchanged.py) compares the 366,538 rows of the matrix:

- `fit-call-counts`: 120 rows differ. All follow a combined fit through `Minuit2Minimizer`, whose HESSE now sees the true number and reaches its limit earlier. With `hesse-call-budget` this effect goes away by design.
- `simplex-analytical-seed`: no row differs.
- `combined-call-limit`: of the 579 first runs that change, the function value is lower in 553 and higher in 16. No valid first run becomes invalid.
- `migrad-endless-loop`: only fits that were invalid before, which now carry the call-limit flag.

On Linux, 8 rows of master change from run to run. They are MINOS calls after a failed HESSE, and they are stable with the open branches. A full ROOT and RooFit build of the new branches was not made.

`m.migrad(ncall)` in 1,080 fits per limit ([script](migrad-limit.py), [table](migrad-limit.md)): with `ncall=100` the most calls drop from 643 to 351 and the fits above three times the limit from 33 to 10. The rest comes from the initial HESSE. 2 of 487 valid fits are lost, 21 of 792 at 300 and 23 of 959 at 1,000. All of them had used more calls than allowed. Without `ncall` all fits are identical.

## What else a caller should learn

| Package | Counts | Why it stopped |
|---|---|---|
| SciPy `OptimizeResult` | `nfev`, `njev`, `nhev`, `nit` | `success`, `status`, `message` |
| lmfit `MinimizerResult` | `nfev` | `aborted`, `message`. NaN is a user policy: raise, propagate or omit |
| NLopt | `numevals` | one result code per reason, also for the evaluation and time limits |
| Ceres `Solver::Summary` | residual and Jacobian evaluations, successful and unsuccessful steps | `termination_type`, `message`, one record per iteration |
| Optim.jl | function, gradient and Hessian calls | which criterion was met, limit flags |
| NativeMinuit.jl | function calls and non-finite values | flags as in Minuit |

**iminuit: add `Minuit.nnan` and `FMin.nnan`** ([prototype](patches/iminuit-count-nan-evaluations.patch), on top of the `scipy` fix). It is one number for the function and its derivatives, and an invalid minimum prints it: `Nfcn = 345, NaN = 12`. An earlier prototype was dropped for good reasons:

| Objection | Answer |
|---|---|
| The count does not separate good from bad fits | Correct, so it is not a quality flag and is not shown for a valid fit. For an invalid fit it explains the failure: [in 2,000 fits](nan-hint.md) of four models without limits, 283 stayed invalid after all retries, 280 of them saw NaN, and all 280 are valid with the limit that the model needs |
| Not in `FMin`, so nobody finds it | It is in `FMin` and in the printed table |
| NaN and deliberate infinities are mixed | Only NaN counts |
| NaN in derivatives is ignored | Gradient, G2 and Hessian are included, also in `scipy()` |
| Old pickles | They load, with a count of zero |

The models were chosen because they return NaN, so this does not show how often an invalid fit has NaN for an unrelated reason. The first bad point does not need an attribute: `throw_nan = True` raises with the parameters.

**Minuit2: no new counter.** A C++ caller owns the function and can count calls and NaN in it, exactly and per phase. What the caller cannot see is why Minuit2 stopped, and in which phase. The existing prototypes [`migrad-status`](../../audit-2026-12-31/migrad-status/README.md) and [`cross-status`](../../audit-2026-12-31/cross-status/README.md) address that and are the better use of new API.

Not proposed:

- Counts per phase or per side in iminuit. `Minuit.nfcn` before and after a call gives the count per operation, `MError.nfcn` the count per parameter.
- Separate NaN counters per derivative. Four more attributes for one hint.
- A warning for NaN in a valid fit. Most fits without a limit would show it.
- MINOS calls in `Minimizer::NCalls`. It would change numbers that people compare, and `FitResult` and `RooFitResult` store them.
- A total limit for MINOS. Accurate intervals would be lost at limits that work today. The documentation now says what the limit applies to.

## Older branches

| Branch | Verdict |
|---|---|
| `combined-fallback-calls`, `fumili-exit-calls` | adopted in `fit-call-counts`, with one more exit and the MIGRAD case |
| `combined-budget` | replaced by `combined-call-limit`. The old condition also skipped SIMPLEX for fits without the call-limit flag and returned them without a reason |
| `openmp-call-count` | adopted as `openmp-call-counts`, shorter test |
| `hesse-call-budget` | keep. It is right and tested, the change of behavior needs a decision |
| `default-call-limits` | drop. The default overflows from 18,167 parameters, where one covariance matrix takes more than 1 GB |
| `mpi-calls` | drop for now. The code uses the MPI C++ bindings, which current MPI versions no longer have. Whether to keep MPI at all is the first question |

## Run it

After `check.sh base` and `check.sh NAME` in the [validation directory](../../root/validation-1231/README.md):

```sh
bash "$scripts/probe.sh" NAME matrix.cxx matrix-NAME
./matrix-NAME > NAME.tsv        # add an argument to include the combined minimizer with G2 and Hessian
python3 summarize.py counts base.tsv NAME.tsv
python3 summarize.py limits NAME.tsv
python3 unchanged.py base.tsv NAME.tsv
uv run --with iminuit==2.34.0 --with scipy --with matplotlib python matrix.py out.tsv
uv run --with iminuit==2.34.0 python matrix.py --summary out.tsv
```
