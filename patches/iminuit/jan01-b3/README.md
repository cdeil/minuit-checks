# Annotations, strategy documentation, log warnings and two diagnostics

Second review of five small iminuit changes on develop `27c13b6c` with Minuit2 `035820a7`. Python 3.14 unless noted, macOS arm64 and Linux x86-64.

## Annotations

**A fit crashes on Python 3.14 if an annotation is only imported for type checkers.** [`deferred.py`](deferred.py) fails in the released 2.34.0 with `NameError: name 'NDArray' is not defined`. [`describe-undefined-annotations.patch`](describe-undefined-annotations.patch) fixes it. Older Python versions reject such a function when it is defined, or never evaluate the name when `from __future__ import annotations` is used.

**A string annotation loses its limit if it uses a name from the user's module**, for example `Positive = Annotated[float, Gt(0)]` with `from __future__ import annotations`. `Annotated[float, Gt(0)]` and `Annotated[float, 0:]` written out already work. [`string-annotations-small.patch`](string-annotations-small.patch) looks the name up in the module of the callable. The first patch, [`string-annotations.patch`](../dec31/string-annotations.patch), also searches the class body.

[`annot_matrix.py`](annot_matrix.py) compares 28 kinds of callables. Both patches agree except for an alias defined in the body of a class, which only the longer patch resolves. `inspect.signature(eval_str=True)` does not resolve it either. The latter also drops all limits if one name is undefined, and `typing.get_type_hints` finds nothing for callable objects and partials ([`std_tools.py`](std_tools.py)). `describe` takes about 18 µs with annotations before and after.

With both patches the full suite passes with Python 3.11 and 3.13 (1045 passed each), 3.14 on macOS (1047) and 3.14 on Linux (1048).

## What the strategy does with a supplied gradient

[`zero_gradient.py`](zero_gradient.py) fits an exponential to 30 Poisson counts. Same numbers on both systems.

| Gradient | Strategy | Valid / accurate | Cost above minimum | Errors | FCN / gradient calls |
|---|---|---|---:|---|---:|
| none | 1 | yes / yes | 4e-6 | 3.10, 0.049 | 81 / 0 |
| correct | 0 | yes / no | 4e-6 | 3.07, 0.049 | 29 / 9 |
| correct | 1 | yes / yes | 4e-6 | 3.10, 0.049 | 47 / 9 |
| doubled | 0 | yes / no | 0 | **2.09, 0.032** | 40 / 12 |
| doubled | 1 | yes / yes | 0 | 3.10, 0.049 | 58 / 12 |
| zero | 1 | **yes / yes** | **680** | 0.89, 0.042 | 31 / 2 |
| zero | 2 | yes / yes | 0 | 3.10, 0.049 | 184 / 8 |

- The comparison with a numerical gradient is commented out in `MnSeedGenerator.cxx`, so no strategy compares them. There is an indirect effect. A numerical Hessian replaces the gradient by central differences and recomputes the EDM. Strategy 2 does this after every search pass and gave no valid wrong result in the five problems of [`strategy_gradient.py`](strategy_gradient.py).
- A correct gradient does not slow down strategy 1. The function calls are equal for a quadratic and fall from 208 to 111 for Rosenbrock.
- Strategy 1 computes the Hessian after a search pass if `Dcovar > 0.05`. Correlations play no role. An uncorrelated quadratic with 20 parameters needs 122 calls at strategy 0 and 393 at strategy 1.
- The scaling advice is right for a quadratic. From 10 to 40 parameters the calls grow from 86 to 327 at strategy 0 and from 172 to 1268 at strategy 1.
- The advice about the tolerance also holds. In 200 fits, strategy 1 with `tol=0.01` ends closer to the minimum than strategy 2 (median 1.9e-7 against 1.4e-6) with fewer calls (62 against 78).

[`strategy-docs-small.patch`](strategy-docs-small.patch) corrects these statements and keeps the rest.

## Warning for a negative density

`UnbinnedNLL` and `ExtendedUnbinnedNLL` with a density below zero, from [`log_warning.py`](log_warning.py). The result is NaN unless noted.

| iminuit | without Numba | with Numba |
|---|---|---|
| 2.18, 2.22 | warning | silent |
| 2.23 to 2.27 | silent, density clipped to a finite cost | silent, clipped |
| 2.28 to 2.33 | warning | silent |
| 2.34 and develop | warning | **warning**, since #1175 |

The binned, least-squares and template costs stay silent for negative or NaN predictions. In 900 fits without a limit ([`nan_trials.py`](nan_trials.py)), 513 visited NaN. 487 of those are valid and all of them agree with the fit that has a limit.

## Two diagnostics

- **Non-finite evaluations.** In 300 fits of a normal distribution with an unlimited width, 297 have a nonzero count and 271 of these are valid ([`nonfinite_signal.py`](nonfinite_signal.py), needs the prototype). The count says little about the quality of a fit.
- **Global correlation.** iminuit had this as `Minuit.gcc` until version 2.0, see [#551](https://github.com/scikit-hep/iminuit/pull/551). It can be computed from `Minuit.covariance` with one line of NumPy, which agrees with Minuit2 to 2e-15 in 400 fits. Limits only rescale the covariance and do not change the coefficients ([`global_correlation.py`](global_correlation.py)).
