# scipy.optimize and lmfit, compared with MINUIT

iminuit wraps `scipy.optimize.minimize` as `Minuit.scipy`. This is an audit of SciPy's local minimizers and least-squares fitters, of lmfit, and of that wrapper, with MINUIT's MIGRAD as the reference. It started on 2027-01-01 and is in progress.

Nothing here has been sent to SciPy, lmfit or iminuit. SciPy does not accept descriptions, issues or comments written by AI, so these pages hold facts only: reproducers, causes, measurements and patches.

SciPy versions: 1.18.1 (stable) and 2.0.0rc1. SciPy 2.0 is at its second release candidate, so every proposal is a bug fix, a deprecation that could start in 2.1, or a breaking change for a later major version.

## Parts

| Part | State | Main result so far |
|---|---|---|
| [The minimizers of `minimize`: robustness, scaling, results](minimize/README.md) | done, checked | 11 bugs with patches and tests. L-BFGS-B can report success far from the minimum if the function returns infinity outside its domain. Stopping rules depend on the units of function and parameters. `hess_inv` is not a covariance matrix |
| [The wrapper `Minuit.scipy`](wrapper/README.md) | done, checked in part | Counters and the valid flag are right. The errors after a fit are off by 0.5 %, in bad cases by 20 to 40 %, and are called accurate. A reached call limit is not reported. Six fixes are prepared |
| [Call counts `nfev`, `njev`, `nhev`](../scipy-calls/README.md) | done earlier | `njev` is missing for TNC, `nhev` is wrong for five methods. Three patches |
| [Are the core algorithms implemented correctly?](core-methods/README.md) | done, checked | The unconstrained iterations are right. With bounds or constraints, four methods and trust-constr report success at a wrong point: COBYLA with an equality that fixes a variable (69 of 100 wrong), SLSQP with bounds and large gradients (likelihood fits with 1e7 events), trust-constr at a bound, Powell with bounds and small parameters, Nelder-Mead with bounds (9 to 14 %). 14 findings, 11 with a patch |
| [Sanitizers and fuzzing of the compiled code](compiled-code/README.md) | done, checked in part | 12 defects, 9 with a patch. `trust-krylov` steps with uninitialised memory when the Hessian has no curvature along the gradient. SLSQP overflows its workspace with about 20 more equality constraints than variables. `leastsq` and `fsolve` hand their own workspace to the user function. TNC can hang on a NaN start. SciPy's own test suite is clean under the sanitizers |
| [`least_squares`, `curve_fit`, `leastsq`, and lmfit](least-squares/README.md) | done, checked | For a plain chi-square fit without limits `curve_fit` needs a quarter of MIGRAD's calls and is right more often on the NIST problems (49 against 39 of 54). With limits it changes the method: then units matter and wrong results are reported as success. `dogbox` reports success at a point that is not a minimum in 1 to 2 % of problems with limits. Six patches for SciPy, one for lmfit. [What iminuit could learn](least-squares/lessons.md) |
| Benchmark: SciPy methods, lmfit and MIGRAD on many problems, and "which minimizer when" | running | |
| [Existing benchmark collections](collections/README.md) | done | No published comparison of MINUIT with SciPy and least-squares solvers on a large set of fits was found. One loader now gives 463 problems with checked minima from CUTEst, Moré-Wild, Cartis-Roberts and real neutron and muon data. FitBenchmarking gives MINUIT a first step of 1e-12 for start values that are zero or negative |
| [Open pull requests, run against the development branch](pull-requests/README.md) | done, one verdict checked again | All 79 open pull requests: 59 run or checked against the code, 20 read only. 24 are ready, 26 are correct with something missing, 3 are wrong, 11 need a design decision, 4 are superseded, 11 are stale. Each verdict comes with the command that shows it |
| [SciPy's submission checklist, applied to our patches](checklist/README.md) | done | A checklist from SciPy's contributor pages, and 53 patches rebased onto the development branch. All code patches but two were built from source and tested alone on macOS: the new test fails without the fix, all `optimize` tests pass with it. 11 are ready to send first, 24 more are ready, 11 need work or a decision, 7 should wait for open pull requests of others |
| [Documentation and test coverage of `optimize`](docs-coverage/README.md) | done, checked in part | **L-BFGS-B, the default method with bounds, reports success at a point that is not the minimum**: two parameters, a convex function, `x >= 0`, f = 0.870 where the minimum is 0.4375. On random convex problems in a box, 14 of 2,000 are wrong at a condition number of 1e3. Patch with test. 20 wrong statements in the documentation, 11 patches. Python coverage 92 % of lines; the C files of L-BFGS-B, TNC and MINPACK have 11 to 22 % of lines untested |
| [SciPy's open issues and pull requests for `optimize`](tracker/README.md) | done, checked in part | All 148 issues and 79 pull requests are indexed. Few old issues are fixed: 3 can be closed with proof, 64 still reproduce, 54 have an open pull request. 40 pull requests have no comment from a maintainer, so review time is what is missing |

## Leads for MINUIT

- On convex functions in a box, where the minimum is known, MIGRAD reports valid fits that are far above the minimum: 24 of 2,000 at a condition number of 1e3, the worst 288 above in units of `errordef`. A second `migrad()` repairs most. Script: `docs-coverage/migrad_bounds.py`. Under investigation.
- [HESSE uses steps that are too large if it does not follow MIGRAD](../hesse-first-step/README.md). A fix is queued.
- With `errordef` below about 6e-7, MIGRAD stops too early, because of an absolute floor on the EDM goal. Rare.
- A peak of width 1.2 at a position of 1e8 gives a valid fit at a wrong point, because the first derivative step is larger than the peak. `curve_fit` fails there too. Rare.

## Changes of behaviour in 2.0.0rc1

These could still be fixed before 2.0.0 is released. Script: `regressions_2_0.py`.

| What | 1.18.1 | 2.0.0rc1 | Known |
|---|---|---|---|
| `line_search` with a scalar or 0-d `xk` and `pk` | works | `TypeError` or `ValueError` | no issue found. The documentation asks for arrays, but the reproducers of two open issues use scalars |
| `line_search` with a valid large `c1` | works | `ValueError` | issue 26386, pull request 26453 has the milestone 2.0.0 and is not in rc2 |

## What was checked independently

The 11 reproducers in `minimize/reproducers.py` were run again on SciPy 1.18.1 and 2.0.0rc1, with identical output. Of the wrapper findings, the wrong errors after a fit (1.386 for a true 1.000 on the Rosenbrock function with Nelder-Mead, marked accurate) and the unreported call limit were reproduced. The other wrapper findings rest on the audit's own tests.

Of the tracker triage, four results were run again on both releases and checked against the issue text: issue 23161 (the gradient in the example is wrong by a factor 2, and with the right one L-BFGS-B converges in 25 calls), 18772 and 23698 (fixed), and 22568 (`curve_fit` with `trf` returns errors that are too small by many orders of magnitude for badly scaled parameters, without a warning). The reproducers of the least-squares audit (`least-squares/findings.py`) and its NIST table (`nist_fits.py`) were run again, with the same numbers. All 15 reproducers of the core-algorithm audit were run again on 1.18.1. Of the compiled-code findings, ten reproducers were run again on the release builds of 1.18.1 and 2.0.0rc1 on macOS (the SLSQP crash, the `trust-krylov` step from uninitialised memory, the MINPACK workspace, the TNC stride and hang, the root finder error); the ones that need many gigabytes of memory were not. The first-step line in FitBenchmarking's controller was read in its source. The L-BFGS-B example with bounds (`docs-coverage/lbfgsb_false_convergence.py`) was run again on 1.18.1 and 2.0.0rc1, as were the counts on random problems and the `trust-krylov` failures with a quasi-Newton Hessian on 1.18.1. The documentation findings were not checked again. The most important patch, `lbfgsb-projection-descent`, was built from source and tested once more: its two new tests fail without the fix and pass with it, and all 3,635 tests of `optimize` pass. Of the pull request verdicts, one was run again: with pull request 25954, `root_scalar` with the Newton method and a complex start solves 0 of 200 random complex cubics, against 118 on the development branch.
