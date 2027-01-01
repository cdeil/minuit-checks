# scipy.optimize.minimize: robustness, scaling and results

Checked with SciPy 1.18.1, 2.0.0rc1 and a nightly build of `main`, on macOS arm64. Comparison: MIGRAD in iminuit 2.34.0. The patches are not submitted.

## Main points

- **SciPy is weaker than MIGRAD in two places.** Its stopping rules depend on the units of the function and of the parameters. And several methods fail if a trial step leaves the domain of the function (NaN or infinity).
- **L-BFGS-B can report success far from the minimum** if the function returns `np.inf` outside its domain. This is a common way to write a likelihood. A small change in the line search fixes it.
- **`hess_inv` is not a covariance matrix.** For BFGS the errors were off by up to 26 %, for L-BFGS-B by several times their value. MIGRAD was within 0.4 %.
- **MIGRAD is not perfect either.** With a very small `errordef` (below about 1e-8) it can stop too early.

## Leaving the domain

20 fits: 6 likelihoods (exponential, normal, Poisson, gamma, mixture), starts inside the domain, default options, no gradient. "Right" means within 0.001 of the minimum. Script: `nonfinite.py`.

| Method | NaN outside: right | inf outside: right | wrong, but `success=True` (NaN / inf) |
|---|---|---|---|
| Nelder-Mead | 20 | 20 | 0 / 0 |
| SLSQP | 20 | 20 | 0 / 0 |
| COBYQA | 19 | 19 | 1 / 1 |
| COBYLA | 17 | 17 | 3 / 3 |
| BFGS | 7 | 17 | 0 / 0 |
| CG | 6 | 15 | 0 / 0 |
| L-BFGS-B | 9 | 9 | 2 / **11** |
| trust-constr | 9 | 9 | 0 / 0 |
| TNC | 7 | 7 | 0 / 0 |
| Powell | 4 | 16 | 1 / 4 |
| MIGRAD | 19 | 20 | 0 / 0 |
| **With the patches** | | | |
| L-BFGS-B | 20 | 20 | 0 / 0 |
| BFGS | 20 | 20 | 0 / 0 |
| CG | 15 | 18 | 0 / 0 |
| trust-constr | 17 | 17 | 2 / 2 |

In the last row, 2 fits that failed before now end with `success=True` at a wrong point, because a small trust region counts as success.

## Scaling

Two parameters, start about 4 standard deviations from the minimum, no gradient. Entries: distance from the minimum in standard deviations. **Bold:** `success=True` but still at or near the start. Script: `scaling.py`.

| Method | error 1e-6 | error 1 | error 1e6 | function × 1e-10 |
|---|---|---|---|---|
| BFGS | fails | 3e-6 | **4** | **4** |
| L-BFGS-B | **4** | 8e-6 | **4** | **4** |
| SLSQP | fails | 6e-4 | **4** | **4** |
| TNC | 0.01 | 1e-7 | **2** | **4** |
| trust-constr | fails | 1e-8 | 3e-4 | **4** |
| COBYLA | **4** | 3e-5 | 6e-11 | 3e-5 |
| COBYQA | 0.2 | 1e-9 | 0.05 | **3** |
| Powell | 7e-13 | 1e-13 | 1e-12 | 4e-9 |
| Nelder-Mead | 0.005 | 3e-5 | 3e-11 | 3e-5 |
| MIGRAD | 0.002 | 0.002 | 0.002 | **1** (`errordef` scaled as well) |

The reasons: `gtol` is an absolute limit on the gradient, `ftol` of L-BFGS-B is relative only for |f| > 1, and the first step of BFGS and L-BFGS-B has length 1.

**Advice:** divide each parameter by its expected error, and keep the function of order 1 to 1000.

`tol` means something different in each method: a gradient, a function change, a parameter change or a trust-region radius. `tolerance.py` shows that the same `tol=1e-3` gives distances from 1e-11 to more than 10 standard deviations.

## Finite-difference steps

| Setting | Step | Good for | Bad for |
|---|---|---|---|
| default (`jac=None`) | 1e-8 or 1.5e-8, absolute | parameters of order 1 | parameters below 1e-6; values above 1e3 if f has a large constant |
| `jac="2-point"` | 1.5e-8 · max(1, abs(x)) | large values with large errors | large values with small errors: 1e6 ± 1 is off by 0.02 errors |
| `jac="3-point"` | 6e-6 · max(1, abs(x)) | noisy functions | parameters below 1e-5 |

trust-constr always uses the second one. No setting is best, because none knows the error of the parameter. MIGRAD takes the step from the second derivative. Scripts: `gradient_and_covariance.py`, `offset_parameters.py`.

## hess_inv as covariance

Largest relative deviation of an error, median and worst of 40 random problems.

| Parameters | BFGS | L-BFGS-B | MIGRAD |
|---|---|---|---|
| 2 | 0.006 / 0.03 | 0.02 / 1.6 | 1e-7 / 9e-4 |
| 10 | 0.05 / 0.13 | 3.5 / 8 | 2e-5 / 1e-3 |
| 30 | 0.10 / 0.26 | 4.4 / 7 | 2e-4 / 3e-3 |

## Bugs with patches

`reproducers.py` shows each one. Each patch has a test that fails without it.

| Patch | Problem | How often |
|---|---|---|
| `lbfgsb-nonfinite-line-search` | false success with `np.inf` | common in likelihood fits |
| `line-search-nonfinite` | BFGS and CG step into NaN and stay there | common in likelihood fits |
| `trust-constr-nonfinite` | repeats one step until `maxiter` | as above |
| `newton-cg-curvature` | success at the start if f is small, for example × 1e-8 | rare |
| `lbfgsb-hess-inv-order` | updates used in the wrong order after more than `maxcor` iterations | most longer fits, if `hess_inv` is used |
| `newton-cg-final-jac` | `res.jac` is the gradient of the previous point | every Newton-CG fit |
| `callback-x-copy` | stored `intermediate_result.x` changes later; Newton-CG `allvecs` holds one point only | every use |
| `copy-user-gradient` | wrong updates if `jac` returns the same array each time | rare |
| `fd-hessp-step` | finite-difference Hessian is wrong above 1e7 and can be zero at 1e9 | rare |
| `fixed-variable-options` | `IndexError` with one step per variable; no `status` if all variables are fixed | rare |
| `tnc-inputs` | `ValueError` for a start outside the bounds; `scale` as list fails | rare |

The `scipy.optimize` tests pass with all patches together.
