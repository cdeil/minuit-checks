# Newer minimizers against MIGRAD

2 January 2027, Linux x86-64. Experiment 8 of the [literature survey](../literature/README.md#seventeen-experiments-ranked-by-expected-benefit), widened to all packages that the survey names and that install with a wheel: fides, DFO-LS, Py-BOBYQA, Powell's methods from PDFO, Ceres and GALAHAD. Measured with the harness, the rules and the fits of the [benchmark](../scipy/benchmark/).

The numbers of six rows of the first two tables were counted a second time from the raw rows with a separate program, and agree.

## Result

- **No new package beats MIGRAD as a general method on the 620 corpus fits with default settings.** MIGRAD with strategy 1 solves 83 % without and 92 % with limits. fides with BFGS solves 72 % and 87 %, and 74 % and 92 % if its numerical gradient uses a relative step.
- **For sums of squares, `least_squares` with `x_scale="jac"` stays the best choice.** On the published problems GALAHAD `bnls` (83 % and 75 %) and DFO-LS (78 % and 75 %) solve more than MIGRAD (76 % and 57 %), but fewer than SciPy (87 % and 78 %).
- **The derivative-free packages fail mostly because of parameter units.** With the parameters divided by their start values, Py-BOBYQA goes from 49 % and 66 % to 81 % and 92 %, close to MIGRAD, with twice its calls. DFO-LS goes from 71 % and 87 % to 83 % and 90 %, with 0.42 times the calls of MIGRAD.
- **UOBYQA (no limits) is the best new general method**: 79 % on the corpus, and 80 % and 82 % on the published problems, where MIGRAD has 76 % and 74 %. It needs 1.2 to 1.6 times the calls.
- **For general functions with many parameters at a limit**, BOBYQA solves 89 % with 0.28 times the calls, MIGRAD 78 %. That is the same gain as with L-BFGS-B (90 %), which is already in the benchmark.
- **Ceres is fast but weak at limits.** It solves 9 of 24 corpus fits with a parameter at a limit. MIGRAD solves all 24. The other 15 end 0.01 to 0.11 too high and are reported as converged.

## The packages

| Package | What it is | Written in | From Python | Licence | Version run |
|---|---|---|---|---|---|
| [fides](https://github.com/fides-dev/fides) | Trust region with limits for general functions (BFGS, SR1) and for sums of squares. The closest newer counterpart of MIGRAD | Python | `pip install fides` | BSD-3 | 0.8.2 |
| [DFO-LS](https://github.com/numericalalgorithmsgroup/dfols) | Least squares without derivatives, made for noisy or slow functions | Python | `pip install DFO-LS` | GPL-3 | 1.6.5 |
| [Py-BOBYQA](https://github.com/numericalalgorithmsgroup/pybobyqa) | The same for general functions; the default minimizer of the cosmology code Cobaya | Python | `pip install Py-BOBYQA` | GPL-3 | 1.5.0 |
| [PDFO](https://github.com/pdfo/pdfo) | Powell's five methods without derivatives: BOBYQA, LINCOA, NEWUOA, UOBYQA, COBYLA | Fortran 77, Python interface | `pip install pdfo`, wheels up to Python 3.12 and NumPy 1 | BSD-3 | 2.2.0 |
| [Ceres Solver](https://github.com/ceres-solver/ceres-solver) | Google's least-squares library, Levenberg-Marquardt and dogleg | C++ | `pip install pyceres`, the [bindings](https://github.com/cvg/pyceres) of another group | BSD-3, bindings Apache-2.0 | 2.6 |
| [GALAHAD](https://github.com/ralna/GALAHAD) | A large library for nonlinear optimization. `bnls`: least squares with limits. `trb`: trust region with limits | Fortran, with interfaces for C, Python and Julia | `pip install galahad-optrove` | BSD-3 | 5.5.5 |
| [PRIMA](https://github.com/libprima/prima) | Powell's methods written again in modern Fortran, with corrections | Fortran, with interfaces for C and Python | no usable wheel: `prima` on PyPI is a placeholder. **Not run** | BSD-3 | |

All run from Python with a wheel, except PRIMA. SciPy's own COBYQA and `least_squares`, lmfit and MIGRAD were already in the benchmark.

**Correction, 2 January 2027, late evening: the crash of GALAHAD `trb` was our mistake.** The benchmark ran `trb` with `model = 5`, a limited-memory BFGS matrix, because its default needs exact second derivatives. GALAHAD's own [header](https://github.com/ralna/GALAHAD/blob/master/include/galahad_trb.h) marks models 5 and 6 as not yet implemented. On GALAHAD's own example they work without limits and end with a segmentation fault with limits ([program](galahad_trb_models.py)). So the rows for `trb` below say nothing about GALAHAD, and they are kept only so that the tables match the run. A fair run needs exact second derivatives or another model.

**Which defects are worth a report?** Two were reduced to short programs and reported on 2 January 2027, as GALAHAD [#886](https://github.com/ralna/GALAHAD/issues/886) and DFO-LS [#42](https://github.com/numericalalgorithmsgroup/dfols/issues/42):

- **GALAHAD `bnls` calls the residual function without end if it returns NaN.** This is the "hang" of 9 runs. After a first step to a point where the model is not defined, `bnls.solve` asks for the same point again and again, more than a million times in 8 seconds, and the iteration limit does not stop it. [Program](galahad_bnls_nan.py): a published problem with 4 parameters, 100,000 calls in under a second. Without the NaN the same program stops at the iteration limit as it should.
- **DFO-LS raises `LinAlgError: SVD did not converge`** where every other failure comes back as a status. The cause is a residual that is finite and huge, 1e162 in the [program](dfols_overflow.py) of 8 lines: its square overflows, and a matrix norm then fails. A residual of infinity is handled and gives a status.

Not for a report: models 5 and 6 of `trb` (see above), and the file `ALIVE.d`, through which two GALAHAD programs in one folder stop each other and which an option turns off. That Ceres calls 15 of 24 fits at a limit converged, 0.01 to 0.11 above the minimum, is a result of this comparison and not a defect.

## Versions

| Environment | Versions |
|---|---|
| Main | Python 3.13.15, NumPy 2.5.5, SciPy 1.18.1, lmfit 1.3.4, iminuit 2.34.0 built from the development source of the earlier runs, fides 0.8.2, DFO-LS 1.6.5, Py-BOBYQA 1.5.0, pyceres 2.6, galahad-optrove 5.5.5 |
| PDFO only | Python 3.12.14, NumPy 1.26.4, SciPy 1.17.1, lmfit 1.3.4, the same iminuit source, pdfo 2.2.0 |
| Earlier results | Python 3.14.10, NumPy 2.5.5, SciPy 1.18.1, lmfit 1.3.4, iminuit 2.34.0 (development) |

PDFO needs its own environment. Its newest wheel is for Python 3.12 and was compiled for NumPy 1. MIGRAD gives the same solved fits in both environments.

## Reproduced first

MIGRAD strategy 1, L-BFGS-B and `least_squares` trf with `x_scale="jac"`, new run against the old result files:

| Fits | Runs | Solved in one run only | Same number of calls |
|---|---:|---:|---:|
| Corpus | 1788 | 0 | all |
| Published, least squares | 2982 | 3 | all but 34 |
| Published, general | 856 | 1 | all but 1 |

The four differences are MIGRAD runs that hit the 10 second limit in one of the two runs. The tables of the [benchmark note](../scipy/benchmark/README.md) come out the same. Two kinds of entries change in the last digit: MIGRAD solves 76 % instead of 75 % of the least-squares problems without limits, and a few call ratios for general functions with limits move by 0.01 to 0.02.

## What was added, and how

All solvers run with default settings and the call limit 2000 + 1000 n. The harness counts every call, also those for derivatives.

| Name | What | Derivatives | Limits |
|---|---|---|---|
| fides BFGS, fides SR1 | trust region, quasi-Newton | two-point, absolute step 1e-8, as in BFGS and L-BFGS-B of SciPy | yes |
| fides BFGS, relative step | the same | two-point, relative step, as in trust-constr of SciPy | yes |
| fides FX | least squares: Gauss-Newton, switching to BFGS | two-point Jacobian as in `least_squares` | yes |
| DFO-LS | least squares | none needed | yes |
| Py-BOBYQA | general | none needed | yes |
| BOBYQA, LINCOA | Powell's methods from PDFO | none needed | yes |
| NEWUOA, UOBYQA | Powell's methods from PDFO | none needed | no |
| Ceres | least squares, Levenberg-Marquardt | two-point Jacobian | yes |
| GALAHAD bnls | least squares with regularization | two-point Jacobian | yes |
| GALAHAD trb | trust region with limited-memory BFGS matrix, **a model that GALAHAD marks as not yet implemented** | two-point, step 1e-8 | crashes |

Settings that are not the default, because the default could not be used:

- **DFO-LS and Py-BOBYQA** refuse limits that are closer than twice the initial radius. The radius was then set to half the smallest gap. This happened in 161 of 548 and 146 of 620 corpus fits. On the published problems it happened in at most 4 fits per set.
- **Ceres and GALAHAD** stop after 50 and 100 iterations by default. Both got the common call limit as their iteration limit.
- **GALAHAD trb** needs second derivatives by default, so it got its limited-memory BFGS matrix. That was a mistake, see the correction above. **GALAHAD bnls** got the dense linear solvers from the example of the package.

Each fit of a new package ran in its own process, so that a crash or an endless loop costs one fit.

**Not added**

- **PRIMA**: `prima` on PyPI is version 0.0, a placeholder that describes itself as PDFO. SciPy already ships the PRIMA version of COBYLA. PDFO uses Powell's original code, so the corrections of PRIMA to BOBYQA, NEWUOA, UOBYQA and LINCOA are not tested here.
- **Optimistix**: not tried. It needs functions written in JAX or callbacks, and its BFGS has no limits.
- **GALAHAD nls**: not run, because bnls covers the same problems and also takes limits.

## 620 corpus fits

Same columns as the [benchmark note](../scipy/benchmark/README.md), plus "Other minimum". Calls are geometric means relative to MIGRAD strategy 1, for the fits that both solve. MIGRAD, L-BFGS-B, COBYQA and the two SciPy and lmfit rows are for comparison.

| Method | Solved, no limits | with limits | Stopped early | Other minimum | Solved, but says no | Calls | Calls to get there | Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD, strategy 1 | 83 % | 92 % | 3 % | 8 % | 0 % | 1 | 1 | 1 |
| L-BFGS-B | 63 % | 81 % | 20 % | 7 % | 0 % | 1.4 | 1.6 | 2.5 |
| COBYQA | 62 % | 76 % | 10 % | 7 % | 2 % | 2.6 | 2.4 | 99 |
| fides BFGS | 72 % | 87 % | 10 % | 8 % | 7 % | 1.5 | 1.9 | 10 |
| fides BFGS, relative step | 74 % | 92 % | 6 % | 8 % | 3 % | 1.5 | 1.9 | |
| fides SR1 | 70 % | 87 % | 12 % | 6 % | 7 % | 1.2 | 1.4 | 7.5 |
| Py-BOBYQA | 49 % | 66 % | 7 % | 5 % | 2 % | 2.8 | 2.4 | 137 |
| BOBYQA | 61 % | 74 % | 10 % | 8 % | 1 % | 2.8 | 2.6 | 15 |
| LINCOA | 62 % | 74 % | 7 % | 10 % | 1 % | 2.7 | 2.5 | 15 |
| NEWUOA | 63 % | not supported | 10 % | 8 % | 1 % | 2.5 | 2.4 | 13 |
| UOBYQA | 79 % | not supported | 7 % | 11 % | 0 % | 1.6 | 1.5 | 12 |
| GALAHAD trb | 53 % | 0 % (crashes) | 4 % | 7 % | 11 % | 2.3 | 1.8 | |

The next rows are for the 318 and 230 fits that are sums of squares. There MIGRAD solves 85 % and 90 %.

| Method | Solved, no limits | with limits | Stopped early | Other minimum | Solved, but says no | Calls | Calls to get there | Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `least_squares` trf, `x_scale="jac"` | 86 % | 95 % | 1 % | 8 % | 0 % | 0.29 | 0.24 | 0.76 |
| lmfit | 85 % | 90 % | 4 % | 7 % | 0 % | 0.3 | 0.26 | 0.77 |
| fides FX | 82 % | 91 % | 6 % | 7 % | 3 % | 0.76 | 0.9 | 5.2 |
| DFO-LS | 71 % | 87 % | 2 % | 7 % | 2 % | 0.7 | 0.43 | 15 |
| Ceres | 81 % | 78 % | 13 % | 7 % | 0 % | 0.36 | 0.33 | 0.58 |
| Ceres, dense QR | 81 % | 78 % | 13 % | 7 % | 0 % | 0.35 | 0.33 | 0.5 |
| GALAHAD bnls | 87 % | 90 % | 0 % | 5 % | 36 % | 0.73 | 0.43 | 4.9 |

**Time** was measured separately: CPU time, one worker, every 4th corpus fit, no extra process per fit. The COBYQA and lmfit times are from the [benchmark note](../scipy/benchmark/README.md), where other work ran at the same time. The GALAHAD bnls time rests on 42 fits only, because that run hung. Typical time in the solver per function call: MIGRAD 2 µs, Ceres 12 to 15 µs, fides 90 µs, PDFO 80 to 140 µs, DFO-LS 280 µs, Py-BOBYQA 690 µs.

Py-BOBYQA is slow enough that the clock matters: 52 of its 620 corpus runs ended at 20 seconds, not at the call limit. No other new solver reached the time limit on the corpus before its call limit.

## Published problems

Entries: solved / success reported but wrong / calls relative to MIGRAD.

**No gradient given**

| Method | least squares, no limits (392 fits) | least squares, limits (122 fits) | general, no limits (98 fits) | general, limits (116 fits) |
|---|---:|---:|---:|---:|
| MIGRAD, strategy 1 | 76 % / 18 % / 1 | 57 % / 39 % / 1 | 74 % / 24 % / 1 | 78 % / 15 % / 1 |
| L-BFGS-B | 64 % / 32 % / 0.81 | 57 % / 35 % / 0.73 | 73 % / 21 % / 0.58 | 90 % / 10 % / 0.22 |
| `least_squares` trf, `x_scale="jac"` | 87 % / 11 % / 0.28 | 78 % / 18 % / 0.24 | | |
| fides BFGS | 73 % / 16 % / 1.2 | 64 % / 33 % / 0.78 | 71 % / 21 % / 0.81 | 85 % / 11 % / 0.68 |
| fides BFGS, relative step | 68 % / 20 % / 1.2 | 57 % / 31 % / 0.79 | 70 % / 21 % / 0.78 | 84 % / 12 % / 0.67 |
| fides SR1 | 70 % / 19 % / 1.1 | 61 % / 33 % / 0.95 | 68 % / 23 % / 0.74 | 81 % / 18 % / 0.5 |
| Py-BOBYQA | 54 % / 12 % / 1.3 | 40 % / 30 % / 1.4 | 64 % / 23 % / 1.4 | 80 % / 13 % / 0.37 |
| BOBYQA | 61 % / 24 % / 1.2 | 51 % / 25 % / 1.4 | 74 % / 22 % / 1.3 | 89 % / 9 % / 0.28 |
| LINCOA | 60 % / 22 % / 1.2 | 51 % / 21 % / 1.2 | 77 % / 21 % / 1.2 | 85 % / 8 % / 0.32 |
| NEWUOA | 62 % / 26 % / 1.2 | | 77 % / 20 % / 1.2 | |
| UOBYQA | 80 % / 17 % / 1.2 | | 82 % / 12 % / 1.2 | |
| GALAHAD trb | 50 % / 17 % / 0.89 | 0 %, crashes | 70 % / 13 % / 0.72 | 16 %, crashes |
| fides FX | 78 % / 18 % / 0.42 | 75 % / 23 % / 0.32 | | |
| DFO-LS | 78 % / 9 % / 0.32 | 75 % / 16 % / 0.25 | | |
| Ceres | 79 % / 20 % / 0.28 | 63 % / 33 % / 0.53 | | |
| Ceres, dense QR | 79 % / 20 % / 0.28 | 63 % / 32 % / 0.53 | | |
| GALAHAD bnls | 83 % / 8 % / 0.36 | 75 % / 9 % / 0.31 | | |

**The same runs: stopped early / solved, but says no**

| Method | least squares, no limits | least squares, limits | general, no limits | general, limits |
|---|---:|---:|---:|---:|
| MIGRAD, strategy 1 | 9 % / 1 % | 21 % / 0 % | 5 % / 0 % | 6 % / 3 % |
| L-BFGS-B | 23 % / 1 % | 18 % / 0 % | 10 % / 1 % | 4 % / 0 % |
| `least_squares` trf, `x_scale="jac"` | 1 % / 0 % | 2 % / 0 % | | |
| fides BFGS | 9 % / 14 % | 13 % / 9 % | 6 % / 2 % | 3 % / 1 % |
| fides BFGS, relative step | 13 % / 13 % | 18 % / 17 % | 7 % / 2 % | 3 % / 1 % |
| fides SR1 | 14 % / 15 % | 13 % / 7 % | 8 % / 1 % | 9 % / 2 % |
| Py-BOBYQA | 7 % / 6 % | 15 % / 2 % | 9 % / 19 % | 4 % / 0 % |
| BOBYQA | 18 % / 4 % | 6 % / 2 % | 9 % / 3 % | 0 % / 2 % |
| LINCOA | 15 % / 4 % | 5 % / 2 % | 6 % / 4 % | 0 % / 3 % |
| NEWUOA | 19 % / 3 % | | 7 % / 5 % | |
| UOBYQA | 7 % / 6 % | | 5 % / 4 % | |
| GALAHAD trb | 6 % / 4 % | | 3 % / 3 % | |
| fides FX | 8 % / 1 % | 5 % / 1 % | | |
| DFO-LS | 4 % / 13 % | 2 % / 8 % | | |
| Ceres | 9 % / 0 % | 17 % / 0 % | | |
| GALAHAD bnls | 1 % / 12 % | 0 % / 13 % | | |

**With the exact gradient** (only fides was run)

| Method | least squares, no limits (358 fits) | least squares, limits (122 fits) | general, no limits (98 fits) | general, limits (116 fits) |
|---|---:|---:|---:|---:|
| MIGRAD, strategy 1 | 79 % / 20 % / 1 | 57 % / 42 % / 1 | 76 % / 21 % / 1 | 78 % / 16 % / 1 |
| BFGS of SciPy | 84 % / 7 % / 0.55 | | 79 % / 14 % / 0.39 | |
| trust-constr of SciPy | 74 % / 12 % / 0.64 | 69 % / 24 % / 0.75 | 74 % / 17 % / 0.61 | 83 % / 9 % / 0.32 |
| `least_squares` trf, `x_scale="jac"` | 92 % / 7 % / 0.16 | 80 % / 19 % / 0.16 | | |
| fides BFGS | 81 % / 17 % / 0.57 | 67 % / 31 % / 0.5 | 70 % / 29 % / 0.35 | 84 % / 11 % / 0.24 |
| fides SR1 | 79 % / 19 % / 0.51 | 65 % / 34 % / 0.54 | 70 % / 29 % / 0.31 | 79 % / 19 % / 0.16 |
| fides FX | 82 % / 15 % / 0.21 | 73 % / 27 % / 0.21 | | |

As in the [benchmark note](../scipy/benchmark/README.md), these tables hold the problems with up to 24 parameters: 370 of the 463, without the concave and unclear ones. **The 93 larger problems were not run.** Without a gradient the [benchmark note](../scipy/benchmark/README.md) reports that half of such runs end at the time limit. Py-BOBYQA also hit the 10 second limit in 127 of its 740 runs here, so its numbers are partly a speed result.

## Where they win and where they lose

Each fit was put into classes by its best known minimum: a parameter at a limit, bad scaling (the sizes of two parameters differ by 1000 or more), a far start, and a flat direction. The tables with wins and losses for each class are in [classes.txt](classes.txt).

### What each package does better, and what worse

- **fides, BFGS and SR1.** Better: several parameters at a limit, and flat published problems, where MIGRAD stops early. Worse: bad scaling. Its matrix starts from the identity. All 12 crystal-ball fits are lost, and 24 of 48 peak fits are solved where MIGRAD solves 41. SR1 needs fewer calls than BFGS and stops early more often. The gradient step matters: the relative step solves 12 more corpus fits with limits, the absolute step solves more published least-squares problems.
- **fides FX.** The best fides variant for sums of squares. It wins on flat problems. It is still behind `least_squares` with `x_scale="jac"`, with more than twice the calls on the corpus.
- **DFO-LS.** Better: flat problems and limits in published least squares, with a quarter to a third of the calls. It rarely reports a wrong success: 9 % without limits, MIGRAD 18 %. Worse: bad scaling, where the first step of 0.1 times the largest parameter is much too big for the small ones.
- **Py-BOBYQA, BOBYQA, LINCOA, NEWUOA.** Better: two or more parameters at a limit in general functions. Worse: bad scaling, with 67 losses and 3 wins for BOBYQA on the corpus without limits.
- **UOBYQA.** It keeps a full quadratic model, so it copes better with flat directions and bad scaling than the other three. It often finds another minimum than MIGRAD: 13 of its 24 corpus wins are fits where MIGRAD ended in a higher minimum, and 17 of its 38 losses are the reverse. It supports no limits.
- **Ceres.** Better: flat problems and bad scaling in published least squares, and speed. It is the fastest method here. Worse: a minimum at a limit, and early stops, 13 % on the corpus.
- **GALAHAD bnls.** Better: early stops almost never happen. Worse: 36 % of the corpus results are right but reported as a failure, and it never returns if the model gives NaN.

### Is it the scaling? Parameters divided by their start values

Solved fits of the corpus. The README recommends this step for SciPy.

| Method | no limits (of 354) | with limits (of 266) | bad scaling (of 186) | Calls |
|---|---:|---:|---:|---:|
| MIGRAD, not scaled | 294 | 244 | 158 | 1 |
| fides BFGS | 256 → 276 | 232 → 247 | 120 → 149 | 1.5 → 1.6 |
| fides SR1 | 248 → 276 | 231 → 248 | 120 → 149 | 1.2 → 0.87 |
| Py-BOBYQA | 173 → 285 | 176 → 245 | 26 → 159 | 2.8 → 2 |
| BOBYQA | 215 → 279 | 196 → 244 | 54 → 148 | 2.8 → 1.9 |
| LINCOA | 219 → 279 | 197 → 238 | 51 → 150 | 2.7 → 1.9 |
| DFO-LS (of 318 and 230) | 225 → 264 | 200 → 206 | 123 → 158 | 0.7 → 0.42 |
| COBYQA | 220 → 277 | 201 → 238 | 58 → 148 | 2.6 → 1.7 |
| L-BFGS-B | 222 → 279 | 215 → 235 | 76 → 145 | 1.4 → 1.2 |

So scaling explains most of the losses. After it, fides and Py-BOBYQA solve as many fits with limits as MIGRAD (245 to 248 against 244), and fides SR1 needs fewer calls. MIGRAD stays ahead without limits.

### Is it the tolerance of Ceres?

Mostly not. With `function_tolerance` 1e-8 in place of 1e-6, Ceres (dense QR) solves 83 % and 79 % of the corpus instead of 81 % and 78 %. The fits with a parameter at a limit stay at 9 of 24.

## Why each solver says it stopped

Counts are runs on the corpus, and in brackets how many of them are solved.

| Solver | How it tells | Success | No success |
|---|---|---|---|
| fides BFGS | `exitflag`, a named code, and `converged` | FTOL 555 (445) | DELTA_TOO_SMALL 63 (43), limits of the harness 2 |
| DFO-LS | `flag` and message | "rho has reached rhoend" 446 (403), "objective is sufficiently small" 16 (13) | slow progress 55 (9), singular matrix 19 (0), SVD error raised as exception 8 (0), NaN 4 (0) |
| Py-BOBYQA | `flag` and message | "rho has reached rhoend" 414 (337) | call limit 85 (3), singular matrix 58 (0), time limit 52 (0), slow progress 11 (9) |
| PDFO | `status` and message, `success` | trust-region radius at its lower bound: BOBYQA 515 (404), UOBYQA 345 (280) | call limit: BOBYQA 99 (7), UOBYQA 9 (0) |
| Ceres | `termination_type` and message with the numbers | function tolerance 513 (417), parameter tolerance 31 (20), gradient tolerance 2 (2) | limits of the harness 2 |
| GALAHAD bnls | `status` number only | 0: 312 (286) | -17, step too small: 211 (198), limits of the harness 21, hung 4 |
| GALAHAD trb | `status` number only | 0: 187 (120) | -17: 99 (69), limits of the harness 70, crash 264 |

MIGRAD had 0 % "solved, but says no" on the corpus.

**Errors of the parameters** (corpus, solved fits, median / 90 % quantile): fides FX 2.3 % / 19 %, DFO-LS 2.5 % / 20 %, fides BFGS 8.1 % / factor 6, MIGRAD strategy 1 0.07 % / 8.6 %. The matrix of fides is a quasi-Newton approximation and not a covariance. The matrices of Ceres were not read.

## NaN and infinity from the function

Fits in which the function returned NaN or infinity at least once, corpus and published together: number, solved, and success reported but wrong.

| Method | Fits | Solved | Success but wrong | Behaviour |
|---|---:|---:|---:|---|
| MIGRAD, strategy 1 | 38 | 12 | 9 | calls the function with NaN parameters in 19 fits |
| L-BFGS-B | 40 | 1 | 28 | |
| `least_squares` trf, `x_scale="jac"` | 17 | 15 | 2 | |
| fides BFGS | 22 | 12 | 7 | rejects the step and shrinks. Raises an error if the start is not finite, or if its matrix overflows (4 runs) |
| fides FX | 14 | 9 | 5 | the same |
| DFO-LS | 60 | 0 | 1 | does not recover, but says so |
| Py-BOBYQA | 88 | 0 | 0 | does not recover, but says so |
| BOBYQA | 45 | 15 | 30 | replaces the value by a large number and goes on, often with a wrong success |
| LINCOA | 75 | 43 | 27 | the same |
| UOBYQA | 43 | 17 | 25 | the same |
| Ceres | 26 | 9 | 16 | goes on, often with a wrong success |
| GALAHAD bnls | 12 | 6 | 0 | |

No new package called the function with NaN parameters. Whether NaN was the reason for a failure was not checked fit by fit.

**Limits.** No new package left the limits by more than rounding. The largest excess was 1.5e-11 (LINCOA).

## Defects seen in the packages

- **GALAHAD trb** ended with a segmentation fault in 264 of the 266 corpus fits with limits and in 210 of the 238 published ones, and never without limits. This was with models 5 and 6, which GALAHAD marks as not yet implemented: our mistake, not a defect to report.
- **GALAHAD bnls** gave no answer in 4 corpus and 5 published runs, and was stopped after 55 or 35 seconds. The cause: it calls the residual function without end at a point where it returns NaN ([program](galahad_bnls_nan.py)).
- **GALAHAD** stops with status -82 if two programs run in the same folder, because both use the file `ALIVE.d`. `alive_unit = -1` avoids this.
- **DFO-LS** raises a bare `LinAlgError` in 8 corpus and 5 published runs instead of returning a status. The cause: a finite residual so large that its square overflows ([program](dfols_overflow.py)).

## Better minima found

In five published problems a new solver found a lower value than all earlier runs: HS2, ELATVIDU, freudenstein-roth-2, FLETCBV3-10 and FLETCHBV-10. In template-8 of the corpus Py-BOBYQA found a lower value only with a negative yield of -28, which is not physical and was counted as not solved. The reference values were kept as they were, so the old rows do not move. A lower value than the reference counts as solved.

## What was not checked

- The 93 published problems with more than 24 parameters, and the parts of the benchmark on noise, size, box and typical fits.
- PRIMA itself, Optimistix, GALAHAD nls, and GALAHAD trb with exact second derivatives.
- Options meant for difficult cases: restarts and the noise mode of DFO-LS and Py-BOBYQA, `scaling_within_bounds`, other trust-region options of fides, robust or dogleg variants of Ceres.
- Scaling by start values on the published problems.
- Only one machine and one platform.

## Conditions of the run

- Each fit of a new package ran in its own process, under the memory guard. The largest process used 439 MB.
- A first run of GALAHAD was wrong: two workers stopped each other through the file `ALIVE.d`. These runs were repeated in full, and only the repeated ones are used.
- Other work on the machine raised the load at times. This can turn slow published problems into time-outs. The times come from a separate run that measures CPU time.
- DFO-LS and Py-BOBYQA are GPL-3. They were only called, and no code was copied.

## Programs

[modern.py](modern.py) has the adapters for the new packages. It is used by the programs of the [benchmark](../scipy/benchmark/), with small additions to `solvers.py`, `bench.py` and `tables.py` that are not copied here. [summary.py](summary.py), [classes.py](classes.py), [extra.py](extra.py) and [features.py](features.py) make the tables: full output in [summary.txt](summary.txt), [classes.txt](classes.txt) and [extra.txt](extra.txt).
