# Memory errors and undefined behaviour in Minuit2

A sweep of ROOT Minuit2 with sanitizers, a hardened standard library, static analysis and a manual audit, on 2027-01-01. Reference: [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2), alone and with all changes of the [contribution log](../../contributions/README.md) that are open or queued.

**Ordinary fits are clean.** No memory error, no uninitialised number and no race between independent fits in the unit tests, the CTests and the [fit corpus](../../validation/README.md) (252,000 fits per tree with the hardened library, 63,000 with AddressSanitizer).

**21 defects in rarely used paths**, all still there with the open and queued changes. Eleven happen although the caller did nothing wrong. Ten need a mistake of the caller or an extreme size, and then read or write out of bounds without a message, because only an `assert` checks the input and ROOT is built without assertions.

**Fourteen fixes are prepared**, each with a test: see [the ROOT queue](../../contributions/root-queue.md#memory-errors-found-by-the-sweep). They cover findings 1 to 6, 8, 9, 11 to 16, and 18 and 19 where they go through the ROOT interface. Not fixed yet: 7 (only its crash), 10 (by design, needs a sentence in the documentation), 17, 20, 21, the unknown name of 19, MINOS for a fixed parameter and a covariance that is too small when the core classes are called directly, and the start covariance with a fixed parameter. What modern C++ would and would not have prevented is in [Modernising Minuit2](../modernisation/README.md).

The sweep stopped early. What did not run is listed at the end.

## Findings in correct use

Paths are relative to `math/minuit2`. "Found by" names the parts of the sweep that found it independently: S static analysis and audit, M sanitizers on macOS, L sanitizers on Linux.

| # | What happens | Where | When | How often | Found by | Program |
|---:|---|---|---|---|---|---|
| 1 | MINOS and contours read past an array of three | `src/MnFunctionCross.cxx:438-481` | a function value is exactly minimum + `Up`: clipped (robust) losses, rounded functions, or a constant of 10¹³ or more | rare. 0 of 1.06 million parabola steps in the fit corpus, 155 of 58,365 with clipped losses | S, M | `r25c_minos_case` |
| 2 | FUMILI uses two destroyed temporaries. Crashes in a plain `-O2` build on Linux | `src/FumiliGradientCalculator.cxx:79` | print level 3 or higher | every such fit | S, M, L | `r01_fumili_debug` |
| 3 | The next fit uses a deleted trace object and crashes, also without sanitizer | `src/Minuit2Minimizer.cxx:590` | `Minuit2Minimizer`: a fit with print level 100 or 10000 to 19999, then another at a different level | rare | S, M | `r02_trace` |
| 4 | The text plot writes outside its line buffer and crashes | `src/mnbins.cxx:81`, `src/mntplot.cxx:142-167` | printing a contour or `MnPlot` if x is more than about 5·10⁷ times its range, such as a time stamp, or contains NaN or infinity | rare | S, M, L | `r05_plot_large_x`, `r05b_print_contour`, `r05c_plot_inf` |
| 5 | `MnEigen` of an empty covariance writes to address 0 | `src/MnMatrix.cxx:432` | after SIMPLEX or a failed fit | rare | S | `r03_eigen_empty` |
| 6 | `MnMinos(fcn, migrad())` and `MnContours` keep a reference to a temporary | `inc/Minuit2/MnMinos.h:67`, `MnContours.h:68` | the object is created in one line and used in the next | rare, easy to write by accident | S | `r04_temporary_minimum`, `r04b_temporary_contours` |
| 7 | MIGRAD with an FCN written for FUMILI crashes: its gradient is a cache that is empty at first | `inc/Minuit2/FumiliFCNBase.h:98` | the same FCN for both minimizers | rare | S | `r14_fumili_fcn_migrad` |
| 8 | A Hessian or gradient of the wrong length from the user is accepted and read past its end. A fit can be valid with a wrong error | `src/AnalyticalGradientCalculator.cxx:82-91`, `:34` | the user returns the packed triangle, or only the free parameters | rare | S, M | `r15_packed_hessian`, `r16_short_gradient` |
| 9 | Threads that call the getters `DefaultMinimizerAlgo` and `DefaultMinimizerType` for the first time race on a global string, which the getters write. The type getter takes a lock in ROOT and none in the standalone build | MathCore `MinimizerOptions.cxx:85-113` | several threads that each create their first `Minuit2Minimizer` | rare, mainly the standalone build. ThreadSanitizer ended every run on Linux and reported nothing in three runs on macOS | L | `threads` |
| 10 | HESSE on a copy of a `FunctionMinimum` changes the original, because copies share their data. With one copy per thread it is a race | `inc/Minuit2/FunctionMinimum.h:65` | copies of a result | rare. This is how the class is designed | L | `threads` |
| 11 | `assert(false)` ends the program | `src/NegativeG2LineSearch.cxx:108` | the Hessian function of the user returns `false` and the start curvature is not positive | exotic, only with assertions | M | |

Finding 1 almost never gives a wrong error. Of 866,000 MINOS sides with known profiles, 4,917 hit the case: 4,832 failed and 85 were valid, one of them off by more than 10 % of `Up`. There was no hit in 462,198 sides of smooth functions.

## After a mistake of the caller, or at extreme sizes

| # | What happens | Where | Found by | Program |
|---:|---|---|---|---|
| 12 | `SetHessianFunction` and `SetSecondDerivativeAlwaysVanishesFunc` after `SetFCN` with an own class write outside the object: the cast is not checked | `src/Minuit2Minimizer.cxx:408,417` | S, L | `r18_hessian_cast` |
| 13 | `Scan` accepts the index after the last one (`>` for `>=`). With 0 points it starts about 4 billion function calls | `src/Minuit2Minimizer.cxx:1115` | S, M, L | `r09_scan_index` |
| 14 | MINOS or a contour for a fixed parameter reads past the covariance. `GetMinosError` checks this, `Contour` does not | `src/MnMinos.cxx:158` | S, M, L | `r08_contour_fixed`, `r08b_minos_fixed` |
| 15 | MINOS after `ReleaseVariable` without a new fit, and wrong indices or sizes in MINOS, contour and `SetCovariance`, read out of bounds. The errors can come back as valid | `src/Minuit2Minimizer.cxx` | M, L | `linux_findings` |
| 16 | "Wrong FCN type; try to use default minimizer", then a crash: the returned state has no parameters | `src/FumiliMinimizer.cxx:57` | S | `r06_wrong_fcn_fumili` |
| 17 | Releasing a constant parameter adds it to one list and not to the other | `src/MnUserTransformation.cxx:381` | S | `r07_release_const` |
| 18 | Two parameters with one name: the result has fewer parameters, reads go past the end | `src/Minuit2Minimizer.cxx:674,724` | S | `r10_same_name`, `r10b_setname` |
| 19 | Only an `assert` checks an unknown name, a covariance or errors shorter than the parameters, or fewer variables than the function has | `src/MnUserTransformation.cxx:526`, `src/MnUserParameterState.cxx:304` | S, M | `r11_unknown_name`, `r12_small_cov`, `r30_short_errors` |
| 20 | Double free if memory runs out during the copy assignment of a vector or matrix. The sibling of [#24879](https://github.com/root-project/root/pull/24879) | `inc/Minuit2/MnMatrix.h:475,862` | S | `r13_bad_alloc` |
| 21 | Integers too small for many parameters: the MINOS call limit wraps from 748 parameters, the matrix size from 65,536 | `src/Minuit2Minimizer.cxx:975`, `src/MnMinos.cxx:114`, `inc/Minuit2/MnMatrix.h` | S | `r29_many_parameters`, `r27_size_overflow` |

Not a memory error, found on the way: a start covariance for all parameters while one is fixed loses its last row instead of the fixed one (`src/MnUserParameterState.cxx:293`, `r28_cov_fixed`).

Already fixed by open or queued changes: the lost storage when a matrix is moved ([#24879](https://github.com/root-project/root/pull/24879)), the endless loop and out-of-bounds access with analytical derivatives ([#24888](https://github.com/root-project/root/pull/24888)), a second out-of-bounds read in MINOS at `MnFunctionCross.cxx:362` ([minos-linear-profile](../../contributions/root-queue.md)), and function calls lost in the counter with the OpenMP gradient.

## What ran

| Part | Tools | Workload |
|---|---|---|
| Static | clang-tidy 22 and 23, Clang static analyzer, gcc 16 warnings and `-fanalyzer`, and reading every class that owns memory and every index conversion | 78 files |
| macOS arm64 | AddressSanitizer with UndefinedBehaviorSanitizer at `-O0` and `-O2`, libc++ in its strictest hardening mode, an integer and float pass | unit tests, CTests, 252,000 corpus fits per tree with hardening, 63,000 with AddressSanitizer, the [call matrix](../function-calls/README.md), 7,000 to 8,000 random uses per tree and build |
| Linux x86-64 | gcc with the checked library, gcc and clang with address, undefined-behaviour and leak checks, ThreadSanitizer, MemorySanitizer without an instrumented standard library, runs with pattern and zero initialisation | unit tests, CTests, call matrix, 487 rare-call cases, 6,300 fits; 21 thread cases; 900 fits under MemorySanitizer |

**The tools found little.** About 1,000 warnings from clang-tidy, the static analyzer and gcc pointed to two of the 21 (5 and 8). The sanitizers found what the programs reached: 1 to 4 and the checks of 12 to 15. Reading the code found the rest.

Noise, not worth chasing again: comparisons of floats with zero (50), narrowing of sizes to `unsigned` (about 340), "special members missing" for classes with a virtual destructor (36), pointer arithmetic on a null pointer with no free parameter (formally undefined, harmless).

## Second run on Linux, with the fixes

The open Linux passes ran in the afternoon, on the reference, with the open and queued changes, and with the fourteen fixes.

- **No regression from the fixes.** Every report with the fixes is also there without them, and all 252,000 corpus fits print identical lines.
- **No uninitialised number in ordinary fits.** MemorySanitizer with an instrumented libc++ reports nothing in the unit tests, CTests, the call matrix and fits of all three trees.
- **Independent fits in threads are clean:** the corpus in 8 threads of one process, 12,000 fits per tree, under ThreadSanitizer. The race of finding 9 is gone with its fix: 30 of 30 runs are clean, 26 of 30 aborted or reported a race before.
- **AddressSanitizer on all 12,000 functions** (252,000 fits) with the fixes: no report. No division by zero and no float cast out of range in the corpus.
- **One fix was incomplete.** After a refused fit with too few variables, `Errors()`, `CovMatrix`, `GetCovMatrix`, `GetHessianMatrix` and `GlobalCC` of `Minuit2Minimizer` still read past the end, and ROOT's fitter calls `Errors()` at that point. The fix now covers these accessors, too.
- **Finding 14 is reached by the fit panel of ROOT:** its contour tab also offers fixed parameters. RooFit and RooStats do not reach it.

Two numerical problems turned up, not memory errors, in all three trees and both rare: MIGRAD with a start covariance and a value exactly on its limit returns a NaN EDM and an invalid fit, and `Invert` of a matrix with a zero on the diagonal returns NaN and reports success (`src/MnMatrix.cxx:34`).

## Not done

- Valgrind. ThreadSanitizer with the open and queued changes.
- `TMinuit2TraceObject`, the MPI code and the unused line searches were only read. RooFit was not built.
- Fuzzing of parameter setups, and a coverage report of the tests of Minuit2.

## Run a program

```sh
bash validation/prepare.sh /path/to/root /path/to/scratch
cd /path/to/scratch
bash /path/to/notes/memory-sweep/build.sh base r02_trace r25c_minos_case
SAN=thread ARGS=options-getters EXTRA=math/minuit2/src/GradientCalculator.cxx \
    bash /path/to/notes/memory-sweep/build.sh base threads
```

`build.sh` builds Minuit2 with the sanitizers, then each program, and prints the first report. `linux_findings.cxx` takes the number of a case, 1 to 7, in `ARGS`. `threads.cxx` takes the name of a case: `options-getters` is finding 9, `copied-minimum-hesse` finding 10. The reference leaves `GradientCalculator.cxx` out of the standalone library, so `EXTRA` adds it.
