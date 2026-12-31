# Seven small iminuit changes, finished

[Upstream repository](https://github.com/scikit-hep/iminuit) · Public documentation: [scikit-hep.org/iminuit](https://scikit-hep.org/iminuit/) · Follows the [review of the cost patches](../jan01-review/) and [of the annotation patches](../jan01-b3/)

Base: iminuit `ab2994c5`, except for the patches that build on [#1389](https://github.com/scikit-hep/iminuit/pull/1389), [#1390](https://github.com/scikit-hep/iminuit/pull/1390) or another patch here. Python 3.14, NumPy 2.5.5, SciPy 1.18.1, Numba 0.68.1.

| Patch | Example | before | after |
|---|---|---|---|
| [asy-poisson-small](asy-poisson-small.patch) | One template with 1e11 entries, method `asy` | Invalid, error 0.0006 | Valid, error 14.3 |
| [template-zero-yields](template-zero-yields.patch) | One template, start at yield 0 | Valid with yield 0 and cost 0 | Yield 29.9 for 30 events |
| [template-impossible-bins](template-impossible-bins.patch), after template-zero-yields | Two templates, start (100, 0) | Valid at (192, 0), cost 5.03 | (102, 151), cost 0.05 |
| [constraint-scale-small](constraint-scale-small.patch) | `NormalConstraint` with a float32 error of 1e-25 | Penalty is infinite or NaN | 9 at three errors |
| [multinomial-deviance-small](multinomial-deviance-small.patch), after #1389 | 40 `BinnedNLL` fits with 1e11 events | 12 valid | 40 valid |
| [string-annotations-namespace](string-annotations-namespace.patch), after #1390 | Limit from an alias in the user's module | Ignored | Used |
| [contour-partial-warning](contour-partial-warning.patch) | 94 of 300 contours have fewer points than requested | No message | Warning, still drawn |

## Tests

| Patch | macOS arm64 | Linux x86-64 | `test_cost.py` without Numba, macOS and Linux |
|---|---|---|---|
| develop | 1046 | 1047 | 327, 328 |
| asy-poisson-small | 1062 | 1063 | 343, 344 |
| template-zero-yields | 1049 | 1050 | 330, 331 |
| template-impossible-bins | 1053 | 1054 | 334, 335 |
| constraint-scale-small | 1053 | 1054 | 334, 335 |
| multinomial-deviance-small | 1054 | 1055 | 338, 339 |
| string-annotations-namespace | 1047 | 1048 | 327, 328 |
| contour-partial-warning | 1051 | 1052 | 327, 328 |

All pass. `cost.py` and `minuit.py` have 100 % line coverage with each patch. `util.py` misses the same four lines as develop in this environment. string-annotations-namespace also passes on Python 3.11 and 3.13 (1045 each).

A parallel first test run can leave a broken Numba cache behind. One run on Python 3.11 failed with `can't unbox array from PyObject` until the cache files were deleted.

## ASY template cost

Largest absolute error of the value over 300 random points per region, from [asy_grid.py](../jan01-review/asy_grid.py) with 120 digits. "beta function" is the five-line patch of the first review.

| Region | develop | beta function | this patch |
|---|---|---|---|
| 1 to 1e4 counts, 1 to 1e6 template entries | 2e-9 | 2e-9 | 2e-11 |
| 1 to 1e6 counts, 1e6 to 1e12 entries | 5e-3 | 8e-4 | 3e-9 |
| 1 to 1e6 counts, 1e12 to 1e40 entries | 5e5 | 1e-8 | 3e-9 |
| 1e6 to 1e12 counts | 2e12 | 32 | 5e-3 |
| Relative error of the derivative by the mean, worst region | 21 | 21 | 8e-12 |

- The beta function did not repair the gradient, which `Template` passes to Minuit by default. With 1e14 entries the fitted yields were off by 0.07 and 0.19. With 1e8 entries one error was 42.9 instead of 41.4.
- The beta function also returned a finite cost for a count below -1, where develop returns NaN. This patch keeps NaN.
- What remains: above 1e6 counts per bin the rounding of the count terms grows, up to 5e-3 at 1e12 counts.
- Time on macOS for 20 bins: value 10 to 20 microseconds, gradient 20 to 27. For 100,000 bins both take 1.4 to 1.8 times as long.

## Templates with yields at zero

100 data sets with sampled templates per case, all yields started at zero ([template_zero_toys.py](template_zero_toys.py)). Number of fits that reach the right minimum, with and without a gradient:

| Templates | Method | develop | template-zero-yields | template-impossible-bins |
|---|---|---|---|---|
| 1 | da, jsc, asy | 0 | 100 | 100 |
| 2 | da, asy | 0 | 0 | 93 |
| 2 | jsc | 0 | 7 | 100 |

There are two reasons for a wrong end point with two templates.

1. A bin with events is skipped if the sum of the templates is zero there. With the background yield at zero, the bins outside the signal peak drop out of the cost, which makes this point look good. template-impossible-bins returns infinity in this case.
2. DA and ASY have a real local minimum at zero background if the signal template has less than about one entry in the outer bins. In the example of the first review the cost at (677.8, 0) is 1243.6 and its derivative by the background yield is +1818. The cost rises to 1518 at a background yield of 1 and then falls to 6.2. No change of the code can remove this, only another start.

Price of template-impossible-bins: if a yield is fixed at zero and only that template has entries in a bin with events, the cost is infinite and the fit is invalid. With 300 entries per template and the signal fixed at zero this happened in 184 of 300 data sets ([template_fixed_yield.py](template_fixed_yield.py)). On develop these fits are valid but ignore the events.

## BinnedNLL with large counts

Valid fits of 40, macOS ([multinomial_fits.py](multinomial_fits.py)):

| Events | before, no gradient | after | before, gradient | after |
|---|---|---|---|---|
| 1e10 | 40 | 40 | 40 | 40 |
| 1e11 | 12 | 40 | 11 | 40 |
| 1e12 | 0 | 28 | 1 | 29 |
| 1e13 | 0 | 1 | 0 | 1 |

From 1e12 on the rounding of the normalization dominates. The patch replaces the sum by `poisson_chi2(n, mu) - 2 * sum(mu - n)`. A separate series for the multinomial case, 45 lines longer, gave the same number of valid fits within 3.

## Partial contours

300 fits with two correlated parameters and a lower limit of zero ([contour_draw.py](contour_draw.py)):

| | macOS | Linux |
|---|---|---|
| Drawn, develop and patch | 284 | 285 |
| Drawn, with the new warning | 94 | 112 |
| Area of these within 10 % of the exact region | 77 | 91 |
| No point found, `ValueError` before, `RuntimeError` with a clear text now | 16 | 15 |

`experimental=True` is not a way out here. Its area is within 10 % in only 81 of the 300 fits.
