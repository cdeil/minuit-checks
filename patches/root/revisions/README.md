# Revisions of four ROOT pull requests

**State of 2026-12-24.** The reviews of [ROOT #24773](https://github.com/root-project/root/pull/24773), [ROOT #24774](https://github.com/root-project/root/pull/24774), [ROOT #24775](https://github.com/root-project/root/pull/24775) and [ROOT #24791](https://github.com/root-project/root/pull/24791) ask for changes. The revisions were pushed on 2026-12-23 as `ea56a439aa2`, `dee78936a74`, `86d3a31deab` and `bc56ad93560`. The replies and the new descriptions were posted the same day, and the review is requested again.

**Outcome, 2026-12-24:** all four were approved and merged as pushed, as `aeb9e49`, `ba41f2b`, `b30156b` and `f417ef4`. [ROOT #24707](https://github.com/root-project/root/pull/24707) was merged the day before.

**After the push, a second pass found three more cases,** see [checked again](#checked-again-after-the-push). One led to a second revision of #24774. It was never pushed and is [not needed any more](#second-revision-of-24774-not-needed-any-more). The other two are sentences in the descriptions of #24775 and #24791 that are too narrow for fits with a Hessian from the user. The release note of #24791 in ROOT does not have that sentence.

Each patch is one commit on [ROOT d442362](https://github.com/root-project/root/tree/d442362c889/math/minuit2) and applies on its own. The four also apply together, and together with [ROOT #24707](https://github.com/root-project/root/pull/24707).

| PR | Patch | What the revision changes |
|---|---|---|
| #24773 | [24773.patch](24773.patch) | One helper gives the start value for `SetLimits`, `SetUpperLimit` and `SetLowerLimit`. A NaN value is replaced by a point inside the limits again |
| #24774 | [24774.patch](24774.patch) | `Minuit2Minimizer` goes back to the default precision for an option of zero or less. The state takes the precision after the internal values are set, so it stores the point where the fit ended |
| #24775 | [24775.patch](24775.patch) | HESSE without free parameters returns an empty covariance that counts as accurate, with an EDM of 0. That is what a release build returned before, by reading out of bounds |
| #24791 | [24791.patch](24791.patch) | The status that the minimizer set is kept through a new `FunctionMinimum::AddKeepingStatus`. A problem of HESSE itself no longer stays on the minimum |

## Results

| Check | #24773 | #24774 | #24775 | #24791 |
|---|---|---|---|---|
| Unit tests, release build | 22 pass | 24 pass | 22 pass | 22 pass |
| Unit tests with assertions and the address sanitizer | pass | pass | pass | pass |
| CTests of standalone Minuit2 | 14 of 14 | 14 of 14 | 14 of 14 | 14 of 14 |
| Mutations of the new code that the new tests catch | 14 of 14 | 4 of 4 | 8 of 8 | 7 of 7 |
| Macros from the review | same output as `master` | same output as `master` | same output as `master` | none given |

The four together, on macOS arm64:

- Standalone: 27 unit tests and 14 CTests pass, also with assertions and the address sanitizer. With #24707 on top, 30 unit tests pass.
- ROOT with RooFit, 719 tests: 718 pass with the four revisions and with the Minuit2 of `master`. `testHistFactory` fails in both.
- GCC 16 and Apple Clang give no new warnings in the changed files.

## What the probes show

**#24773, [limits_bits.cxx](probes/limits_bits.cxx).** For a parameter without previous limits the start value must not change. The probe sets limits with each of the three functions for 200,000 random limits and errors, with values inside, outside, on and next to a limit, ±0, ±1, ±infinity, 1e±300 and NaN. All 600,000 internal values have the same bits as on `master`. A first version of the helper computed the 10 % offset in a separate statement, and 13,776 values differed in the last bits; the helper now uses the expressions of `master`.

**#24774, [minos_coarse.cxx](probes/minos_coarse.cxx).** 3000 random fits of quadratic, quartic and Rosenbrock-like functions, computed in single precision, each followed by MINOS, an 8-point contour and HESSE on the state. With the precision 1e-7 and function values up to 10⁴:

| | `master` | Revision |
|---|---|---|
| Valid fits | 2989 | 2989 |
| MINOS valid | 2975 | 2907 |
| Contour complete | 2964 | 2844 |

With 1e-10 nothing gets worse (MINOS 2985 and 2991, contour 2966 and 2968). MINOS and contours now use the precision of the fit, as intended. They fail more often with a coarse one, because the minimizations inside them meet a contradiction that the first MIGRAD has on `master` already: the iteration accepts an EDM below the machine limit, and the check after it compares the EDM with the tolerance alone. That is a candidate for its own pull request.

**#24775, [allfixed.cxx](probes/allfixed.cxx).** 48 ways to use `Minuit2Minimizer` without free parameters: Migrad, Simplex, Minimize and Scan, strategy 0 to 2, with and without errors requested, `Hesse()` with and without `Minimize()` before it. Return values, status, covariance status, EDM, function value, Hessian, covariance and errors are the same as in a release build of `master`. HESSE calls the function once less. With assertions, `master` stops in the first case and the revision runs all 48. The new unit test passes on `master` in a release build, where the read goes unnoticed, and fails there with assertions.

**#24791, [hesse_status.cxx](probes/hesse_status.cxx).** What a `FunctionMinimum` says after sequences of MIGRAD and HESSE. "Snippet" is the code suggested in the review, which reads the status through `HasReachedCallLimit()` and `IsAboveMaxEdm()`.

| Sequence | `master` | As submitted | Snippet | Revision |
|---|---|---|---|---|
| MIGRAD at the call limit, HESSE, HESSE | **valid** | invalid | invalid | invalid |
| MIGRAD above the maximum EDM, HESSE | **valid** | invalid | invalid | invalid |
| MIGRAD converges, HESSE runs out of calls, HESSE succeeds | valid | **invalid** | valid | valid |
| MIGRAD converges, HESSE gets an EDM of NaN, HESSE succeeds | valid | **invalid** | **invalid** | valid |
| MIGRAD above the maximum EDM, HESSE gets an EDM of NaN, HESSE succeeds | **valid** | invalid | invalid | invalid |
| MIGRAD ends with an EDM of NaN, HESSE succeeds | valid | invalid | invalid | valid |

`IsAboveMaxEdm()` is also true if the EDM of the last state is NaN. Code outside `FunctionMinimum` cannot tell the stored flag from such a NaN, so the snippet keeps a NaN of HESSE as a flag of the minimizer. The revision lets `FunctionMinimum` add the state and keep its two flags. The last row is left as on `master`: a minimization that ends with an EDM of NaN sets no flag.

**#24791, [minimizer_after_failed_fit.cxx](probes/minimizer_after_failed_fit.cxx)** and **[roofit_minos_after_failed_migrad.C](macros/roofit_minos_after_failed_migrad.C).** What users see:

| Sequence with `Minuit2Minimizer` | MINOS and contour on `master` | With the revision |
|---|---|---|
| MIGRAD converges, `Hesse()` | run | run |
| MIGRAD at the call limit, `Hesse()` with the same limit | refused | refused |
| MIGRAD at the call limit, `Hesse()` with a higher limit | run | refused |
| MIGRAD above the maximum EDM, `Hesse()` | run | refused |

In RooFit, MIGRAD, HESSE and MINOS in a row on a function where MIGRAD ends above the maximum EDM give MINOS errors on `master` and none with the revision.

## Checked again after the push

A second, independent pass over the four revisions on 2026-12-23 left probes and logs, and no report. Its mutation runs and macro outputs agree with the numbers above. Three cases are new. Each is reproduced here with a probe of its own, on macOS arm64.

**#24774: a value set next to a limit after a fit, [setter_after_call.cxx](probes/setter_after_call.cxx).** The pushed revision keeps the precision in the state of `Minuit2Minimizer` between its operations. `SetVariableValue`, `SetLimitedVariable` and `ReleaseVariable` convert the value to internal coordinates with that precision. With 1e-7, a value closer to a limit than 0.016 % of the range is moved 1 % of the range away from it. The probe sets x = 0.99999 between the limits 0 and 1 after an operation that ran with the precision 1e-7, and prints where the next fit starts:

| Value set after | Precision of the next fit | `master` | Pushed revision | Second revision |
|---|---|---|---|---|
| `Minimize` or `Hesse` | 1e-7 | 0.99999 | **0.98991** | 0.99999 |
| `Minimize` or `Hesse` | default | 0.99999 | **0.98991** | 0.99999 |
| `GetMinosError`, `Contour` or `Scan` | 1e-7 | **0.98991** | **0.98991** | 0.99999 |
| `GetMinosError`, `Contour` or `Scan` | default | **0.98991**, and the fit runs with 1e-7 | **0.98991** | 0.99999 |

The first two rows are a regression of the pushed revision: after `Minimize` and `Hesse`, `master` has the default precision in the state, because the state loses it there. It is the same with a value set exactly at the limit, with `SetLimitedVariable`, and with fix, set and release. The last two rows are wrong on `master` already: these three operations do not replace the state, so the precision stays in it. With the second revision all ten sequences after `Minimize` and `Hesse` print the same start, number of calls and result as `master`.

With [ROOT #24707](https://github.com/root-project/root/pull/24707) the conversion no longer depends on the precision next to a limit. Instead the minimizer moves a start that is too close to a limit, with the precision of the fit that begins. A fit with 1e-7 then starts at 0.98991 whatever ran before. A fit with the default precision starts at 0.99999. With #24707 alone that still fails after `GetMinosError`, `Contour` and `Scan`; with the second revision as well it holds in all sequences.

**#24791: a Hessian from the user, [analytical_hessian.cxx](probes/analytical_hessian.cxx).** [The table above](#what-the-probes-show) says that after MIGRAD at the call limit, `Hesse()` with the same limit is refused on `master` and with the revision. That holds for numerical derivatives, where HESSE needs function calls and has none left. With a Hessian from `SetHessianFunction`, HESSE needs no function call and succeeds. For the Rosenbrock function with analytical gradient and Hessian, and MIGRAD stopped after 50 or 80 calls, MINOS and the contour run on `master` and are refused with the revision. That is what the revision is for; its description names one case too few.

**#24775: the same probe, all parameters fixed.** `MnHesse` on a state whose only parameter is fixed, with a Hessian from the user: `master` evaluates the function once, calls the Hessian once and reports `NFcn()` 0. The revision evaluates the function once, does not call the Hessian and reports `NFcn()` 1. Covariance status and EDM are the same. The description says that HESSE calls the function once less, which is right only without a Hessian from the user.

## Second revision of #24774, not needed any more

**State of 2026-12-24: dropped.** #24774 was merged as pushed, and #24707 was merged, too. With both, the conversion next to a limit no longer depends on the precision in the state. The minimizer moves a start that is too close to a limit, with the precision of the fit that begins. [setter_after_call.cxx](probes/setter_after_call.cxx) on `master` at `11a9e1b`:

| Value set after | Precision of the next fit | `master` before the five merges | `master` now | Second revision alone |
|---|---|---|---|---|
| `Minimize` or `Hesse` | 1e-7 | 0.99999 | 0.98991 | 0.99999 |
| `Minimize` or `Hesse` | default | 0.99999 | 0.99999 | 0.99999 |
| `GetMinosError`, `Contour` or `Scan` | 1e-7 | 0.98991 | 0.98991 | 0.99999 |
| `GetMinosError`, `Contour` or `Scan` | default | 0.98991, and the fit runs with 1e-7 | 0.99999 | 0.99999 |

- A fit with a precision of 1e-7 starts at 0.98991 after every operation. That is the rule of #24707 and no longer depends on what ran before.
- A fit with the default precision starts where the value was set, also after `GetMinosError`, `Contour` and `Scan`, where the old `master` was wrong.
- **One sequence of the 16 is left.** A value set exactly at the limit (`SetVariableValue(1)`) after a fit with 1e-7, followed by a fit with the default precision, starts at 0.98991, where the old `master` started at 0.999999. The setter converts the value with the coarse precision that is still in the state. The fit needs 34 calls in place of 45 and ends at the same minimum within the tolerance.
- The scan with a precision that was reset gives the numbers of the default precision, as intended.

The revision below would repair that one sequence. It is not worth a pull request of its own. The patch stays here for reference.

[24774-second.patch](24774-second.patch) is one commit on the same base and replaces [24774.patch](24774.patch). Only `Minuit2Minimizer.cxx` and the test differ. A small guard object gives the state the precision option while `Minimize`, `Hesse`, `GetMinosError`, `Contour` or `Scan` run, and the default precision when they return. Between the operations the state always has the default. So an option of zero or less means the default again, and the setters store a value as they do after a fit on `master`.

| Check | Result |
|---|---|
| Unit tests, release build | 24 pass |
| Unit tests with assertions and the address sanitizer | 24 pass |
| CTests of standalone Minuit2 | 14 of 14 |
| Mutations, [mutations/24774-second.py](mutations/24774-second.py) | 11 of 11 caught, among them the logic of the pushed revision and each of the five operations without the guard |
| The new test file on other sources | fails on `master`, on the pushed revision and on the version first submitted |
| Together with the other three revisions | 27 unit tests and 14 CTests pass. With #24707 on top 30, with the two held-back candidates as well 32, also with assertions and the address sanitizer |
| ROOT with RooFit, 719 tests, the four revisions | 718 pass, `testHistFactory` fails as on `master`. No test changes its result against the pushed revision |
| clang-format on the changed lines | no change |

The numbers of [minos_coarse.cxx](probes/minos_coarse.cxx) stay as they are: that probe uses `MnMigrad`, `MnMinos` and `MnContours` directly, and those sources are the same in both revisions.

## Reproduce

The scripts expect a ROOT checkout in `~/code/oss/root` with the revisions as local branches, and write to `~/data/root/tasks/revisions`.

```bash
./standalone.sh keep-value-new-limits r24773
```

builds standalone Minuit2 from that branch and runs its unit tests. A build directory can be used again for another branch: the script marks all sources as new, because `git archive` gives them the date of their commit, and an older date would leave the old library in place. `BUILD_TYPE=Debug SAN=1` adds assertions and the address sanitizer, `CTEST=1` runs the CTests.

```bash
python3 mutate.py ~/data/root/tasks/revisions/r24773-Release 'Minuit2.ChangeLimitsOfLimitedParameter' mutations/24773.py
```

applies each mutation to the sources of that build, rebuilds and reports whether the test catches it. The mutations of #24775 need a build with assertions.

The probes are single files that link against `libMinuit2.a` and `libMinuit2Math.a` of such a build. The [macros](macros/) need a ROOT build with RooFit.
