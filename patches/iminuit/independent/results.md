# Independent review of the iminuit patches

The checks used macOS arm64, Python 3.14.10, NumPy 2.5.5, SciPy 1.18.1 and Numba 0.68.1. The baseline was iminuit `27c13b6c` with Minuit2 6.42.00. The initial candidate was the combined batch described in the [iminuit audit](../../../iminuit-audit.md). Run each probe with the branch under test installed. The findings below identify the initial candidate where it differed from the baseline.

## SciPy HESSE candidate

Hold the unconditional change to the finite-difference seed. [The probe](scipy-hesse-grid.py) starts L-BFGS-B at the exact minimum of `1e6 + (x / 1e4)^2`, with initial error `1e4` and limits `(-100, 100000)`. The standard deviation from the analytical curvature is `1e4`. Its relative error was 0.0295% on the baseline and 74.9021% on the candidate. Both returned valid minima and reported accurate covariance.

The optional `--grid` run checks 1,728 one-parameter quadratics across scales, offsets, bounds, initial step sizes and strategies. A pass requires a valid result, an accurate covariance flag and a relative standard deviation error below 2%.

| | Passed | Gained | Lost |
|---|---:|---:|---:|
| Baseline | 912 | | |
| Candidate | 942 | 216 | 186 |

The published 2,016-case experiment samples a different set of quadratics. It omits arbitrary additive objective offsets and different positions of the bounds relative to the curvature scale.

## Contour bounds and incomplete results

The [seed-7 experiment](contour-limit-grid.py) recreates the earlier 302-case result. It uses the default 68% contour and bounds only the first parameter for half the trials. The [seed-20261230 experiment](../dec31/contour-grid.py) uses a unit-cost contour and bounds both parameters in every trial.

| Experiment and implementation | Fits | Raw contours with fewer than 16 vertices | Raw contours outside a limit | Exceptions with interpolation requested | Returned arrays with vertices outside a limit |
|---|---:|---:|---:|---:|---:|
| Seed 7, baseline | 2,000 | 1,089 | 302 | 302 | 0 |
| Seed 7, rounding clamp | 2,000 | 1,089 | 302 | 2 | 0 |
| Seed 7, initial incomplete-contour candidate | 2,000 | 1,089 | 302 | 0 | 294 |
| Seed 7, revised incomplete-contour candidate | 2,000 | 1,089 | 302 | 2 | 0 |
| Seed 20261230, baseline | 2,000 | 1,095 | 56 | 56 | 0 |
| Seed 20261230, rounding clamp | 2,000 | 1,095 | 56 | 0 | 0 |

In the seed-7 grid, the two material violations were `0.000773957613958931` and `0.004093571420662023` at zero-based trials 317 and 953. The incomplete-contour candidate returned early before validating limits when interpolation was requested. Both material violations and 292 rounding violations escaped in partial arrays. In the seed-20261230 grid, the largest violation was `1.11e-16`.

The revised candidate preserves the two exceptions. All 1,089 raw partial contours in the seed-7 grid emit a warning when called without interpolation.

The [API probe](api-oracles.py) checked the squared radii of the 8- and 9-sigma contours for a circular quadratic. The patched radii match the complementary-error-function reference within `1.2e-15` relative to the squared radius. The baseline missed by `5.4e-4` at 8 sigma and produced zero vertices at 9 sigma. At 40 sigma, the patched conversion falls within the Gaussian Mills-ratio bounds.

## Cost functions and callable compatibility

[The analytical cost checks](cost-oracles.py) passed all 29 comparisons on the initial combined batch. The checks cover two-dimensional and mixed-float deviance inputs, a masked tiny-probability gradient, a parameterless two-dimensional gradient, unbinned scores and covariance near the density floor, dense constraint covariance near the subnormal range, an empty sum, mask assignment, and template fits started with zero yield.

[The scale extremes](cost-regressions.py) and [the callable checks](api-oracles.py) exercise additional cases. The original timing and random-fit comparisons do not cover the inputs below.

| Case | Baseline | Initial candidate | Expected |
|---|---|---|---|
| ASY with zero observations, mean `1e-309`, variance 1 | 711.4987937351601 | Infinity and three warnings | 711.4987937351601 |
| Soft-L1 gradient with standardized residual `1e-100` and standardized model derivative `1e400` | `-2e300` | Negative infinity and a warning | `-2e300` |
| ASY zero-yield right derivative with variance-to-mean ratio above float range and a small data scale | `1e305` | Infinity and a warning | `1e305` |
| Normal constraint assigned diagonal covariance `[inf, 2]` at residual `(3, 1)` | Value `0.5`, gradient `[0, 1]` | `ValueError` | Zero contribution from the unconstrained coordinate |
| Shallow copy of a Minuit subclass with a thread lock | Copies, discarding the subclass attribute | `TypeError` | Separate fit state, shared subclass attribute |
| Callable with class-local `Domain` sharing a name with a different module alias | Unbounded | Module bounds `(0.25, 4.0)` | Class bounds `(-1.0, 3.0)` |
| Poisson deviance with a non-native-endian integer count array | Numba `TypingError` | Numba `TypingError` | 0.09392934076372761 |
| ASY with four observations, mean three and variance `1e-308` | NaN | NaN | 1.7836046756755066 |

The copied plain Minuit instances had independent views and counters and shared their callable. The partial of an instance with a module-level alias correctly inherited its limits despite a separate unresolved annotation.

A near-zero variance in ASY can overflow the intermediate negative binomial shape even when the Poisson limit is representable. This last ASY case existed on the baseline. The new tiny-mean regression instead comes from forming the reciprocal when the negative binomial rate is subnormal. Both arithmetic limits are defined for the stated inputs.

The revised ASY, soft-L1, weighted template, diagonal covariance and mixed-dtype branches return the expected values for their respective rows without warnings. The revised copy also preserves the subclass lock by reference and keeps the fit state independent.

The first annotation revision resolved the direct class-local alias. It also read aliases from the runtime object's entire class hierarchy. A subclass that only shadows the alias then changes the inherited method's limit. A subclass that declares its own method can pick up an alias from a base class even when the method's lexical scope resolves the global alias. The API probe exercises both cases.

The final annotation revision resolves limits in the method's declaring class and passes both checks. It also ignores an arbitrary annotation defined as a NumPy array, which previously raised while comparing the resolved array with the empty-annotation sentinel. The final annotation and shallow-copy checks passed on Python 3.11 and 3.14.

[The ASY stress probe](asy-stress.py) compared both derivatives and the objective against 115-digit arithmetic. It samples 350 cases with mean from `1e-5` to `1e12` and variance divided by squared mean from `1e-40` to `1e5`. The baseline exceeded a normalized error of `1e-7` for 239 values, 132 mean derivatives and 230 variance derivatives. The revision passed all three checks on all 350 cases. Its largest normalized errors were `3.40e-9` for the value, `9.01e-14` for the mean derivative and `7.46e-14` for the variance derivative.

## Minuit2 update trial

[The update probes](minuit2-update-oracles.py) use separate Gaussian data and a different wide-limit start. The first HESSE evaluation from 1.25 in `(0, 1e9)` was 953.6740132598532 on Minuit2 6.42.00 and 1.2500000000050466 in the ROOT master trial. The trial retained that value.

For three independent float32 Gaussian samples, MIGRAD was valid on both variants. The mean profile had two valid endpoints on the bundled version. The lower endpoint was marked invalid on the ROOT trial in all three cases. Its numerical displacement still differed from the analytical Gaussian profile displacement by less than 2.5%.
