# scipy.optimize: documentation and test coverage

State: `main` at `9f70ac696`, run with the nightly wheel `2.1.0.dev0+git20261231.c713dce`. `scipy/optimize` is the same in both. 2.0.0rc1 gives the same results in `claims.py`.

## Two solver bugs found on the way

**L-BFGS-B reports success far from the minimum** (`lbfgsb_false_convergence.py`). This needs two parameters, a convex function and `x >= 0`:

| | x | f | success |
|---|---|---|---|
| L-BFGS-B | (1.254, 0.251) | 0.870 | True |
| TNC, SLSQP, trust-constr, Nelder-Mead, Powell, COBYQA | (1.375, 0) | 0.4375 | True |

- **How often:** random quadratic functions in a box, 2,000 per row, default options (`lbfgsb_stall.py`). "Wrong" means success and more than 1e-3 above the minimum.

| Condition number | 1, 10 | 100 | 1e3 | 1e4 | 1e5 |
|---|---|---|---|---|---|
| Wrong today | 0 | 3 | 14 | 20 | 34 |
| Wrong with the patch | 0 | 0 | 0 | 0 | 1 |

- **Cause:** `subsm` in `lbfgsb.c` clips the Newton point to the bounds. It falls back to a shorter step only if the clipped direction goes uphill. If the direction is orthogonal to the gradient, the line search makes no progress, and this counts as convergence. The fallback is never reached in the test suite.
- **Patch:** use the fallback if the clipped direction has less than a tenth of the slope of the direction to the Cauchy point. In six families of bounded problems (`lbfgsb_cost.py`) the number of calls changed by less than 1 %.
- The Fortran version in 1.14.1 behaves the same.

**trust-krylov fails with `hess=BFGS()` or `SR1()`** (`krylov.py`). The documentation lists both as supported. On 200 Rosenbrock starts it stopped with status 2 in 168 (BFGS) and 192 (SR1) cases. With the patch it is 0 and 0. Each failure follows a rejected step: the trial point changes the Hessian, but the solver goes on with its old Krylov space.

## Documentation: statements that are wrong

Run unless marked. Sorted by how much they mislead. Scripts: `claims.py`, `options.py`, `examples.py`.

| Where | It says | True | Patch |
|---|---|---|---|
| CG, BFGS, L-BFGS-B, TNC, SLSQP, `finite_diff_rel_step` | step is `rel_step * max(1, abs(x))` | `rel_step * abs(x)`. For x = 1e-3 the step is 1,000 times smaller than documented | `doc-finite-diff-rel-step` |
| Newton-CG, `xtol` | average relative error | absolute. With the minimum at 1e-6 it stops after one step, 130 % off, with success | `doc-option-pages` |
| SLSQP, `ftol` | the gradient of the Lagrangian is below `ftol` | the gradient is not tested. Rosenbrock ends with 3.6e-3 for `ftol=1e-6` | `doc-option-pages` |
| TNC, `ftol` | negative means 0 | negative (the default) means 1.5e-8, absolute | `doc-tnc-options` |
| `minimize`, `hessp` | ignored if `hess` is given | trust-ncg and trust-krylov use `hessp` and ignore `hess` | `doc-minimize-page` |
| `minimize`, `jac` | finite differences obey `bounds` | trust-constr only with `keep_feasible=True` | `doc-minimize-page` |
| `curve_fit`, `p0` | start values are 1 | with bounds: the middle, or 1 from the bound | `doc-curve-fit-leastsq` |
| trust-krylov, `inexact` | True needs fewer iterations, more products | the opposite: 1.5 times the iterations, half the products (n = 30, 100) | `doc-trust-region-options` |
| `line_search`, `new_slope` | slope, a number | the gradient, an array | `doc-line-search` |
| `minimize`, `disp` | all methods except TNC | L-BFGS-B warns "Unknown solver options", TNC accepts it | `doc-minimize-page` |
| trust-constr, `barrier_tol` | must be reached to terminate | not for `gtol`: ended at 0.02 with `barrier_tol=1e-8` | `doc-trust-constr-options` |
| trust-constr, status 0 and its message | limit of function evaluations | limit of iterations | `doc-trust-constr-options` (page only) |
| trust-constr, `disp` | default True | False | `doc-trust-constr-options` |
| `NonlinearConstraint`, `finite_diff_jac_sparsity` | forces the "lsmr" solver | there is no such solver here | `doc-trust-constr-options` |
| `least_squares`, `jac_sparsity` | no effect for "lm" | `ValueError` | `doc-least-squares` |
| `least_squares`, `grad` and `loss` | shape (m,); may return a list | shape (n,); a list raises `AttributeError` | `doc-least-squares` |
| `leastsq`, `cov_x` | inverse of the Hessian, and elsewhere the Hessian | inverse of `J.T @ J`, twice the inverse of the Hessian | `doc-curve-fit-leastsq` |
| `minimize`, constraints | objects for three methods, dictionaries for two | all four methods accept both | `doc-minimize-page`, tutorial |
| `fmin_tnc` | stops if the function returns None | `TypeError` | `doc-tnc-options` |
| `minimize_scalar`, `disp=1` | messages only without convergence | brent and golden print on success as well | code: `minimize-scalar-disp` |

**Missing:** dogleg, trust-ncg, trust-exact and trust-krylov do not list `maxiter`, `disp`, `return_all` or any default. The trust-krylov page does not even list `gtol`. Patch: `doc-trust-region-options`.

**Tutorial** (`doc-optimize-tutorial`): it says to pass the Hessian product as `hess` (must be `hessp`), calls an inactive constraint active, has a wrong element in the Hessian matrix, and shows 0 Hessian evaluations where the code gives 74 and 65.

**Examples** (`doc-old-function-examples`): SciPy's own doctests all pass (59 and the tutorial). They accept 1 % deviation and skip every line with `# may vary`, which hides three errors. `fmin_l_bfgs_b` prints the value of an earlier fit because of a typing error. `fmin_cobyla` gives a result that violates the constraint by 1e-4 since 1.16. `fmin_powell` returns an array of shape (1,).

## Test coverage

Python, full test suite: 92 % of the lines and 85 % of the branches. SciPy prints the same table in a CI job (`prerelease_deps_coverage_64bit_blas`, Linux) but publishes it nowhere. The missed lines are the same, except for code that needs scikit-sparse. The Codecov page is from 2024.

| Python file | Lines | Missed | Branches missed |
|---|---|---|---|
| `_optimize.py` | 1390 | 78 | 64 of 562 |
| `_minimize.py` | 291 | 12 | 10 of 174 |
| `_linesearch.py`, `_dcsrch.py` | 525 | 28 | 23 of 186 |
| `_trustregion*.py` | 405 | 22 | 19 of 138 |
| `_trustregion_constr/` | 1132 | 71 | 45 of 304 |
| `_lbfgsb_py.py`, `_tnc.py`, `_slsqp_py.py`, `_cobyla_py.py` | 465 | 29 | 24 of 166 |
| `_lsq/least_squares.py`, `trf.py`, `dogbox.py`, `common.py` | 1002 | 57 | 49 of 376 |
| `_minpack_py.py` | 349 | 43 | 26 of 152 |
| `_hessian_update_strategy.py` | 155 | 17 | 10 of 64 |

| C file (clang coverage build, macOS) | Lines | Missed | Branches missed |
|---|---|---|---|
| `slsqp.c` | 541 | 4 | 24 of 303 |
| `nnls.c` | 176 | 4 | 2 of 93 |
| `lbfgsb.c` | 1565 | 174 | 117 of 623 |
| `tnc.c` | 1304 | 233 | 133 of 561 |
| `minpack.c` | 1735 | 388 | 371 of 1040 |
| `trlib_krylov.c` | 528 | 255 | 470 of 652 |
| `trlib_tri_factor.c` | 403 | 253 | 366 of 453 |
| `trlib_leftmost.c`, `trlib_eigen_inverse.c`, `trlib_quadratic_zero.c` | 268 | 178 | 154 of 195 |

**Untested parts that matter, and what a run showed** (`branches.py`, `lbfgsb_bounds.py`):

| Never run by the tests | Result |
|---|---|
| L-BFGS-B: fallback for a clipped step | the fallback is right, the condition for it is the bug above |
| L-BFGS-B: variables with only an upper bound | right in 750 fits |
| trust-krylov: `inexact=False` | works, documentation reversed |
| `trf` with bounds and a robust loss | right for four losses and three kinds of Jacobian |
| trust-constr: callback stop and `tol` with inequalities; constraint Hessian with infinite limits | right |
| TNC: `scale` and `offset` | right for arrays |
| TNC: start on an upper bound | `tnc.c:498` never marks it as active (sign). The mirror image of a problem gives other results |
| `line_search`: message for `amax` | cannot be reached. The search evaluates the same point 13 times instead |
| `curve_fit` failures, singular `sigma`, as many points as parameters | right |
| test `test_disp` of `minimize_scalar` | gets `method` but does not pass it on |

**Dead code:** `LMSTR` and `rwupdt` in `minpack.c` (about 200 lines, never called). `CHKDER` is only used by `check_gradient` in `_minpack_py.py`, which nothing uses.

**Silent:** `minimize(jac="3point")`, a typing error, uses the default derivative without a message (`_minimize.py:668`).

## Not checked

Root finding, global optimizers, `linprog`. Linux, other BLAS libraries. Contents of the cited papers; the links work, except for publishers that block scripts and `netlib.org/toms/733` in `_slsqp_py.py`, which is gone. C++ modules were built without coverage.
