# Do the local minimizers of SciPy do what the methods say?

We read the code of the local minimizers in `scipy.optimize` against the methods they cite, and tested properties that must hold. Runs: SciPy 1.18.1 and 2.0.0rc1. Cause lines are for `main` at `c8c136b1b`. Every item was run, unless marked as read.

**Short answer.** The basic iterations are right: BFGS, CG, Newton-CG, Nelder-Mead, dogleg, trust-ncg, trust-exact and L-BFGS-B. The real defects are at bounds and constraints, and in result fields. Several of them report success at a wrong point.

## Findings, ranked

| # | Method | Problem | When | Effect | Cause | Script |
|---|---|---|---|---|---|---|
| 1 | COBYLA | wrong point, success | an equality fixes one variable | 69 of 100 random problems wrong. SciPy 1.14.1: 0 | rounding tolerance per component in PRIMA, `cobyla/trustregion.py:396` | `repro_ports_cobyla_equality.py` |
| 2 | SLSQP | wrong step with bounds or inequalities, then success | gradient above about 1e4, for example a likelihood fit with 1e7 events | 40 of 40 and 22 of 40 fits wrong in two sets | cancellation in `slsqp.c:910`, already in the Fortran code | `repro_ports_slsqp_bounds.py` |
| 3 | trust-constr | stops too early, success | inequalities or bounds | 2x for x >= 0 ends at 0.002. Convex problems with exact Hessian: error 1.6e-5 (median) instead of 9e-9 | `gtol` test ignores the barrier parameter, `stop_criteria_tr` | `repro_trust_barrier.py` |
| 4 | Powell | wrong point, success | bounds and a parameter of size 1e-5 or smaller | 174 of 200 (two bounds) and 200 of 200 (one bound, size 1e-6) wrong. Result can be worse than the start | `xtol` is used as an absolute tolerance, `_linesearch_powell` | `repro_core_powell_bounds.py` |
| 5 | Nelder-Mead | wrong point, success | bounds, also if the minimum is inside | 9 to 14 % of 300 quadratics. Without bounds: 0 | points are moved onto the bound, the simplex gets flat | `repro_core_neldermead_bounds.py` |
| 6 | trust-constr | repeats one step until `maxiter` | function gives NaN outside a region | no success | a NaN ratio never shrinks the region | `repro_trust_nan.py` |
| 7 | SLSQP | misreads the gradient | `jac` returns a column of an array, or float32 | wrong result or error. Worked in 1.14.1 | no check of the memory layout | `repro_ports_slsqp_gradient_layout.py` |
| 8 | BFGS | `hess_inv` lacks the last update | every fit that ends by `gtol` | one-parameter fit with one step: 1 instead of 0.25. Likelihood fits: small, see below | loop ends before the update, `_minimize_bfgs` | `repro_core_bfgs_hess_inv.py` |
| 9 | trust-krylov | wrong step | singular Hessian, or small gradient | 46 of 100 Huber fits fail | several slips in `trlib_krylov.c` | `repro_trust_krylov.py` |
| 10 | trust-constr | wrong point, success | the same equality twice | 19 of 200 (dense), 49 of 200 (sparse) | absolute rank tolerance in `projections.py` | `repro_trust_redundant.py` |
| 11 | SLSQP | status 7 | no bounds, curvatures differ by 1e16 | regression since 1.14.1 | rank tolerance, `slsqp.c:730` | `repro_ports_slsqp_rank.py` |
| 12 | SLSQP | `jac` from the previous point | 9 of 300 fits | wrong field | `_slsqp_py.py:581` | `repro_ports_slsqp_result.py` |
| 13 | TNC | wrong sign in the preconditioner | every fit | about 0.6 % of the calls, no wrong result | `tnc.c:1501` | `repro_ports_tnc.py` |
| 14 | trust-constr | a step can violate the linear constraints | 92 of 5293 inner solves | no result changed | `projected_cg` | `repro_trust_cg_box.py` |

There are small patches for 1, 2, 3, 4, 6, 7, 8, 9, 10 (dense only), 11, 13 and 14.

## What users can do today

- Fix a parameter with equal bounds or leave it out, not with an equality constraint in COBYLA.
- Scale parameters to size 1 before Powell with bounds.
- After Nelder-Mead with bounds, fit again from the result with a new `initial_simplex` that points inwards. This left 0 to 4 wrong of 300.
- Divide a large likelihood, and `ftol`, by the number of events before SLSQP. A fit with 1e7 events that ended at its start with success is then right.
- In trust-constr with bounds, set a small `initial_barrier_parameter`: with 1e-9, the example above ends at 2e-6 instead of 2e-3.

## Properties

`props_core.py`, 1.18.1. 2.0.0rc1 gives the same results for the rows we ran there.

| Property | BFGS | CG | Newton-CG | Nelder-Mead | Powell |
|---|---|---|---|---|---|
| `fun` is f(x), x is the best point evaluated | holds | holds | holds | holds | holds |
| f never rises between iterations | holds | holds | holds | holds | holds |
| `jac` is the gradient at x | holds | holds | **32/40** | - | - |
| Same minimum after permutation or adding a constant | holds | holds | holds | holds | holds |
| Same number of calls after a shift of x | holds | 34/40 | holds | 2/40 (first simplex depends on x) | 33/40 |
| Same number of calls for f times 64 | 36/40 | 30/40 | 32/40 | not tested | not tested |
| Exact line search: at most n + 1 steps | holds | 59/60 | - | - | - |
| Exact line search: `hess_inv` is the inverse | **0/60** | - | - | - | - |
| Leaves a saddle with zero gradient | no | no | no | yes | yes |
| No false success, minimum inside a box | not tested | not tested | not tested | **85/100** | holds |
| Same, parameters of size 1e-6 | not tested | not tested | not tested | **85/100** | **10/100** |

"x is the best point" can fail after a failed line search, see SciPy issue 15643. The small deviations of CG are rounding and the first trial step.

| Property | L-BFGS-B | SLSQP | TNC | COBYLA | COBYQA |
|---|---|---|---|---|---|
| Right minimum, free and in a box | holds | holds | holds | holds | holds |
| Bounds kept in every call | holds | holds | holds | no (documented) | holds |
| `jac` is the gradient at x | holds | **39/40** | holds | - | - |
| Shift, permutation, constant | holds | holds | holds | holds | holds |
| Nested calls and threads | holds | holds | holds | holds | holds |
| Box, gradient 1e4 / 1e8 | not tested | **26 / 0 of 40** | not tested | not tested | not tested |
| Equality fixes one variable | - | not tested | - | **12/30** | not tested |
| `hess_inv` with more updates than `maxcor` | **8/25** | - | - | - | - |

| Property | dogleg | trust-ncg | trust-exact | trust-krylov | trust-constr |
|---|---|---|---|---|---|
| Inner problem, definite Hessian | holds | holds | holds | holds | - |
| Inner problem, singular Hessian | - | holds | holds | **fails** | - |
| f never rises, shift, permutation | holds | holds | holds | holds | not tested |
| NaN outside a region | holds in 2.0, fails in 1.18.1 | same | same | same | **fails** |
| Equality constraints | - | - | - | - | holds |
| Inequalities and bounds | - | - | - | - | **fails** |

## Fine as it is

- **BFGS, start of the inverse Hessian.** The scaling in the book of Nocedal and Wright needs 37 % more calls on our 40 problems at normal scale (1,919 against 1,399). It only helps for very small functions.
- **More in `hess_inv` of BFGS.** With the last update, the largest error of a parameter error in 40 likelihood fits goes from 2.4 % to 2.0 % (median, numerical gradient). BFGS errors stay an approximation.
- **Line search of MINPACK, moved from Fortran to Python in 1.12.** 1.11.4 and 1.18.1 take the same path up to rounding in BFGS and Newton-CG. CG and Powell amplify rounding, but end at the same minimum. Nelder-Mead has the same bits in 200 of 200 fits.
- **L-BFGS-B, moved from Fortran to C.** Same path up to rounding in 300 fits. Issue 23161 uses a wrong gradient.
- **CG** needs 7 times more calls if f is multiplied by 1e-8, because the first trial step is limited to 1. This only shows if `gtol` is scaled as well.
- **NLopt** has the same problems with SLSQP at large gradients and with Nelder-Mead at bounds.

## Files

`props_core.py`, `props_ports.py`, `props_trust.py` print the property tables. Each `repro_*.py` shows one problem.
