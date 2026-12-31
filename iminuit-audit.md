# iminuit audit, 2026-12-31

The comparison starts at iminuit `27c13b6c`, with Minuit2 `035820a7` from ROOT 6.42.00. The [patches and test instructions](patches/iminuit/dec31/) correspond to local branches. The refreshed [release planning](next.md#iminuit) describes the intended Minuit2 update.

The [independent review](patches/iminuit/independent/results.md) found a real covariance regression in the SciPy candidate. That patch is on hold. It also exposed problems with partial contours, extreme scales, subclass copying and annotation lookup in earlier drafts. The revised branches include focused tests. The [validation record](patches/iminuit/dec31/validation.md) lists the separate source builds. The [batch replay](patches/iminuit/dec31/README.md#rebuild-the-reviewed-batch) reconstructs the tested package changes from the patches alone.

## Checking a supplied gradient

[Strategy and gradient example](fit-cases/gradients/README.md) · [Documentation patch](fit-cases/gradients/strategy-gradient.patch)

A zero gradient can yield a valid fit with EDM zero and a covariance marked accurate at strategy 1. The local branch `strategy-gradient` corrects the API explanation and adds a tested example to the FAQ. Two directions and eight FCN calls were enough to detect all 824 doubled gradients that differed from the truth at the selected starting points. Changed single components sometimes escaped. Use this as a quick diagnostic.

## Contours, post-SciPy HESSE and API fixes

| Local branch | Result |
|---|---|
| [`contour-rounding`](patches/iminuit/dec31/contour-rounding.patch) | In 2,000 deliberately bounded quadratic fits, 56 interpolations raised because a vertex exceeded a parameter limit by at most `1.11e-16`. Applying a tolerance proportional to the contour scale removed all 56 exceptions. A separate test checks that points materially outside a limit still raise. Raw contour points are unchanged. |
| [`contour-incomplete`](patches/iminuit/dec31/contour-incomplete.patch) | An incomplete contour emits a warning and returns an open array, including shape `(0, 2)` when empty. With interpolation requested, partial vertices go through the same tolerance and bounds check as complete vertices. The matrix plots partial points and `draw_mncontour` raises when it cannot draw a closed contour. Apply after `contour-rounding`. |
| [`scipy-hesse-step`](patches/iminuit/dec31/scipy-hesse-step.patch) | **Held.** The original 2,016-case grid gained 18 correct fits with no losses. The independent 1,728-case grid varied objective offsets and bound positions and found 216 gains and 186 losses. One exact quadratic with analytical standard deviation 10,000 had relative standard-deviation error of 0.0295% before and 74.9021% with the patch, despite valid and accurate flags. The revised combined batch excludes this change. [Independent evidence](patches/iminuit/independent/results.md#scipy-hesse-candidate) |
| [`scipy-hesse-scalar`](patches/iminuit/scipy-steps/) | **Experiment only.** An independent curvature check for a single free parameter fixed the narrow-limit example. Across 111,544 comparisons it gained 7,336 passes without losing a pass. It adds 14 objective calls on the example. [Resetting the step explicitly](patches/iminuit/scipy-steps/#explicit-reseed) works with the released API and took 13 calls in total. |
| [`contour-sigma`](patches/iminuit/dec31/contour-sigma.patch) | Compute the chi-square level from the normal log survival probability. The contour tests at 8 and 9 sigma compare with the analytical quadratic radius. The probability conversion is finite at 40 sigma. The full contour algorithm can still fail to follow such a distant contour. |
| [`copy-minuit`](patches/iminuit/dec31/copy-minuit.patch) | A shallow copy owns its parameter views, fit state, counters and covariance while sharing user callables and subclass attributes. Tests exercise mutation before and after a fit, reuse in HESSE, and a lock stored in a subclass slot. |
| [`string-annotations`](patches/iminuit/dec31/string-annotations.patch) | Resolve string annotations in the callable’s module and the declaring class for a bound method or callable instance. Tests check inherited and overridden methods, non-limit annotations that resolve to an array, and unresolved deferred annotations. |
| [`unbinned-log-warning`](patches/iminuit/dec31/unbinned-log-warning.patch) | Restore quiet evaluation of the logarithm for an invalid trial density. Numerical results still propagate to the optimizer. The NumPy warning introduced in 2.34.0 reached downstream tests configured to raise on warnings. [Downstream report](https://github.com/legend-exp/pygama/pull/739) |
| [`citation-doi`](patches/iminuit/dec31/citation-doi.patch) | Point the citation metadata to the same project DOI as the README. The previous DOI is a version-specific record for 2.21.0. The newest registered archive is 2.32.0. The patched file passes the CFF 1.2 schema check. [Project record](https://api.datacite.org/dois/10.5281/zenodo.3949207) · [Previous record](https://api.datacite.org/dois/10.5281/zenodo.7695764) |

The two 2,000-fit contour grids use different centers, bounds and confidence levels. The corrected incomplete branch warns for all partial contours that the respective probes found.

| Grid | Partial contours | Exceptions on baseline | Exceptions with rounding fix | Arrays outside either axis after the first incomplete fix | Exceptions and out-of-bounds arrays after review |
|---|---:|---:|---:|---:|---:|
| [Seed 7](patches/iminuit/independent/contour-limit-grid.py) | 1,089 | 302 | 2 | 294 | 2 exceptions, 0 out of bounds |
| [Seed 20261230](patches/iminuit/dec31/contour-grid.py) | 1,095 | 56 | 0 | 56 | 0 exceptions, 0 out of bounds |

The two remaining seed-7 exceptions exceeded the limits by `0.0007739576` and `0.0040935714`. For seed 20261230, the largest excess was `1.11e-16`. A plotting regression test checks that requesting fewer interpolation points than the contour size still produces a complete path.

## Regression tests for the Minuit2 update

- [`minuit2-master-trial`](patches/iminuit/dec31/minuit2-master-trial.patch) is rebased onto `27c13b6c` at `89c5c0fa`. Its nine commits preserve the earlier trial history, including both reverted experiments. The branch still records the original Minuit2 Git link. For the trial builds, the standalone source was populated from ROOT master `5a24534344` outside the checkout.
- [`minos-float32-test`](patches/iminuit/dec31/minos-float32-test.patch) compares MINOS on a Gaussian objective evaluated in float32 at precision `1e-7` with the double-precision fit. On macOS and Linux, the bundled Minuit2 passes. The unmodified ROOT master snapshot marks the interval for the mean invalid even though MIGRAD converges.
- [`hesse-wide-limit-test`](patches/iminuit/dec31/hesse-wide-limit-test.patch) covers [#1106](https://github.com/scikit-hep/iminuit/issues/1106). For a requested start value of 1.5 and limits `(0, 1e9)`, 6.42.00 first evaluates at 953.674. The trial evaluates at 1.5 and retains that value on both platforms. Keep the test with the Minuit2 update.
- On the same ROOT master core, removing the Python workarounds changed 36 of 1,181 cases across 3,721 recorded steps. All changes came from HESSE with every parameter fixed. The warning remained, and the result recorded zero EDM and a zero covariance. The trial leaves HESSE’s explicit precision and `update_fmin` in use. The tracking issue update reflects those two findings. Eight of the 17 upstream fixes are on the 6.42 patch branch. [Tracking issue](https://github.com/scikit-hep/iminuit/issues/1351)

## Numerical cross-check of the cost functions

[The check script](patches/iminuit/cost-audit/check.py) runs 3,752 quantitative comparisons on the baseline and the combined fixes. It covers the two unbinned likelihoods, the two binned likelihoods, all three template methods, least squares with linear, soft L1 and custom losses, normal constraints, sums, and the standalone statistical functions. It compares with direct formulas, independently profiled nuisance parameters and five-point finite differences and checks weights, masked, single-bin and two-dimensional data, expected counts, pulls, `ndata`, and unbinned Fisher information and covariance. The `--edges` argument prints additional reproducible cases.

[The fit comparison](patches/iminuit/cost-audit/fits.py) ran 500 deterministic MIGRAD and HESSE fits against the base and combined versions. All 500 were valid both times. The maximum movement was `3.92e-8` times the fitted error. The largest relative change of a fitted error was `1.08e-5`. The exact comparison includes the fitted values and errors, objective, status, call counts and warning counts.

| Family | Fits | Exact records | Largest fitted shift in units of the error | Largest relative error change |
|---|---:|---:|---:|---:|
| Binned | 125 | 98 | `6.32e-9` | `1.70e-6` |
| Least squares with a constraint | 125 | 30 | `1.12e-12` | `7.71e-7` |
| Templates | 125 | 4 | `3.92e-8` | `1.08e-5` |
| Unbinned | 125 | 125 | 0 | 0 |

### Confirmed and patched

| Local branch | Reproducer and fix |
|---|---|
| [`binned-empty-mask`](patches/iminuit/dec31/binned-empty-mask.patch) | A shape-only likelihood with all bins masked divided by zero although its cost is zero. It now returns zero predictions and gradient, zero `ndata`, and NaN pulls for excluded bins. |
| [`binned-mask-gradient`](patches/iminuit/dec31/binned-mask-gradient.patch) | A tiny selected probability, of order `1e-175`, underflows when squared, yielding a NaN gradient. Applying the quotient rule before division gives the same gradient as finite differences. |
| [`binned-parameterless-gradient`](patches/iminuit/dec31/binned-parameterless-gradient.patch) | Both binned likelihoods failed to reshape a zero-dimensional parameter gradient. A fixed component of a cost sum now returns an empty gradient. |
| [`unbinned-pdf-gradient`](patches/iminuit/dec31/unbinned-pdf-gradient.patch) | At the smallest normal float64 density, the old unbinned gradient was −2 where the derivative of the returned value is −1. Both unbinned implementations now use the same PDF offset for the objective and the score. |
| [`soft-l1-gradient-scale`](patches/iminuit/dec31/soft-l1-gradient-scale.patch) | For residual and error of magnitude `1e-310`, the gradient was NaN instead of approximately −1.41421. Normalize the factors before multiplying if the quotient is representable. If it overflows, multiply by the standardized slope first. The revised gradient stays finite at −2e300 for an extreme but representable small-residual case. |
| [`constraint-scale`](patches/iminuit/dec31/constraint-scale.patch) | With diagonal errors between `1e-200` and `1e200`, squaring the errors or taking the inverse could make a finite Gaussian penalty non-finite. Use the original standard deviations for the diagonal objective and gradient. A positive infinite diagonal covariance still leaves that parameter unconstrained. |
| [`constraint-dense-scale`](patches/iminuit/dec31/constraint-dense-scale.patch) | Dense covariance with entries around `1e-310` gave NaN at a finite standardized residual. Whiten the residual with the inverse Cholesky factor. The reproducer now gives a penalty of 2. Apply after `constraint-scale`. |
| [`template-input-shape`](patches/iminuit/dec31/template-input-shape.patch) | Reject weighted templates that provide one or three trailing fields. Both failures now use the constructor’s shape error. |
| [`poisson-deviance-scale`](patches/iminuit/dec31/poisson-deviance-scale.patch) | At `n = 1e16` and `mu = 1e16 + 2`, the old deviance was 4. The patch returns `3.9999999999999994e-16`, matching the 70-digit decimal reference. The Numba loop retains a fast path for equal-shaped vectors. |
| [`multinomial-deviance-scale`](patches/iminuit/dec31/multinomial-deviance-scale.patch) | For observed counts `[1e16, 1e16]` and predictions `[1e16 + 2, 1e16 - 2]`, `multinomial_chi2` returned approximately 142.1. Keeping the linear terms separate gives the expected `8e-16`. Apply after `poisson-deviance-scale`. |
| [`cost-mixed-dtypes`](patches/iminuit/dec31/cost-mixed-dtypes.patch) | Float16 observations and non-native-endian integer observations could enter Numba and fail. Check the input dtypes and byte order together and evaluate unsupported cases in NumPy. Apply after `multinomial-deviance-scale`. |
| [`asy-poisson-limit`](patches/iminuit/dec31/asy-poisson-limit.patch) | At `n = 4`, `mu = 3`, variance `1e-14`, the ASY cost was 16 instead of about 1.7836046757. Use log-beta and combine the near-saturation terms before evaluating them. A scaled asymptotic digamma difference keeps the derivatives accurate. Across [1,000 reference cases](patches/iminuit/cost-audit/asy-reference.py), the base exceeded normalized absolute error `1e-8` in 649 values, 449 mean derivatives and 705 variance derivatives. The patch has zero failures at that threshold. The revised log probability does not require the reciprocal of a subnormal beta, so the cost for zero observations and mean `1e-309` remains approximately 711.498793735. [Stirling and digamma expansions](https://dlmf.nist.gov/5.11) |
| [`template-weight-scale`](patches/iminuit/dec31/template-weight-scale.patch) | Scaling the data weights by `1e-155` should preserve the cost and rescale the gradient. Applying the histogram scale in two multiplications avoids overflow in the intermediate squared factor. All three methods pass, including the right derivative when one yield is zero. The weighted ASY ratio uses exponent scaling so the representable derivative `1e305` survives an unweighted ratio above float64 range. |
| [`template-zero-expectation`](patches/iminuit/dec31/template-zero-expectation.patch) | A template cost could report a perfect zero even with positive observations and no positive prediction in any selected bin. This case now returns infinity. The case where individual bins lack support needs separate compatibility work. |
| [`empty-cost-sum`](patches/iminuit/dec31/empty-cost-sum.patch) | An empty cost sum, including `CostSum(0)`, raised while trying to find the largest verbosity. It now represents a constant zero with no parameters or data. |
| [`mask-input-copy`](patches/iminuit/dec31/mask-input-copy.patch) | A later write to a caller’s mask array could desynchronize the mask from the data cached at assignment. Assigning the mask now copies it. |

The [one-bin HESSE check](ports/cost-fits/README.md#regression-on-iminuit-develop) extends the Poisson fix with an end-to-end regression. The single-commit branch `poisson-deviance-fit` contains the same production change and adds the [fit test](ports/cost-fits/poisson-fit-test.patch). On both platforms 72 of 216 fits passed the independent target before the change and all 216 passed afterward. The separate 24-patch batch retains its original commit IDs and test counts.

### Confirmed and held

- **Positive counts at exactly zero binned model probability.** With 7 observed events and zero predicted rate, `ExtendedBinnedNLL` returns 13.2427420868 instead of infinity. Returning infinity for every occupied bin with zero predicted probability breaks the existing multinomial zero convention and the analytical-gradient negative-weight fit in the test suite. Revisit the model-domain rule and the way fits move from a zero prediction before changing it.
- **ASY at unrepresentably large shape.** A mean of 3, count 4 and variance `1e-308` can overflow the negative-binomial shape even though its Poisson limit is representable. This case already failed on the baseline and remains open.
- **Mask mutation through the getter and direct in-place data edits.** Assigning a mask is safe against later changes to the caller’s input. Editing the array exposed by the mask getter or by a data property can still bypass refresh of the cached selection. Changing the getter or recalculating the selection on every evaluation has a broader compatibility and performance effect.

## Validation

The baseline suite passed 1,055 tests with two skips on macOS arm64, and 1,056 tests with one skip on Linux x86-64 using the offscreen Qt platform. The rebased trial passed the same suites. The reviewed combined run of 24 develop-based patches and the local change from #1380 passed 1,144 tests with two skips on macOS and 1,145 tests with one skip on Linux. It excludes the held SciPy HESSE change. On macOS, the combined run also achieved 100% Python statement coverage. The #1106 test ran separately with the ROOT master trial and passed. The [per-branch validation](patches/iminuit/dec31/validation.md) lists the 26 passing source-archive runs and hook runs. Each functional contribution has regression tests that fail before the change. The DOI-only change was checked using the schema and DataCite metadata.

The main environments used Python 3.14, NumPy 2.5.5 and SciPy 1.18.1. Linux used GCC 16.2.1. A separate macOS build with Python 3.11, NumPy 1.26.4 and SciPy 1.12.0 passed 966 tests with 124 skips in a minimal environment without Numba and the plotting packages. The expanded numerical audit also passes with Numba disabled. The checks do not include Windows or PyPy.
