# Least squares in SciPy and lmfit, compared with MINUIT

What `curve_fit`, `least_squares`, `leastsq` and lmfit do better than MIGRAD, and where they fail. SciPy 1.18.1 and 2.0.0rc1 (same results), lmfit 1.3.4, iminuit 2.34, on macOS arm64. The NIST table and findings 2 to 7 were also run on Linux x86-64, with the same conclusions. Earlier study: [lmfit and Sherpa](../../lmfit-sherpa.md).

## Result

- **For a normal χ² fit `curve_fit` without limits is hard to beat.** A quarter of the calls of MIGRAD and HESSE, two more digits, and standard errors that agree with NIST.
- **With limits it changes the method, and then the units matter.** If a parameter or the data are around 1e-9, the result can be wrong and is still called a success. Pass `diff_step=1.5e-8`, and scale small data.
- **Do not use `dogbox` with limits.** In 1 to 2 % of random problems it reports success at a point that is not a minimum. `trf` never did.
- **MIGRAD fails more often on the NIST problems, but it says so more often.** It does not depend on the units of small data and small parameters.

## Which one for a fit of data?

| Situation | Best choice |
|---|---|
| χ², no limits, good start | `curve_fit` |
| χ², with limits | `curve_fit` with `diff_step=1.5e-8`, or MIGRAD |
| Likelihood, counts, or only a scalar cost | MIGRAD |
| Errors that are not symmetric, or a parameter at its limit | MINOS |
| Robust loss | any of them for the values, none for the errors |
| Very different units | MIGRAD, or scale the problem |

## Accuracy: 27 NIST problems, two starts each

Calls and digits are medians over the right fits, digits for the worst parameter. Script: [nist_fits.py](nist_fits.py).

| | Right | Wrong, but success | Failed | Calls | Digits | Standard error within 1 % |
|---|---:|---:|---:|---:|---:|---:|
| `curve_fit`, `lm` | 49 | 2 | 3 | 46 | 6.5 | 49 |
| `curve_fit`, `trf` | 52 | 0 | 2 | 54 | 6.8 | 50 |
| `trf`, `diff_step=1.5e-8` | 52 | 0 | 2 | 54 | 6.2 | **52** |
| `trf`, `jac="3-point"` | 50 | **2** | 2 | 100 | 6.7 | 48 |
| `curve_fit`, `dogbox` | 50 | 3 | 1 | 54 | 6.9 | 48 |
| lmfit, default | 51 | 2 | 1 | 52 | 6.4 | 51 |
| MIGRAD and HESSE | 39 | 4 | 11 | 182 | 4.3 | 16 |
| the same with gradient | 40 | 5 | 9 | 124 | 4.3 | 16 |
| MIGRAD with gradient, errors from the Jacobian | 40 | 5 | 9 | 124 | 4.3 | 40 |

The 16 for HESSE is mostly a different definition, not a mistake: NIST uses first derivatives of the model, HESSE also the second ones. Time for a peak with 5 parameters and 200 points: `lm` 0.2 ms, `trf` 0.8 ms, MIGRAD and HESSE 1.2 ms.

## Findings in SciPy

Reproducers: [findings.py](findings.py).

| | Problem | Example | How often | Known? |
|---|---|---|---|---|
| 1 | `dogbox` stops at a point that is not a minimum | 2 parameters, linear: cost 1 in place of 0, success | 1 % of linear, 2 % of nonlinear problems with limits | no |
| 2 | The derivative step is at least 1.5e-8, whatever the unit | 1.48 ± 0.02 ns in seconds, with limits: 2.38 ± 0.87 ns | Everyday with limits and values below 1e-7 | in part: [#18161](https://github.com/scipy/scipy/issues/18161), [#23281](https://github.com/scipy/scipy/issues/23281) |
| 3 | `pcov` of `trf` and `dogbox` drops a parameter if the units differ by more than about 1e14 | Error 3e-39 in place of 0.02, no warning | Rare | no |
| 4 | A parameter that the data do not determine gets the error 0. `lm` gives infinity and a warning | A position when the amplitude is at its limit of 0 | Regular | the method is documented, the 0 is not |
| 5 | `trf` stays at the start if all start values are 0 and at a limit | `x0=[0, 0]`, `bounds=(0, inf)` | Regular | [#26918](https://github.com/scipy/scipy/issues/26918), closed without a fix |
| 6 | `gtol` is absolute | Data of size 1e-9: the start values are the result, after 1 call | Everyday with such units | documented |
| 7 | `xtol` compares with the length of the whole parameter vector | Offset 1e8, signal 10: χ² 870 in place of 44. MIGRAD finds 44 | Rare | documented |
| 8 | `x_scale` of `dogbox` is not the change of variables that the documentation promises | The path changes in 14 of 40 problems without limits, in 34 of 40 with | Everyone who uses both | no |
| 9 | After a stop by the callback, `optimality` (and `grad` with `dogbox`) belong to the point before. The `dogbox` callback gets the cost of rejected steps and, with a robust loss, rescaled residuals | | Exotic | no |
| 10 | Errors with a robust `loss` | [below](#errors-with-a-robust-loss) | Everyone who uses `loss` | no |

"No" means that we found no issue or pull request.

**Causes**, in `scipy/optimize`:

- 1: `_lsq/dogbox.py`. Two reasons. A variable sits on its limit, its gradient points inside, and its Newton step outside: it stops every step at once, the steps shrink, and `xtol` is satisfied. Or a variable lands 1e-16 before its limit, is not marked, and the next step is 1e-16 long.
- 2: `_numdiff.py` line 181, `max(1, |x|)`. The documentation says `x * diff_step`. Since 1.16 `least_squares(method="lm")` has it, too. `curve_fit` without limits does not. `jac="3-point"` is worse, because its step is 6e-6.
- 3, 4: `_minpack_py.py` lines 1058 to 1063, singular values are cut without scaling the columns.
- 5: the start is moved by 1e-10, and the first trust region becomes as small (`_lsq/trf.py` line 236).
- 8: `_lsq/dogbox.py`, the step along the gradient is not scaled.

**Patches** in [the checklist folder](../checklist/patches) (`dogbox-blocked-step`, `curve-fit-pcov-scale`, `curve-fit-rank-warning`, `trf-zero-start`, `dogbox-scaled-cauchy`, `lsq-callback-result`) and, for lmfit, in [patches](patches), each with tests that fail without it: 1, 3, 4 (a warning), 5, 8, 9. After the patch for 1, none of 24,000 fits with limits stopped at a wrong point. The patched Python files were tested inside the 2.0.0rc1 package with the two test files for least squares. SciPy was not built from source.

### Do the methods do what they should?

Script: [properties.py](properties.py), [bounded.py](bounded.py).

| Property | `lm` | `trf` | `dogbox` |
|---|---|---|---|
| Linear problem: solved by the first step, or the second if the start is too close to 0 for a full step | yes | yes | yes |
| Same path after reordering data or parameters | yes | yes, up to rounding | yes, up to rounding |
| Same path if all residuals are scaled | yes | without limits | yes |
| `x_scale` is a change of variables | yes | yes, up to rounding | **no** (8) |
| Cost never increases | not tested | yes | yes, but the callback can show a rejected one (9) |
| `x`, `fun`, `jac`, `cost`, `grad` belong together | yes | yes | `grad` is 0 for a parameter at its limit if the last step was rejected |
| A success is a minimum, with limits | - | yes, 0 of 12,000 | **no** (1) |

With limits and scaled residuals, the path of `trf` changes, because one constant in the method is absolute. The results stay right.

**MINPACK in C.** SciPy 1.15 replaced the Fortran code. We compiled both without optimization and compared 670 fits with 76,000 calls. **All are equal to the last bit** once two things are made the same: the machine precision, which has 12 digits in Fortran and 16 in C, and `pow(x, 2)`, which on macOS is not always `x * x`. So the translation of `lmdif` and `lmder` is right. In the released packages 226 of 268 fits are not bit-equal between 1.14 and 1.18, and 52 take a visibly different path. A change of the start in the last digit does the same.

### Errors with a robust loss

Straight line, 60 points, 2,000 data sets (400 for lmfit and iminuit). Reported error divided by the true spread, for `soft_l1`. Script: [robust.py](robust.py).

| | No outliers | 10 % outliers |
|---|---:|---:|
| `curve_fit` | 1.10 | **1.65** |
| `curve_fit`, `absolute_sigma=True` | 1.30 | 1.16 |
| lmfit `least_squares` | 1.29 | **3.55** |
| iminuit `LeastSquares(loss="soft_l1")` | 1.30 | 1.15 |
| Sandwich formula | 1.02 | 1.03 |

The inverse of the second derivative is the error only for a real χ² or likelihood. The sandwich formula H⁻¹ (Σ gᵢgᵢᵀ) H⁻¹ is right, and everything it needs is known after the fit.

## Findings in lmfit

| | Problem | Example | How often |
|---|---|---|---|
| 1 | The development version takes SciPy "2.0" for older than "1.16", because it looks at the second number only | `callback` and `workers` are dropped without a message. Released 1.3.4 is fine. [Patch](patches/lmfit-scipy-2-version.patch) | Everyone, once SciPy 2.0 is out |
| 2 | The derivative step is 1e-5 of the value | Peak of width 1 at 1e6: stays at the start, success. `curve_fit` and MIGRAD are fine | Regular: energies, frequencies, times |
| 3 | A start on a limit with an analytical Jacobian stays there | χ² 139 in place of 0.1, success | Rare |
| 4 | `conf_interval` ignores `scale_covar=False` | 10 points: −0.074 +0.082, MINOS −0.097 +0.111 | Everyone with known errors |
| 5 | Errors with a robust loss 3 to 4 times too large | Table above | Everyone who uses it |

## A finding in Minuit2

A peak of width 1.2 at 1e8: MIGRAD returns χ² 37,557 in place of 112, **valid and accurate**. The first derivative step is at least 5e-7 of the value, here 48, even if the user gives 1 (`InitialGradientCalculator.cxx` line 60). Both points are outside of the peak, so the derivative looks like 0. With an analytical gradient the fit is right, and at 1e6 all is well. `curve_fit` fails at 1e8, too, but not at 1e7. Rare: the value has to be more than a million times its scale, for example a time in seconds since 1970.

## Fine as it is

- NaN from the model during the fit: all methods step back and find the minimum.
- Call limit: `least_squares` says status 0 and no success, `curve_fit` raises.
- Too few points: a clear error with `lm`, infinite errors and a warning with the others.
- A full covariance matrix for the data: the same values and errors as MIGRAD.
- Minimum at a limit: `pcov` is the covariance as if there was no limit, HESSE holds this parameter fixed. ±0.128 and ±0.065 for the other one. Both are defensible.

Not tested: sparse Jacobians and `lsq_linear`.

```sh
pip install scipy==1.18.1 lmfit==1.3.4 iminuit==2.34.0
python findings.py
python properties.py
python bounded.py 1500
python robust.py
python nist_fits.py ../../../fit-cases
```
