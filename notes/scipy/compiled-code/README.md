# Memory errors and undefined behaviour in the compiled code of scipy.optimize

A sweep with sanitizers, random inputs, static analysis, leak tests and reading, on 2027-01-02. Reference: [SciPy main 9f70ac696](https://github.com/scipy/scipy/tree/9f70ac696), started on `v2.0.0rc2`. The same method as for [Minuit2](../../memory-sweep/README.md). HiGHS is not part of it.

**Ordinary use is clean.** The test suite of `scipy.optimize` (3,641 tests) runs without a report from AddressSanitizer in both trees, and 54,000 random problems gave only what is listed below.

**Twelve defects, all in `main`.** Nine small patches with tests exist for them. With the patches, the only memory errors left in 32,000 further random problems are two that SciPy already has open pull requests for.

Paths are relative to `scipy/optimize`. "Wheel" is what the release 1.18.1 and 2.0.0rc1 do. `reproduce.py <name>` shows each one.

## Findings

| # | What happens | Where | When | How often | Wheel | Name |
|---:|---|---|---|---|---|---|
| 1 | The step of `trust-krylov` is uninitialised memory. The fit stops at its start, or jumps anywhere | `_trlib/trlib_krylov.c:543` | the Hessian has no curvature along the gradient: flat or linear regions, a Huber loss, a singular Hessian | rare to common, depends on the function. 86 of 100 Huber problems fail, `trust-ncg` solves all | fails | `trust-krylov-flat` |
| 2 | SLSQP writes past its workspace | `_slsqp_py.py:510` | more equality constraints than variables, from about 20 more than variables | rare, a mistake of the caller that should give status 2. Since 1.16.0 | crash | `slsqp-workspace` |
| 3 | `leastsq`, `curve_fit`, `fsolve` and `root` hand their own workspace to the function. A kept `x` changes, and then points to freed memory | `_minpackmodule.c:106` | the function stores its argument, for example to record the fit | common to do, the numbers are garbage | wrong numbers | `minpack-kept-x` |
| 4 | The same functions write into the array that the function returned. The fit stops at its start and reports success | `_minpackmodule.c:411,554,702,842` | the function returns the same array each time | rare | wrong result | `minpack-buffer` |
| 5 | TNC ignores the strides of `scale` and `offset` | `tnc/_moduleTNC.pyx:182,194` | these options are a column of a table or a reversed array | rare | wrong result with success | `tnc-strided-scale` |
| 6 | TNC never returns, and Ctrl-C does not stop it | `tnc/tnc.c:1021` | the start contains NaN and another variable starts on an upper bound without a lower bound | rare | hangs | `tnc-nan-hang` |
| 7 | `direct` takes 20 GB for 100 function calls. A limit of 1 GB exists, but its integer product overflows | `_direct/DIRect.c:128` | `maxiter` above about 10⁸, as in "no limit" | rare | 20 GB | `direct-memory` |
| 8 | `trust-krylov` uses a row of `Q` that was never set. The step can be longer than the trust radius, up to 25 times in a test, depending on the leftover numbers | `_trlib/trlib_krylov.c:358,675` | the inner iteration hits its limit, then the step is rejected | rare, badly conditioned Hessians | wrong step | `trust-krylov-hotstart` |
| 9 | `direct` reads and writes past its lists of levels | `_direct/DIRect.c:129,679` | more than `maxiter` + 1000 variables with `locally_biased=False`; or `vol_tol=0` with many variables | exotic | crash, or a wrong "converged" | `direct-crash`, `direct-volume` |
| 10 | A `diag` that is too short is read past its end | `_minpackmodule.c:64` | `leastsq(diag=...)`, `fsolve(diag=...)` | rare, a mistake of the caller | no message | `minpack-short-diag` |
| 11 | `linear_sum_assignment` ends the process if memory runs out: a C++ exception reaches C code | `rectangular_lsap/rectangular_lsap.cpp:251` | `maximize=True` or more rows than columns, with a large matrix | exotic | abort | `lsap-memory` |
| 12 | The root finders go on after a value that is not a number, and call the function with the exception set | `_zerosmodule.c:61` | the function returns a complex number | rare, only confusing: `SystemError` in place of `TypeError` | `SystemError` | `zeros-complex` |

One leak: `direct` loses one float (32 bytes) per run that a raising callback ends (`_direct/DIRect.c:780`).

### Known in SciPy

- A gradient that is too short: [#27480](https://github.com/scipy/scipy/issues/27480), [#27481](https://github.com/scipy/scipy/pull/27481) (open). It is more than a wrong result. L-BFGS-B also **writes** past the end when its line search gives up, and 2.0.0rc1 then crashed in two of three runs (`known-short-gradient`).
- A strided gradient in SLSQP gives a wrong result with success, since 1.16.0. In the same pull request (`known-strided-gradient`).
- `isotonic_regression` of an empty array: [#25886](https://github.com/scipy/scipy/issues/25886), [#25932](https://github.com/scipy/scipy/pull/25932) (open).
- Finding 2 was reported as [#25665](https://github.com/scipy/scipy/issues/25665), which was closed without a fix. It says that inequality constraints are needed. They are not.
- Finding 4 is [#9765](https://github.com/scipy/scipy/issues/9765) (open). [#11493](https://github.com/scipy/scipy/issues/11493) is the same for `least_squares`, in Python code that the patch does not change.
- [#27016](https://github.com/scipy/scipy/pull/27016) (open) replaces `direct` with new C++ code, and would make the patch for 7 and 9 obsolete. It was not run here.

## What the patches change

| Patch | Check |
|---|---|
| `trust-krylov` (1, 8) | Huber problems solved: 14 of 100 before, 100 of 100 after. Steps worse than the exact solution by more than 1 %: for a zero Hessian 564 of 564 before, 0 after; for a diagonal of zeros and ones 482 of 565 before, 0 after |
| MINPACK (3, 4) | 1 to 2 µs more per fit of 70 µs |
| `direct` (7, 9) | 1,000 random problems give identical numbers. 20 GB becomes 0.09 GB |
| others | random problems change only where the defect was |

One weakness of `trust-krylov` stays: if the curvature along the gradient is not zero but of the size of rounding (10⁻¹⁵), the step is valid and can be far from the best one.

## What ran

| Part | Tools | Workload |
|---|---|---|
| Linux x86-64, gcc 16 | AddressSanitizer and UndefinedBehaviorSanitizer on everything in `scipy/optimize`, and a preload library that checks every array passed to BLAS and LAPACK against the same shadow memory, because OpenBLAS is not instrumented | test suite; `fuzz.py` with 18 solvers, 3,000 problems each; `slsqp_grid.py` with 1,575 combinations of sizes |
| Uninitialised memory | the same build with fresh memory filled with zeros, then with another pattern; the results must agree | 14,000 problems twice. This found 1 |
| Threads | ThreadSanitizer with free-threaded Python 3.14, independent problems in 6 to 8 threads | 4,140 problems, no race |
| Leaks | heap in use per call over 172 ways to succeed, fail and refuse input, and LeakSanitizer | one leak, see above |
| Static | gcc `-Wall -Wextra -Wconversion -fanalyzer`, clang `-Weverything` and its analyzer, and reading | 27 files. The tools found nothing |

Reading and the comparison of fill patterns found most. Of the sanitizer reports on random input, each was real.

## Coverage of the C code

Lines reached (gcov, `COV=1`), by the test suite of `scipy.optimize` and by 1,000 random problems per solver. Most files are at 80 % or more. The exceptions:

| File | Suite | Random problems | Not reached by the suite |
|---|---:|---:|---|
| `_trlib/trlib_eigen_inverse.c`, `trlib_quadratic_zero.c` | 0 % | 97 %, 82 % | the hard case of the trust region |
| `_trlib/trlib_tri_factor.c` | 38 % | 49 % | the hard case; the rest is for features SciPy does not use |
| `_trlib/trlib_krylov.c` | 55 % | 82 % | the Lanczos phase, where finding 1 is |
| `_direct/DIRect.c`, `DIRsubrout.c` | 72 %, 73 % | 73 %, 74 % | logging and hidden constraints, switched off in SciPy |
| `src/minpack.c` | 79 % | 82 % | `LMSTR`, `CHKDER`, not used |
| `src/lbfgsb.c` | 89 % | 93 % | 36 lines of the fallback in `subsm` were reached by neither |

## Harmless, not worth chasing again

- `vendored biteopt.h:1197,1321,1538`: conversions of large floats to `int64` and overflow of signed integers. Formally undefined, in third-party code.
- `infodict` of `leastsq` and `fsolve` holds uninitialised arrays after "Improper input parameters".
- `trlib_krylov.c:450,680` compare a pointer with a number. The code after it is not reached from SciPy.
- `LMSTR` in `src/minpack.c` is not used, and would be wrong.
- `group_columns` gives different groups each time with `order=None`. That is by design.
- SLSQP with no variables prints "On entry to DGEMV parameter number 6 had an illegal value".
- Integer sizes: the Jacobian of `leastsq` above 2³¹ numbers (16 GB), and L-BFGS-B above 10⁸ variables. Read only.

## Not done

- No ThreadSanitizer run of the root finders with a raising callback: the tool stops at `longjmp`. No threads that share one object.
- No MemorySanitizer, no Valgrind. Sanitizers ran on Linux only.
- Cython code was instrumented, but only `_trlib`, `_moduleTNC`, `_bglu_dense`, `_group_columns` and `givens_elimination` were read. `cython_optimize` was not fuzzed.
- COBYLA and COBYQA are Python code now. Only their use was fuzzed.

## Run it

```sh
git clone --recurse-submodules https://github.com/scipy/scipy.git
mkdir scratch
bash build.sh scipy scratch asan                      # about 5 minutes on 14 cores
bash run.sh scratch asan fuzz.py run all 0 1000       # NEW=1 leaves out the known inputs
python fuzz.py summary                                # the distinct reports
python reproduce.py                                   # with any SciPy, no build needed
```
