# Second review of the iminuit cost function patches

[Upstream repository](https://github.com/scikit-hep/iminuit) · Public documentation: [scikit-hep.org/iminuit](https://scikit-hep.org/iminuit/)

Base: iminuit `27c13b6c`. macOS arm64 and Linux x86-64, Python 3.14, NumPy 2.5.5, SciPy 1.18.1, Numba 0.68.1. The patches under review are in [dec31](../dec31/).

## Results a user can see

| Input | develop | with the patch |
|---|---|---|
| Unbinned fit of 1,000 normal values and one outlier at 50, gradient supplied | Invalid after 8,073 calls | Valid after 28 calls. Same result as without a gradient |
| Template fit started with all yields at 0 | Valid fit with yield 0 and cost 0 | One template: yield 677.8. Two templates: DA and ASY still end in a wrong minimum, JSC finds the right one |
| Histogram with big-endian float counts, as in FITS files, with Numba | `TypingError` | Works |
| Mask array edited after it was assigned to a binned cost | Broadcast error from Numba | Mask unchanged |
| ASY template fit, template with 1e10 entries | Error of the first yield 32.7, numerical gradient | 41.4 |
| ASY template fit, template with 1e11 entries or more | Invalid | Valid |
| Masked `BinnedNLL`, model 28 standard deviations away from the selected bins | Gradient wrong by a factor 19, NaN from 29 | Agrees with finite differences |
| `BinnedNLL` shape fit with 1e11 to 1e12 events | Invalid | Valid in 7 of 8 fits. Still invalid at 1e14 |

## Two smaller patches

- [asy-poisson-small.patch](asy-poisson-small.patch) replaces `asy-poisson-limit.patch`. It changes only the value, in five lines. All 18 fits in `asy_fit.py` are valid. The larger patch is more accurate for counts above 1e6 and for the gradient, but the cost takes 3 to 4 times as long for up to 1,000 bins.
- [binned-input-dtype.patch](binned-input-dtype.patch) replaces `cost-mixed-dtypes.patch`. It converts the input once, does not depend on the deviance patches, and also covers unbinned data passed to a Numba model. Direct calls of `poisson_chi2`, `multinomial_chi2` and `chi2` with such arrays still fail.

[unbinned-zero-density-test.patch](unbinned-zero-density-test.patch) adds the outlier case to `unbinned-pdf-gradient.patch`.

## Counterexamples

- `poisson-deviance-scale.patch`: with float32 counts and no Numba the cost jumps where the series starts, by 0.38 at 1e6 counts. A fit with 1e8 events became invalid. `float32_counts.py` shows it. Using one float type for both logarithms removes the jump.
- `contour-incomplete.patch`: of 300 fits with two non-negative parameters, `draw_mncontour` drew 284 on develop and 190 with the patch (macOS, 100 points). The 94 partial polygons are mostly close to the exact region: the median area ratio is 0.977 and 82% are within 10%.
- `constraint-dense-scale.patch`: with units that differ by 1e10 or more between nearly uncorrelated parameters, the penalty is as wrong as on develop. Inverting the correlation matrix instead gives errors below 1e-15 for that case.
- `template-weight-scale.patch`: fits with weights of 1e-20 or smaller fail with and without the patch.

## Scripts

Run each script with `PYTHONPATH` set to the `src` folder of the tree under test, which needs the compiled extension. `float32_counts.py`, `input_dtypes.py` and `timing.py` take the argument `nonumba`.

| Script | Checks |
|---|---|
| `asy_grid.py`, `asy_fit.py` | ASY cost and derivatives against 120 digits, and fits with growing templates |
| `unbinned_underflow.py` | Densities that underflow to zero |
| `template_zero.py` | Template fits started at zero |
| `input_dtypes.py` | Byte order and float types |
| `float32_counts.py` | Single-precision counts |
| `masks_and_empty_input.py`, `binned_and_template_edges.py` | Masks, empty input, tails, shapes, small weights |
| `dense_constraint.py` | Dense constraints with mixed units |
| `contour_api.py`, `contour_area.py` | Partial contours |
| `timing.py` | Time per call of cost and gradient |
