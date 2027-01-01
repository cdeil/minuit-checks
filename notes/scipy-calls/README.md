# Does scipy.optimize report all function evaluations?

**The function count `nfev` is right in every case that iminuit can use. The gradient and Hessian counts are not.** `TNC` does not report gradient calls, `trust-constr` reports about a tenth of the `hessp` calls, and three trust-region methods are off by one Hessian call. If a function raises an exception there is no result and no count.

SciPy has no other public way to get the counts. Its own tests count in the user function.

## SciPy

[matrix.py](matrix.py) compares `nfev`, `njev`, `nhev` and the constraint counts with the real calls, for 15 methods, all kinds of `jac` and `hess`, bounds, constraints, callbacks, call limits and NaN.

| Wrong counts | SciPy 1.9.2 | 1.18.1 | 2.1.0.dev0 (2026-12-31) |
|---|---:|---:|---:|
| All combinations | 210 of 1,059 | 212 of 1,060 | 223 of 1,060 |
| Only what iminuit can pass | 41 of 330 | 42 of 331 | 42 of 331 |

The 42 cases (gradient, `hess` and `hessp` as functions, or left out):

| Method | Count | Example, reported / real |
|---|---|---:|
| TNC | `njev` is missing | none / 80 |
| trust-constr with `hessp` | `nhev` counts points, not products | 30 / 286 |
| dogleg, trust-ncg, trust-krylov with `hess` | `nhev` is 1 too small | 26 / 27 |
| trust-ncg, trust-krylov with `hessp` | `nhev` is 1 too large | 82 / 81 |
| COBYLA, COBYQA, SLSQP | no count of constraint calls | none / 305 |

The other wrong cases need `jac=True`, where one function returns value and gradient. SciPy then reports what the solver asked for. Newton-CG reports 106 of 316 calls.

What the numbers mean is not documented beyond "number of evaluations":

- With finite differences, `nfev` includes the calls for the gradient, and `njev` is the number of gradients.
- `least_squares` does the opposite: `nfev` leaves them out (25 reported, 61 real). This one is documented.
- `root_scalar` adds function and derivative calls (`newton`: 10 for 5 + 5). For `brentq` and the other bracketing methods, which iminuit uses, the count is right.
- `minimize_scalar`, `differential_evolution` and `basinhopping` are right in the tested cases.

SciPy calls the function from several threads only with the option `workers`, and only for finite differences: CG, BFGS, L-BFGS-B, TNC, SLSQP and trust-constr without a gradient. A gradient or Hessian that iminuit passes is always called from one thread.

## iminuit

[iminuit_counts.py](iminuit_counts.py), 560 runs of `Minuit.scipy`, half of them stopped by an exception:

| Counter | develop, normal end | develop, exception | with the patch |
|---|---:|---:|---:|
| `nfcn` | 0 of 280 wrong | 276 of 280 | 0 |
| `ngrad` | 8 of 280 | 152 of 280 | 0 |
| `nhessian` | 80 of 280 | 80 of 280 | 0 |

**Solution: SciPy calls the `FCN` object of iminuit, which already counts** ([iminuit #1407](https://github.com/scikit-hep/iminuit/pull/1407)). The derivatives get one line each. No lock is needed.

| | counts from the SciPy result | wrappers with a lock | `FCN` object |
|---|---|---|---|
| Right in all cases | no | yes | yes |
| Right after an exception | no | yes | yes |
| `numba.cfunc` functions | `TypeError` | `TypeError` | work |
| `throw_nan` | ignored | ignored | works |
| Fixed parameters with `workers` | [fit fails](threads.py) | fit fails | right |
| Cost, function with several arguments | | +1 to +7 % | -6 to +5 % |
| Cost, function of an array | | +1 to +6 % | +1 to +10 % |

Cost is the time of a whole fit of a trivial function compared to develop. For a cost function with 100 or 1,000 points both are within -1 to +4 %.

With free-threaded Python and `workers`, the `FCN` counter itself can lose calls (121 in 300 fits). A critical section in C++ fixes that at no measurable cost. It is part of [#1417](https://github.com/scikit-hep/iminuit/pull/1417).

## Run it

```sh
uv run --with scipy python matrix.py          # --all prints every cell
uv run --with iminuit --with scipy python iminuit_counts.py
uv run --with iminuit --with scipy python threads.py
```
