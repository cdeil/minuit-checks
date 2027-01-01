# Does Minuit2 tell its users what happened in a fit?

Reference: ROOT [`5a24534344`](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6), iminuit 2.34.0 and iminuit `develop` at `ab2994c5`.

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

[conditions.cxx](conditions.cxx) and [conditions.py](conditions.py) trigger the conditions. Full output: [conditions.txt](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2027-01-02/messages/conditions.txt), [conditions-python.txt](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2027-01-02/messages/conditions-python.txt).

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
- **RooFit.** `PrintLevel(-1)` is level 0 of Minuit2, and the default `PrintLevel(1)` is level 2, so the text is there. The data is not: `RooFitResult::status()` is −1 for the call limit, for a failed HESSE and for an EDM above the goal. See [roofit.cxx](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2027-01-02/messages/roofit.cxx). xRooFit restores the code by hand and says so in a comment.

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
| iminuit: Ctrl-C in a loop of fits at `print_level = 2` terminates Python, macOS / Linux | 43 / 40 of 300 | 0 of 300 |

- **ROOT.** `Minuit2Minimizer` raises `gErrorIgnoreLevel` while it runs. It is one plain variable for the whole process. This is not needed any more, because `MnPrint` has had its own levels since 2020. [rootlevel.cxx](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2027-01-02/messages/rootlevel.cxx)
- **iminuit.** An exception while printing can end Python, see [below](#from-minuit2-to-python).
- With the ordinary Python and its global lock, iminuit writes whole lines.

## From Minuit2 to Python

**Today.** A part of Minuit2 creates a message with a level. `MnPrint` compares it with the print level of the thread and builds the text only if it is needed. Then it calls one function, `MnPrint::Impl`. A front end replaces this function when it builds Minuit2. Without a front end it writes to stderr, in ROOT to the message system of ROOT. In iminuit it calls Python's `print`. iminuit does not use `logging`.

**The problem.** Minuit2 prints its run times from a destructor, in five places. If `print` raises there, for example after Ctrl-C, C++ ends the process. [interrupt.py](interrupt.py) interrupts 300 runs per row, [destructor.py](destructor.py) shows a single case:

| Python ended without `KeyboardInterrupt` | macOS | Linux |
|---|---:|---:|
| iminuit `develop`, `print_level=2` | 43 | 40 |
| with [print-never-raises](../../contributions/iminuit-prepared.md#print-never-raises), 3 setups | 0 | 0 |
| with [logging](../../contributions/iminuit-prepared.md#minuit2-logging-single) too, 10 setups with PyPy and free-threaded Python | 0 | 0 |
| with a list or a callback for the messages, Python and compiled functions | 0 | 0 |
| with [timing-messages](../../contributions/root-queue.md#timing-messages) in Minuit2 and no protection in iminuit, 4 setups | 0 | 0 |

The first is the quick fix. The last removes the cause.

### Proposal for iminuit

1. **Facts are data.** Whether a fit worked, and why not, is on the result: `m.valid`, `m.fmin`, `m.merrors`. A program never has to read a message.
2. **Messages are for people.** They go to the Python logger `"iminuit"`. `print_level` works as today and is one handler of this logger. iminuit itself does not print.
3. **The messages of one fit as a list**, if you need them: `capture_messages`.

```python
m.migrad()                                       # nothing is shown

m.print_level = 1                                # show warnings, also in a notebook
m.migrad()

logging.getLogger("iminuit").setLevel("INFO")    # everything into the log of the program,
                                                 # also from fits inside of other packages

with capture_messages("INFO") as messages:       # the messages of this fit as a list
    m.migrad()
```

Part 2 is [minuit2-logging-single](../../contributions/iminuit-prepared.md#minuit2-logging-single) and part 3 is [minuit2-message-capture](../../contributions/iminuit-prepared.md#minuit2-message-capture). Both are built and tested.

**Five designs compared**

| | `logging` | Callback on the fit | Always a list on the result | List from a `with` block | Python warnings |
|---|---|---|---|---|---|
| Nothing shown by default | yes | yes | yes | yes | no, good fits would warn |
| Everything of one fit | a handler class, 8 lines | one line | one line | `with` block | `catch_warnings` |
| Into the log of a program | one line | one line per fit object | a loop | a loop | one line |
| Fits in threads | records have the thread name | one callback per object | one list per object | one list per thread | not safe by default |
| Fits inside of other packages | **yes** | no | only if they return the object | **yes** | yes |
| Tells which fit sent it | thread only | yes | yes | the `with` block | no |
| Cost if not used | 0.2 µs per algorithm call | the same | **9 times slower for a fit with many NaN** | the same | like a list |
| Verdict | **recommended** | not pursued: a lambda cannot be pickled, and copies share it | not pursued | **small addition** | not pursued: 5 % of good MIGRAD and 6 to 18 % of good MINOS calls would warn |

**How many messages still carry a fact that is not on a result?** Of the 117 warnings and errors:

| | Today | With the [ROOT queue](../../contributions/root-queue.md) |
|---|---:|---:|
| Also available as data | 48 | 66 |
| Noise | 22 | 22 |
| Good to know, not or only partly as data | 24 | 23 |
| **Important, not or only partly as data** | **23** | **6** |

Of the 6, three concern iminuit: which parameter made HESSE fail, and two for second derivatives from the user that fail. So messages do not need an elaborate interface. The right column is from reading the changes, not from a run.

**Details of the logger**

| Question | Choice | Reason |
|---|---|---|
| How many loggers? | one | one level to set, and to check before a fit |
| Select a part of Minuit2 | `funcName` of the record, for example `MnHesse` | a standard field for filters |
| Default level | `ERROR` | good fits send warnings, see the next table |
| `print_level` and a lower logger level together | a message appears twice, on stdout and in your handler | two outputs were asked for |
| Error in a filter or handler | reported by Python, the fit goes on | it must not reach the destructor |

At least one message at level warning, of 300 good fits each ([noise.py](noise.py)):

| | `migrad` | `hesse` | `minos` |
|---|---:|---:|---:|
| Straight line, least squares | 0 | 0 | 300 |
| The same with a gradient | 300 | 0 | 300 |
| Gaussian, unbinned | 33 | 0 | 26 |
| Rosenbrock function | 0 | 0 | 0 |

One `migrad()` with a trivial function on Linux. The second fit calls the function at many points where it is NaN:

| | Good fit, 59 calls | Many NaN, 430 calls |
|---|---:|---:|
| today | 29 µs | 113 µs |
| list or callback, not used | 29 µs | 113 µs |
| level `WARNING`, list / callback | 30 / 29 µs | 1,049 / 1,118 µs |
| level `INFO` | 78 / 80 µs | 1,222 / 1,325 µs |
| level `DEBUG` | 334 / 358 µs | 2,175 / 2,355 µs |

With logging at its default level, a call of the function takes 486 ns in place of 484 ns. `print_level=2` gets slower: 53 in place of 25 µs for a small fit. Eight threads wrote 42,240 records without a broken line or a deadlock, with and without the global lock.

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

These changes are prepared as [covariance-accuracy](../../contributions/root-queue.md#covariance-accuracy), [negative-seed-edm](../../contributions/root-queue.md#negative-seed-edm), [roofit-fit-status](../../contributions/root-queue.md#roofit-fit-status), [message-output](../../contributions/root-queue.md#message-output) and [search-status](../../contributions/root-queue.md#search-status) for ROOT, and as [minos-warnings](../../contributions/iminuit-prepared.md#minos-warnings) and [minuit2-logging-single](../../contributions/iminuit-prepared.md#minuit2-logging-single) for iminuit. Their tests and the verdicts on older variants are in the [Git history](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2027-01-02/messages).

## What needs a redesign

- **Where a message comes from.** `MnPrint::Impl` is a static function that gets only the level and the text. It does not know the fit. A program can separate the messages of two fits by thread, but not two nested fits in one thread.
- **Print levels per fit.** `MnPrint` objects are created deep in the code and take the level of the thread. A level that belongs to one minimizer would have to be passed through all classes.
- **Text on `std::cout`.** `Minuit2Minimizer` prints its own report to `std::cout` in many pieces and changes the precision of the stream. In several threads this is mixed and a data race. Sending it through `MnPrint` would solve it, but changes the output that users see and that tests compare.
- **History of a fit.** Which steps were repaired or repeated is only in the text. A complete record would be a new part of the interface, without a known caller.

## Run it

[conditions.py](conditions.py), [interrupt.py](interrupt.py), [threads.py](threads.py) and [destructor.py](destructor.py) need only iminuit (`noise.py` and the `log` modes of `interrupt.py` need the logging branch). Build the C++ programs against the standalone library of [validation](../../validation/README.md):

```sh
bash "$scripts/probe.sh" base conditions.cxx conditions && ./conditions
bash "$scripts/probe.sh" base threads.cxx threads && ./threads levels
```
