# Eight leads from the learn page and the new fits

Each lead was reproduced with iminuit 2.34.0 and traced to its source. References: iminuit `ab2994c5` with Minuit2 6.42.00, ROOT `5a24534344`. Line numbers are those of ROOT. Where two numbers are given, the first is macOS arm64 and the second Linux x86-64. All five C++ examples show the problem on ROOT `5a24534344`.

| Lead | Kind | Cause | Result |
|---|---|---|---|
| 1. Errors are zero after a failed HESSE | Minuit2, and iminuit shows it as is | `MnUserParameterState.cxx:128,139` takes `Dirin()` if there is no valid covariance. Only SIMPLEX fills it | iminuit branch `nan-error-without-covariance`, [hesse-zero-errors.cxx](hesse-zero-errors.cxx) |
| 2. A second MIGRAD sets the accurate flag | Minuit2 | `MnSeedGenerator.cxx:85,207` sets the change estimate to 0 for any covariance, also one that was not accurate | [seed-covariance.cxx](seed-covariance.cxx), documented in branch `docs-check-covariance` |
| 3. `errors` and `covariance` differ with limits | Design, documentation gap | `MnUserTransformation.cxx:109` averages two finite steps, `Int2extCovariance` uses the derivative | branch `docs-fit-results` |
| 4. A failed MINOS side returns the HESSE error | Intended in Minuit2, documentation gap in iminuit | `MinosError.h:62,77` | branch `docs-fit-results` |
| 5. Results stay after a value is changed | Design, documentation gap | `Minuit._copy_state_if_needed` detaches the state from `fmin` | branch `docs-fit-results` |
| 6. `edm_goal` does not follow `errordef` | Design, one wrong docstring | The setter in `minuit.py:157` updates the source object only. `hesse()` updates the goal since #1289 | branch `docs-fit-results` |
| 7. MIGRAD continues with NaN as parameters | Minuit2, can be avoided in iminuit | `MnLineSearch.cxx:119,219` computes the step from the function value. No comparison with NaN is true, so nothing resets it | iminuit branch `nan-as-infinity`, [nan-line-search.cxx](nan-line-search.cxx) |
| 8a. Wrong errors flagged accurate with many parameters | Minuit2 | `VariableMetricBuilder.cxx:133` with the threshold 0.05 of `MnStrategy.cxx:105`, and `MinimumError.h:83` | [accurate-many-parameters.cxx](accurate-many-parameters.cxx), branch `docs-check-covariance` |
| 8b. Valid far from the minimum with strong correlations | Limit of the numerical Hessian, not noticed by Minuit2 | Rounding of the function in HESSE exceeds the smallest eigenvalue that `MnPosDef.cxx:141` has to resolve | [correlated.cxx](correlated.cxx), branch `docs-check-covariance` |

## NaN outside of the domain

[nan.py](nan.py) makes 840 random likelihoods in 1 to 20 parameters. Only the fits that meet NaN are counted. "Found" means valid and within 0.01 error definitions of the best known minimum.

| Strategy | Fits, macOS / Linux | Found with NaN | Found with `+inf` | Lost | Calls with `+inf` |
|---:|---:|---:|---:|---:|---:|
| 0 | 715 / 714 | 437 / 436 | 715 / 714 | 0 | 13% |
| 1 | 715 / 714 | 402 / 402 | 715 / 714 | 0 | 13% |
| 2 | 771 / 771 | 428 / 429 | 753 / 753 | 16 | 18% |

The 16 losses are all in one family. The fit now makes progress until it reaches the call limit, where it stopped early before and was rescued by the SIMPLEX retry.

A large number such as 1e100 in place of `+inf` finds the same fits with 15 to 22% fewer calls. It also makes a function that is NaN everywhere look constant, so `+inf` is the safe choice. `+inf` still leads to a few calls with NaN parameters, because the parabola through an infinite value is NaN. A line search in Minuit2 that shortens the step after a nonfinite value would avoid them.

On the 571 standalone fits: 3 gained with strategies 1 and 2, 4 with strategy 0, none lost. The 449 older cases keep their outcome.

## The accurate flag

The flag needs a change estimate below 0.1. HESSE runs at strategy 1 if it is above 0.05. The estimate is a running mean of the relative change of the matrix, summed over the absolute values of all elements. So it says how much the matrix changed, not how far it is from the truth. A variable metric method needs about as many iterations as parameters to learn the matrix, and it often converges earlier.

[sweep.py](sweep.py) compares the errors with the exact ones in 652 fits with 2 to 100 parameters. The last three columns count fits with the accurate flag.

| Rule at strategy 1 | Accurate | An error off by more than 10% | Same, smooth rate and logistic with 30 or more parameters | Calls without `onoff` |
|---|---:|---:|---:|---:|
| Minuit2 | 599 | 65 | 60 of 116 | 802,065 |
| Also run HESSE if there were fewer iterations than parameters | 599 | 4 | 0 of 116 | 1,049,895 |
| Always run HESSE | 599 | 2 | 0 of 116 | 1,063,346 |

Linux gives the same counts. The same rules on the 571 standalone fits, default method:

| Rule | Gained | Lost | Accurate with wrong errors at the right point | Mean calls, new / older cases |
|---|---:|---:|---:|---:|
| Fewer iterations than parameters | 1 | 0 | 2 / 0, from 4 / 2 | +7% / +2% |
| Always | 1 | 0 | 2 / 0, from 4 / 2 | +10% / +4% |

A single fit can need up to 4 times the calls, or 23 times with an analytic gradient but no Hessian.

**Second MIGRAD.** Trusting the old covariance only if it was accurate (`CovarianceStatus() == 3`) reduces the wrong errors with the accurate flag from 14 to 7 / 12 to 7 on the new cases. On macOS three fits are no longer valid after the repeat (`single/20`, `single/100`, `peaks-far/3`). On Linux one is lost (`single/100`) and one gained (`single/10`). On the older cases it changes the flag of 10 fits and no outcome. A covariance supplied with `AddCovariance` has status 0 and needs a decision.

**Fallback for the errors.** Using the diagonal 1/g2, which HESSE stores when it fails, gains one fit on macOS (`peaks-far/3`), none on Linux, and loses none, because the retry starts with a sensible step. The error of a parameter without influence is then arbitrary, √2 in the example.

Restoring the steps before the retry in `iminuit` changed nothing and was dropped.

## A check with two calls

Move one reported standard deviation along the direction with the largest eigenvalue of the correlation matrix, up and down. The function should rise by one error definition. [rise.py](rise.py) does this after the default fit.

- 122 fits with a reference, 105 valid: flagged 19 of 30 with a wrong result and **none of 75 / 74 good ones**. The limits 0.5 to 2 and 0.1 to 10 give the same answer. The missed ones are other basins and fits at a limit.
- Correlation 1 − 10⁻⁶, 20 parameters: flagged 50 of 50 wrong fits, 24 / 20 of them accurate. With 50 parameters 33 / 36 of 50.
- It does not see errors that are off by 10 to 40% as in lead 8a. That needs HESSE.
- The older test functions are often not parabolic within one error, so the upper limit is no test of the covariance there. A rule in Minuit2 should only use the lower one.

Fitting one parameter and the differences to it finds all 50 minima of the correlated example. Setting `precision` finds 31 at best.

## Error of a parameter with limits

[limits.py](limits.py) fits a parabola with exact error 1 next to a limit. The square root of the covariance is right within 2% in all 22 fits. `errors` ranges from 0.82 to 4.5. Changing `errors` in iminuit to the value from the covariance would be simple, but would change published numbers.

## Repeat it

`run.sh SOURCE OUTPUT` builds and runs the C++ examples. The rules above are in [experiments.patch](experiments.patch) for iminuit with its Minuit2 submodule and are switched with the environment variable `MNX` (`niter`, `always`, `seedcov`, `errdiag`, `naninf`). They serve to measure, and are not meant for review. [compare.py](compare.py) summarizes the output of `fit-cases/dimensions/run.py` and `workflow.py`.
