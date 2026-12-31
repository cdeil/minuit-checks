# Does Minuit2 tell its users what happened in a fit?

Reference: ROOT [`5a24534344`](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6), iminuit 2.34.0 and iminuit `develop` at `ab2994c5`. This continues the [inventory of messages](../../audit-2026-12-31/messages/README.md) and the [diagnostics audit](../../audit-2026-12-31/diagnostics/README.md).

## Answer

**The basis is good, the system is not complete.** Whether a fit is valid, and in most cases why not, is available as data. But some facts that change how a result has to be read exist only as text, and at the default settings of ROOT and iminuit this text is not printed.

The three most important gaps:

1. **A result can be marked as good when it is not.** HESSE at a saddle point returns "accurate" covariance (status 3) after it shifted the matrix. A starting covariance that gives a negative EDM makes MIGRAD return the start point as a valid minimum, status 0, covariance status 3.
2. **The reason is lost on the way to the user.** RooFit replaces every failure code by −1. A failed MINOS side shows the HESSE error as its value, and iminuit did not say so. Nobody can ask which parameter made HESSE fail, or why a contour stopped.
3. **Printing affects other fits and the process.** In ROOT, a fit at print level 0 hides the `Info` messages of all threads. In iminuit, an exception while printing can terminate Python.

A message is the right channel for following a fit. It is the wrong one for anything a program has to act on. So the proposal is: facts about the result become data, and a front end like iminuit warns only if a requested result is missing.

## Messages

[inventory.py](inventory.py) finds all calls at level warning and error and joins them with a classification. [inventory.tsv](inventory.tsv) has the condition, the text and the place of the data for each of them.

| Is the content available as data? | Important | Good to know | Noise | Complete, no need for the text | All |
|---|---:|---:|---:|---:|---:|
| Yes | | | | 48 | 48 |
| Partly: something failed, but not what or why | 16 | 8 | | | 24 |
| No, only the message | 7 | 16 | 22 | | 45 |
| | 23 | 24 | 22 | 48 | **117** |

"Important" means that the message changes how the result has to be read. The classification is a judgement from reading the code. The conditions below were run.

**Only a message, and important** (7 places, 4 conditions):

- `MnPosDef` shifts the diagonal of the matrix, the status stays "positive definite" (2)
- MIGRAD and FUMILI accept an EDM above the goal because of the machine precision (3)
- The seed has no second derivatives from the user's function and goes on with zeros (2)

**Partly, and important** (16 places, 7 conditions):

- The contour stops: no point at one end (8), call limit (1), and `Minuit2Minimizer::Contour` drops the points found so far (1)
- MINOS finds no crossing: inner fit failed, no bracket or iteration limit (2)
- HESSE finds a second derivative of zero: the name of the parameter is only in the text (1)
- Negative EDM of the seed in MIGRAD and FUMILI (2). The minimum also reports the function value as its EDM, which [#24877](https://github.com/root-project/root/pull/24877) fixes
- FUMILI stops without improvement and marks the minimum as valid (1, from reading the code)

## Silent paths

These change the result or its meaning. At level warning nothing is printed.

| What happens | Data | Text |
|---|---|---|
| A start value outside, on or near a limit is moved | none | none |
| `Minuit2Minimizer::SetVariable` with step 0 makes the parameter constant | `IsFixedVariable` | info |
| The value of a failed MINOS side is the HESSE error | validity flag | documented in a code comment |
| The same in ROOT Math: `FitResult::LowerError` returns the HESSE error if MINOS failed | `HasMinosError` | none |
| The seed replaces a covariance element or second derivative that is too small by another value | none | none |
| Missing second derivatives are computed numerically | none | info |
| A single internal curvature that is not positive is replaced by 1 | made positive definite | none |
| EDM up to 10 times the goal is accepted | EDM, but not the goal | info |
| Zero gradient: MIGRAD returns the current point | none | debug |
| The function returns NaN | none in ROOT | none in ROOT, warning in iminuit |
| A contour point is not found after three tries | fewer points | info |
| A global correlation that cannot be computed becomes 0 | none | none |
| Tolerance below the lower bound is raised, in MIGRAD and in MINOS | none | none |
| `GetMinosError` finds a lower minimum, fits again and changes all parameters | `MinosStatus` bit 8 | info |
| iminuit runs MIGRAD again, up to 5 times, with SIMPLEX | none | none |

That is 15. The MINOS "new minimum" is logged as a warning at the first point of the search and only at debug level at the later ones. The flag is right in both cases.

## What reaches the user

[conditions.cxx](conditions.cxx) and [conditions.py](conditions.py) trigger the conditions. Full output: [conditions.txt](conditions.txt), [conditions-python.txt](conditions-python.txt).

| Condition | `Minuit2Minimizer` | iminuit 2.34.0 | Text at the default level |
|---|---|---|---|
| Call limit | status 4 | `has_reached_call_limit` | none |
| Parameter not used by the function | status 2, not which one | `hesse_failed`, not which one | none |
| HESSE at a saddle, matrix shifted | **covariance status 3** | accurate covariance, but EDM above the limit | none |
| HESSE at a saddle, matrix forced | covariance status 2 | `has_made_posdef_covar` | none |
| Negative EDM of the seed | **valid, status 0, covariance status 3, at the start point** | cannot be triggered with the public interface | ROOT: 1 error |
| Offset 1e12, EDM below rounding | like a good fit | like a good fit | none |
| Supplied gradient is wrong, the minimum is found anyway | like a good fit | like a good fit | none |
| NaN on a part of the range | status 3 | `is_above_max_edm` | none |
| Start moved into the limits | nothing | nothing | none |
| Minimum at a limit | nothing | `has_parameters_at_limit`, not which one | none |
| MINOS at a limit | `MinosStatus` 16 | `at_lower_limit` | none |
| MINOS call limit, new minimum, no crossing | `MinosStatus` 7, 8, 3 | flags | none |
| Contour clipped by limits | false, all points lost | 5 points instead of 17 | ROOT: 1 error |
| MIGRAD needed another attempt | nothing | nothing | none |

- **ROOT.** Print level 0 is the default of `ROOT::Math::Minimizer` and `ROOT::Fit::Fitter` and shows errors only. Of the 19 conditions in the program other than a good fit, 2 print something. At level 1, 15 of 19 do.
- **iminuit.** At the default print level 0, none of the 18 conditions prints or warns.
- **RooFit.** `PrintLevel(-1)` is level 0 of Minuit2, and the default `PrintLevel(1)` is level 2, so the text is there. The data is not: `RooFitResult::status()` is −1 for the call limit, for a failed HESSE and for an EDM above the goal. See [roofit.cxx](roofit.cxx). xRooFit restores the code by hand and says so in a comment.

## Threads and several fits

| Question | Result |
|---|---|
| Where is the print level? | `MnPrint::SetGlobalLevel` sets a `thread_local` variable, and each `MnPrint` object copies it. 6 threads with different levels: 0 wrong levels in 600,000 objects |
| Does a level reach new threads? | No. A new thread starts at 0, also the OpenMP workers, so their trace messages never appear. `Minuit2Minimizer` and iminuit set the level in the thread that runs the fit |
| Two `Minuit` objects with different levels | Correct since iminuit 2.34.0 |
| Prefix stack | `thread_local`, correct |
| Filters and `ShowPrefixStack` | One variable for the process. Changing them while another thread logs is a data race (ThreadSanitizer). The source says to do it only from the main thread |
| Fits at level 0 in 4 threads | No report from ThreadSanitizer |
| Fits at levels 0 to 3 in 4 threads | Data race on the format flags of `std::cerr` and `std::cout`, and mixed lines |
| Gradient workers of RooFit | The derivative code they run does not log |

What goes wrong:

| | Before | With the patch |
|---|---:|---:|
| ROOT: `Info` messages of the main thread shown while another thread fits at level 0 | 5 % of 1,000,000 | 100 % |
| ROOT: `gErrorIgnoreLevel` after a fit whose function throws | stays at 1001, all later `Info` messages are hidden | unchanged |
| Standalone Minuit2: broken lines, 4 threads with 20,000 messages each | 62 % | 0 |
| iminuit, free-threaded Python 3.14: glued lines, 33,600 messages in 8 threads | 1.8 to 2.5 % | 0 |
| iminuit: Ctrl-C in a loop of fits at `print_level = 2` terminates Python | 3 of 60 | 0 of 60 |

- **ROOT.** `Minuit2Minimizer` raises `gErrorIgnoreLevel` while it runs. It is one plain variable for the whole process. This is not needed any more, because `MnPrint` has had its own levels since 2020. [rootlevel.cxx](rootlevel.cxx)
- **iminuit.** Minuit2 logs the run time from destructors. If Python's `print` raises there, for example after Ctrl-C or with a closed pipe, C++ calls `std::terminate`. [destructor.py](destructor.py), [interrupt.py](interrupt.py)
- With the ordinary Python and its global lock, iminuit writes whole lines.

## Other packages

| Package | What it hands back | Worth taking |
|---|---|---|
| SciPy | `OptimizeResult` with `success`, `status`, `message` | The text is part of the result and the caller decides whether to print it. The status numbers differ between methods |
| lmfit | `success`, `aborted`, `errorbars`, `message` | "Did the fit work" and "are there errors" are separate. Minuit2 has this |
| NLopt | One result code, positive for success and negative for failure | A code for "limited by rounding" (`NLOPT_ROUNDOFF_LIMITED`), which Minuit2 only prints |
| Ceres | `Solver::Summary`: termination type, message, iterations, times, a short and a full report | A small enum with a clear meaning. The full summary does not fit: Minuit2 has the iteration states already |
| Optim.jl | `termination_code`, one enum with about 20 reasons | The best model for `FunctionMinimum`. It reports a failed line search before it looks at the change of the values, because no change would look like convergence |
| Stan | Return code and a function that gives the text | Codes for the reason of convergence, too |
| NativeMinuit.jl | Number of NaN results per fit, a flag if the matrix was changed, partial contours | The count of NaN results. A partial contour is marked as valid there, which is misleading |
| minuit2-rs | A flag "not proven to be a minimum" | An explicit flag for "accepted, but below the usual standard" |

None of them reports through messages only. What does not fit Minuit2: one result class for all algorithms, exceptions for a failed fit, and a callback for logging next to the existing `MnPrint::Impl`.

## Proposal

| Condition | Today | Proposed |
|---|---|---|
| Matrix shifted by `MnPosDef` | warning, status "accurate" | status "made positive definite" |
| Negative EDM of the seed | start point returned as valid | drop the covariance and fit, and never call such an EDM valid |
| Failed fit in RooFit | −1 | code of the minimizer |
| Why MINOS found no crossing | invalid | enum in `MnCross`, forwarded by `MinosError` |
| Why a contour stopped | fewer points | enum in `ContoursError` |
| MIGRAD accepted an EDM above the goal | warning | one enum "why MIGRAD stopped" in `FunctionMinimum` |
| Parameter with a second derivative of zero | text | index in `MinimumError` |
| Failed MINOS or incomplete contour in iminuit | flag or fewer points | flag and a Python warning |
| Minuit2 messages as Python warnings | prototype | no. 5 % of good MIGRAD and 6 to 18 % of good MINOS calls would warn |
| Comparison of gradients in HESSE | warning, always | debug |
| "UP value has changed" in `MnMinos` | warning | debug |
| "No improvement in line search" | warning | debug, but only after the reason MIGRAD stopped is available |
| `gErrorIgnoreLevel` | changed in each fit | not touched |
| Everything else | | stays |

The levels keep their meaning: error at 0, warning at 1. Nothing is renamed or removed, and all new data is additional.

**Order for ROOT:** `shift-status`, `edm-reseed`, `minimizer-print-level`, `roofit-failed-fit-status`, `cross-status`, `contour-status`, reason MIGRAD stopped, `hesse-gradient-debug`, parameter in `MinimumError`. `print-whole-lines` and `roofit-get-print-level` are independent of the rest.

**Order for iminuit:** `print-errors-raise`, `minos-warnings`, `contour-incomplete`. The new enums can be shown in `MError` and `FMin` after the next Minuit2 update.

### Existing local ROOT branches

| Branch | Verdict | Reason |
|---|---|---|
| `shift-status` | adopt | Corrects the wrong "accurate". The [comparison of 252,000 fits](../../audit-2026-12-31/independent/README.md) changes 26 records, all from covariance status 1 to 2, and no number |
| `diagonal-shift` | drop | Earlier version, it also changes the steps of MIGRAD |
| `posdef-correction` | drop | 190 lines for the size of the correction. The status is enough |
| `edm-reseed` | adopt | Not on the list of this review, but it solves the case above: the fit now finds the minimum. It includes `invalid-edm` |
| `invalid-edm` | drop | Corrects the wrong "valid", but alone it [loses nine accurate contours and one MINOS interval](../../audit-2026-12-31/independent/README.md) of 252,000 fits |
| `cross-status` | adopt | Replaces four flags by one enum and keeps the old functions |
| `contour-status` | adopt | Same idea, needed to explain a partial contour |
| `migrad-status` | simplify | One enum instead of two enums and two flags |
| `hesse-gradient-debug` | adopt | The text is printed for every right gradient, too |
| `migrad-line-search-debug` | wait | At level 1 this is sometimes the only sign of a wrong gradient |
| `fit-diagnostics` | drop | It is the sum of the two before |
| `contour-print-level` | drop | Replaced by `minimizer-print-level`, which covers all functions. It also hid the errors of a contour at level 0 |
| `seed-evaluated` | wait | Would tell whether the start was moved. No caller yet |
| `seed-start` | drop | Replaced by `seed-evaluated` |

## Patches

| Patch | Change |
|---|---|
| [root-minimizer-print-level](patches/root-minimizer-print-level.patch) | Restore the print level also after an exception, use it for contours, leave `gErrorIgnoreLevel` alone |
| [root-print-whole-lines](patches/root-print-whole-lines.patch) | Lock while a message is written, standalone only |
| [root-roofit-failed-fit-status](patches/root-roofit-failed-fit-status.patch) | Keep the code of the minimizer if a fit fails |
| [root-roofit-get-print-level](patches/root-roofit-get-print-level.patch) | `getPrintLevel()` returned the level plus 2 |
| [iminuit-print-errors-raise](patches/iminuit-print-errors-raise.patch) | Raise an exception from `print` where it is safe, write each message in one piece |
| [iminuit-minos-warnings](patches/iminuit-minos-warnings.patch) | Warn if MINOS fails, and correct the description of `MError` |

Each of them has a test that fails without the change.

**Checks**, on macOS arm64 and Linux x86-64:

| | macOS | Linux |
|---|---:|---:|
| Standalone Minuit2 with the four ROOT patches and `shift-status`: unit tests in Release and with assertions and AddressSanitizer, CTests | 33, 33, 14 pass | 33, 33, 14 pass |
| ROOT with RooFit, the same five together: tests that pass, as on the reference | 720 of 721 | 724 of 725 |
| iminuit `print-errors-raise` | 1056 pass | 1057 pass |
| iminuit `minos-warnings` | 1051 pass | 1052 pass |

- `testHistFactory` fails with and without the patches.
- On Linux, AddressSanitizer ran without the leak check, because of the known leak that [#24879](https://github.com/root-project/root/pull/24879) fixes.
- The five new tests in ROOT fail against the reference sources, checked in the macOS build.
- The ROOT patches were built together and not one by one in the full build. None of the new patches changes a number of a fit, so the 252,000 fits were not repeated.

## What needs a redesign

- **Where a message comes from.** `MnPrint::Impl` is a static function that gets only the level and the text. It does not know the fit. A program can separate the messages of two fits by thread, but not two nested fits in one thread.
- **Print levels per fit.** `MnPrint` objects are created deep in the code and take the level of the thread. A level that belongs to one minimizer would have to be passed through all classes.
- **Text on `std::cout`.** `Minuit2Minimizer` prints its own report to `std::cout` in many pieces and changes the precision of the stream. In several threads this is mixed and a data race. Sending it through `MnPrint` would solve it, but changes the output that users see and that tests compare.
- **History of a fit.** Which steps were repaired or repeated is only in the text. A complete record would be a new part of the interface, without a known caller.

## Run it

```sh
bash build.sh conditions STANDALONE_BUILD ROOT_SOURCE && ./conditions
bash build.sh threads STANDALONE_BUILD ROOT_SOURCE && ./threads levels
./threads lines 2> lines.txt; python3 lines.py lines.txt
bash build-root.sh rootlevel ROOT_BUILD && ./rootlevel
bash build-root.sh roofit ROOT_BUILD && ./roofit
python conditions.py; python interrupt.py; python threads.py
python destructor.py "Done after"
```
