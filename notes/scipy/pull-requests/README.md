# Open pull requests of scipy.optimize, checked

State 2027-01-02, judged against `main` at 9f70ac696. All 79 open pull requests with the label `scipy.optimize`. 27546 was merged during the work.

**How.** The Python files of each pull request were merged into `main` and put on a nightly wheel. 27481 was built from source. For a bug fix we asked: is the problem on `main`, is it gone, do the new tests fail without the fix, do the old tests pass, do ordinary fits change? macOS arm64, Python 3.14. "Read only" means that no code of it was run.

These are facts for a human reviewer, not reviews.

## Most useful findings

| Pull request | Finding | Script |
|---|---|---|
| 26453 | `warnings.catch_warnings` in the line search turns warnings of other threads into errors: 377 in 6 s, 0 on main. `if radical < 0: return None` alone repairs the issue. With torch arrays (20,000 line searches each in float64 and float32) the pull request and a variant that keeps `np.errstate` return identical steps; main raises in 309 and 342 | `26453_threads.py`, `26453_torch.py` |
| 26449 | After the merge with main `test_soft_l1_small_residuals` fails (0.992 instead of 1). Otherwise a large gain: 3172 of 20000 random steps are bad on main, 0 with it | `26449.py` |
| 27481 | A gradient of type `np.matrix` works with L-BFGS-B on main and becomes an error. `np.asarray` repairs it. The reads past the end are gone (address sanitizer) | `27481.py` |
| 25954 | Newton without derivative no longer converges from complex start values: 118 of 200 cubics on main, 0 with it | `25954_complex.py` |
| 25286 | The new test fails with and without the change | `25286.py` |
| 25853 | Also repairs `curve_fit` with a scalar sigma and `jac`, which fails on main for any number of points | `25853.py` |
| 27522 | Right for a start on the lower bound. A start inside the box still gives 9 to 14 % wrong results with success | `27522.py` |
| 26904 | Without 27399, one constrained problem that main solves becomes wrong with success | `26904.py` |
| 27055 and 26349 | They merge without conflict, but then `linprog` and `milp` raise NameError | `27055.py`, `26349.py` |

No open pull request changes `src/lbfgsb.c`, so none repairs the false success of L-BFGS-B next to bounds (`lbfgsb_projection.py`).

**Order.** shgo: 27512, 27231, 26903, then 25883, 26895, 27399, then 26904 and 27364. dual_annealing: 27333 before 27318. Documentation of `eps`: 25125 before 24301.

## Correct and ready, waits for a review (24)

| Pull request | About | Result | Run |
|---|---|---|---|
| [27365](https://github.com/scipy/scipy/pull/27365) | Limits the first step to amax in line_search_wolfe1. | ready | yes |
| [26458](https://github.com/scipy/scipy/pull/26458) | Returns the function value that belongs to x after a failed line search of L-BFGS-B. | ready | yes |
| [25853](https://github.com/scipy/scipy/pull/25853) | Treats a 1x1 sigma in curve_fit as a covariance matrix. | ready; it repairs more than its title says | yes |
| [26869](https://github.com/scipy/scipy/pull/26869) | Repairs the safety margin in _zoom for reversed intervals. | ready; better than only correcting the sign | yes |
| [27553](https://github.com/scipy/scipy/pull/27553) | Lets root use jac=True with methods that do not need the Jacobian. | ready | yes |
| [26901](https://github.com/scipy/scipy/pull/26901) | Keeps integers of differential_evolution inside the bounds. | ready | yes |
| [27512](https://github.com/scipy/scipy/pull/27512) | Counts all sampling calls of shgo in nfev. | ready | yes |
| [26903](https://github.com/scipy/scipy/pull/26903) | Evaluates all Sobol points of shgo in 3 or more dimensions. | ready | yes |
| [27231](https://github.com/scipy/scipy/pull/27231) | Uses the middle of the bounds for the first constraint call in shgo. | ready | yes |
| [26895](https://github.com/scipy/scipy/pull/26895) | Keeps the local constraints of the user in shgo. | ready | yes |
| [25883](https://github.com/scipy/scipy/pull/25883) | Lets minhgrd work together with minimize_every_iter in shgo. | ready | yes |
| [27333](https://github.com/scipy/scipy/pull/27333) | Makes dual_annealing respect maxfun in the start and restart phase. | ready; take it before 27318 | yes |
| [26350](https://github.com/scipy/scipy/pull/26350) | Reports a reached node_limit in milp as status 1. | ready | yes |
| [26349](https://github.com/scipy/scipy/pull/26349) | Lets linprog and milp set all HiGHS options. | ready; whoever comes second of this and 27055 must adapt (NameError after a clean merge) | yes |
| [26294](https://github.com/scipy/scipy/pull/26294) | One clear error when the function of root returns another number of values than x has. | ready; two changes of behaviour are worth a sentence | yes |
| [27114](https://github.com/scipy/scipy/pull/27114) | Lets trust-constr reach full double precision. | ready in substance; needs knowledge of trust-constr (164 lines) | yes |
| [27399](https://github.com/scipy/scipy/pull/27399) | Makes shgo respect constraints in its results. | ready in substance; large, needs knowledge of shgo | yes |
| [27522](https://github.com/scipy/scipy/pull/27522) | Reflects the first simplex of Nelder-Mead at the lower bound. | correct for a start on the lower bound; does not solve the whole issue, so it should not close gh-27227 | yes |
| [27491](https://github.com/scipy/scipy/pull/27491) | Lets Newton-CG go on when the function no longer changes in double precision. | right; an enhancement, so it has to be wanted | yes |
| [26774](https://github.com/scipy/scipy/pull/26774) | Shows one number per method in the convergence table of the scalar root finders and adds the missing footnote. | ready | yes |
| [25125](https://github.com/scipy/scipy/pull/25125) | Explains that eps and epsfcn are not the step itself but are used under a square root. | ready | yes |
| [25451](https://github.com/scipy/scipy/pull/25451) | Adds an example to fmin_ncg. | ready (preferred to 27203) | yes |
| [27287](https://github.com/scipy/scipy/pull/27287) | Documents the values of messages and disp in fmin_tnc. | ready (if documenting the odd mapping is wanted) | yes |
| [26954](https://github.com/scipy/scipy/pull/26954) | Builds and tests for two Pyodide versions and removes workarounds in the tests. | ready as far as optimize is concerned | yes |

## Correct, but something is missing (26)

| Pull request | About | Result | Run |
|---|---|---|---|
| [26453](https://github.com/scipy/scipy/pull/26453) | Returns None from _cubicmin instead of raising. | needs: remove `warnings.catch_warnings`, it is not thread-safe; the rest is right | yes |
| [26449](https://github.com/scipy/scipy/pull/26449) | Repairs the exact trust region step of least_squares. | needs: one existing test fails after the merge with main; the repair itself is right | yes |
| [27481](https://github.com/scipy/scipy/pull/27481) | Raises ValueError when the gradient has the wrong length. | needs: one line for np.matrix; otherwise right | yes |
| [25286](https://github.com/scipy/scipy/pull/25286) | Removes the warning filter in LinearConstraint. | needs: a test that can pass, and lint; the code change is right | yes |
| [25932](https://github.com/scipy/scipy/pull/25932) | Returns an empty result from isotonic_regression for empty input. | needs: reject empty 2-D input as before (one line), otherwise ready | yes |
| [24771](https://github.com/scipy/scipy/pull/24771) | Counts the Jacobian call of the input check in njev. | needs: a decision on curve_fit, which was right and becomes one too high; comment says Fortran | yes |
| [26904](https://github.com/scipy/scipy/pull/26904) | Passes the bounds to COBYLA, Nelder-Mead, Powell and trust-constr in shgo. | needs: 27399 first (or together), otherwise one case that works today breaks | yes |
| [27318](https://github.com/scipy/scipy/pull/27318) | Keeps a better point that dual_annealing finds at a restart. | needs: a guard for the callback, then a rebase on 27333 | yes |
| [27364](https://github.com/scipy/scipy/pull/27364) | Lets shgo return the best sampled point and skip invalid ones. | needs: also check constraints that are given only or differently to the local solver; order with 27399 | yes |
| [26057](https://github.com/scipy/scipy/pull/26057) | Makes small values of visit work in dual_annealing. | needs: drop the lower limit 1.1 (or a deprecation); the formula is ready | yes |
| [25777](https://github.com/scipy/scipy/pull/25777) | Avoids a second evaluation of the first population in differential_evolution. | needs: a test | yes |
| [27055](https://github.com/scipy/scipy/pull/27055) | Shows warnings of HiGHS while it loads a model. | needs: decision on warnings for rounding noise, and a rebase plan with 26349 | yes |
| [19116](https://github.com/scipy/scipy/pull/19116) | Lets newton_krylov use a function for Jacobian times vector. | needs: new argument at the end, lint, documentation, review of the name | yes |
| [21787](https://github.com/scipy/scipy/pull/21787) | Faster BFGS update. | needs: fix for badly scaled problems, copy of hess_inv0, tests. The gain is real for n >= 50 | yes |
| [26616](https://github.com/scipy/scipy/pull/26616) | Adds a limited-memory BFGS Hessian strategy. | needs: release note and versionadded for 2.1, name decision; the code is right | yes |
| [27090](https://github.com/scipy/scipy/pull/27090) | Array API support for approx_derivative. | needs: a decision on the cost; results are identical | yes |
| [19420](https://github.com/scipy/scipy/pull/19420) | Adds callbacks to linprog and milp with HiGHS. | needs: rebase (only the release notes conflict) and a decision on the interface | yes |
| [23665](https://github.com/scipy/scipy/pull/23665) | Better progress output of SLSQP. | needs: rebase (tests only), decision on new result fields | read only |
| [25397](https://github.com/scipy/scipy/pull/25397) | Adds zoom_maxiter to line_search. | needs: a working test, lint, decision on the name | yes |
| [25373](https://github.com/scipy/scipy/pull/25373) | Adds casts to 64-bit integers in the C code of MINPACK and SLSQP to silence overflow alerts. | needs: a build, and the same casts in the functions that lsq calls | read only |
| [26275](https://github.com/scipy/scipy/pull/26275) | Documents tolerances for linprog and milp. | needs: shorter text | read only |
| [25865](https://github.com/scipy/scipy/pull/25865) | Corrects four option descriptions of shgo. | needs: corrections in two sentences, and the decision on gh-20028 | read only |
| [24301](https://github.com/scipy/scipy/pull/24301) | Adds the default values to the documentation of root. | needs: wrong number for maxfev, eps text, None for band and diag, lint | yes |
| [25304](https://github.com/scipy/scipy/pull/25304) | Adds examples to the docstrings of LinearMixing and ExcitingMixing. | needs: wording, lint | yes |
| [10112](https://github.com/scipy/scipy/pull/10112) | Reports failure when the result breaks the constraints. | needs: tolerance for bounds, message and status, tests; 4 existing tests fail | yes |
| [25583](https://github.com/scipy/scipy/pull/25583) | Array API support for Newton-CG. | needs: rebase, and ScalarFunction support first (27090, 25624) | read only |

## Wrong (3)

| Pull request | About | Result | Run |
|---|---|---|---|
| [25954](https://github.com/scipy/scipy/pull/25954) | Saves one function call per iteration in root_scalar with newton and no derivative. | wrong: breaks complex start values; fine for real ones. Needs one guard | yes |
| [17565](https://github.com/scipy/scipy/pull/17565) | Returns a step not below the minimum in one branch of the Armijo search. | wrong: covers one of three returns and returns a step that was just rejected | yes |
| [22551](https://github.com/scipy/scipy/pull/22551) | Removes a variable in scalar_search_wolfe2. | wrong: 5 existing tests fail | yes |

## Needs a design decision (11)

| Pull request | About | Result | Run |
|---|---|---|---|
| [24228](https://github.com/scipy/scipy/pull/24228) | Makes minimize usable with 32-bit input. | design decision: what dtype and accuracy minimize promises for float32 | yes |
| [27258](https://github.com/scipy/scipy/pull/27258) | Lets linprog accept solutions within the tolerance given to HiGHS. | design decision: same idea as the closed 26821; the code does what it says | yes |
| [26591](https://github.com/scipy/scipy/pull/26591) | Adds the method of Muller as a function and as a method of root_scalar. | design decision: new public method; the code is good | yes |
| [26069](https://github.com/scipy/scipy/pull/26069) | Gives the Armijo search of the quasi-Newton solvers the real slope. | design decision: the slope is right now, but two tests fail and the solvers change in both directions | yes |
| [26404](https://github.com/scipy/scipy/pull/26404) | Adds a bisection over the floating point numbers. | design decision: new public function bisect_exact (draft) | read only |
| [27016](https://github.com/scipy/scipy/pull/27016) | Rewrites the direct optimizer in C++. | design decision: a full rewrite in C++; single precision can leave the bounds | read only |
| [24995](https://github.com/scipy/scipy/pull/24995) | Moves the isotonic kernel to nanobind and adds array API support. | design decision: proof of concept (draft) | read only |
| [24997](https://github.com/scipy/scipy/pull/24997) | Binds the isotonic kernel without pybind11. | design decision; competes with 24995 (draft) | read only |
| [25261](https://github.com/scipy/scipy/pull/25261) | Deprecates keep_feasible=True for methods that ignore it. | design decision: deprecation or only a warning (draft) | yes |
| [23533](https://github.com/scipy/scipy/pull/23533) | Lets the user reject a step in SLSQP by raising an error. | design decision: new public exception for one method; stale | read only |
| [19019](https://github.com/scipy/scipy/pull/19019) | Writes the meaning of xtol and rtol as a formula instead of a reference to np.allclose. | design decision: name np.isclose or write the formula | read only |

## Superseded (4)

| Pull request | About | Result | Run |
|---|---|---|---|
| [25487](https://github.com/scipy/scipy/pull/25487) | Reports failure when a COBYQA callback stops the fit. | superseded by 26068 (COBYQA 1.1.4) | yes |
| [27203](https://github.com/scipy/scipy/pull/27203) | Adds an example to fmin_ncg. | superseded: 25451 is the better one | yes |
| [22865](https://github.com/scipy/scipy/pull/22865) | Keeps float32 in the line search. | superseded by 24228 | read only |
| [18201](https://github.com/scipy/scipy/pull/18201) | Lets dual_annealing use a separate function for the local search, for functions that return the gradient too. | superseded: a workaround exists; the wish (jac=True) is still open | yes |

## Stale (11)

| Pull request | About | Result | Run |
|---|---|---|---|
| [19915](https://github.com/scipy/scipy/pull/19915) | Gives shgo its own logger instead of the root logger. | stale; the problem is real and needs a fresh small patch | read only |
| [17733](https://github.com/scipy/scipy/pull/17733) | Cheaper derivative along the line for BFGS. | stale: conflicts in four files; idea still open (gh-9068) | read only |
| [19720](https://github.com/scipy/scipy/pull/19720) | Adds the Hessian to the callback. | stale: conflicts; no activity since 2024 | read only |
| [18483](https://github.com/scipy/scipy/pull/18483) | Allows "x in bounds". | stale: conflicts in three files; also changes other behaviour | read only |
| [18436](https://github.com/scipy/scipy/pull/18436) | Adds the global optimizer Shuffled Complex Evolution. | stale: new algorithm, no activity since January 2024 | read only |
| [17560](https://github.com/scipy/scipy/pull/17560) | Adds CMA-ES as a method of minimize. | stale: would have to be a function of its own, with benchmarks | read only |
| [22084](https://github.com/scipy/scipy/pull/22084) | Adds a method argument to find_root, with secant as second method. | stale draft with conflicts | read only |
| [25624](https://github.com/scipy/scipy/pull/25624) | Array API support for ScalarFunction. | stale: broken by a rebase (draft) | read only |
| [26108](https://github.com/scipy/scipy/pull/26108) | Moves the HiGHS bindings from pybind11 to nanobind. | stale for now: draft, waits for HiGHS pull request 3438 | read only |
| [8552](https://github.com/scipy/scipy/pull/8552) | Proposal text for class based optimizers. | stale: a separate package was suggested instead | read only |
| [8414](https://github.com/scipy/scipy/pull/8414) | Class based optimizers. | stale: edits optimize.py, which no longer exists | read only |

## Scripts

`scripts/<number>.py` prints the numbers for one pull request. Run it with SciPy before and after the change. `suite_min.py`, `suite_lsq.py` and `cg.py` are ordinary fits; `compare.py` compares two outputs of the suites.
