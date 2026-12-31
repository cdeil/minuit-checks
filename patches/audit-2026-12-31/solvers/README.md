# MINUIT2 solver audit at `5a24534344`

The four numerical fixes and two supplemental call-count fixes each include a deterministic regression in `math/minuit2/test/testMinuit2.cxx`. The new tests failed against the original source and passed with the patches on macOS arm64 and Linux x86-64. The numerical comparisons below used standalone Minuit2 archives. The weighted-likelihood example used the full ROOT build.

| Patch | Defect and measured correction |
|---|---|
| [Combined call budget](combined-budget.patch) | On a two-parameter Rosenbrock function with a 60-call budget, MIGRAD finishes at 1.28055 after 65 calls. Combined minimization continued from the original seed and returned 655.573 after 71 calls. The patch preserves MIGRAD's point, call count and call-limit status. |
| [Line search at zero](line-search-zero-baseline.patch) | From `x=1` with direction `−128`, line search returns the exact minimum of `x²` and returns the starting point for `x²−1`. Its retry condition compares an unchanged objective value with zero using a strict inequality. Including equality lets both minimize at `x=0`. |
| [Scaled FUMILI dogleg](fumili-scaled-dogleg.patch) | FUMILI uses `‖D p‖` to decide if the Newton step fits in the scaled trust region. It then intersects the dogleg with a sphere in unscaled coordinates. For `200 x²` from `x=1`, the first scaled trial is `x=0.7` with scaled length 6 for radius 0.3. It eventually exceeds the call budget at `x≈8.59×10⁴⁵`. The patched first trial is `x=0.985` and the fit converges in seven objective calls. |
| [SIMPLEX flat extrapolation](simplex-flat-extrapolation.patch) | Three equal values along an expansion direction leave both terms of the parabolic interpolation ratio at zero. The flat branch now uses the existing reflection or expansion fallback. In 24 constant and quantized one- to five-parameter cases with limits and precision controls, the number of cases receiving a nonfinite callback coordinate went from 24 to zero. |

## Independent comparisons

The combined campaign crossed three objective families with 2, 3 and 5 parameters, seven budgets, three strategies, analytical or numerical gradients, limits and a coarse precision. Across 15,120 macOS comparisons, 3,631 combined fits spent additional calls after the first MIGRAD exhausted its budget. The fallback discarded the better MIGRAD point in 3,599 of those. With the patch the result always matches MIGRAD when that stage has used its budget. A separate nonsmooth and nonconvex sweep covered 247 cases where MIGRAD failed with calls available. Every paired result was identical. Linux gives 3,632 and 3,600 respectively for the budget sweep.

The line-search grid crossed exact quadratics and quartics, signed starting displacements, overshoot factors, objective units and offsets, and two precision settings. The patch improves 634 of 12,000 outcomes on macOS and 684 on Linux. Every changed case starts at objective value zero. No sampled gap worsens and every returned value agrees with the objective at the returned point. The patched search still makes no descent in 380 of the deliberately difficult cases on each platform.

Two FUMILI campaigns each used 1,350 cases per method, including independent and coupled residuals, nonlinear residuals, strategies 0 through 2, two call budgets, and widths spanning six or eight orders of magnitude. The line-search and unscaled trust-region results are identical with and without the dogleg patch. In scaled mode on both platforms, first trials exceeding the scaled radius fall from 941 to zero and fits with accepted ascents from 885 to zero. Validity improves from 2,012 to 2,628 of 2,700. Of four previously valid cases that become invalid, all request 20 calls and the original spends 21 to 25. Two patched cases reach negligible objective gaps with a failed covariance check. The other two reach the call limit before descending as far after restricting the first step to its proper radius. The initial radius formula, HESSE budgets and FUMILI status policy are separate from the dogleg correction.

## What SIMPLEX validity measures

The historical 400-case replay reproduces 239 valid diagonal 10-dimensional fits, of which 97 end more than 1 `Up` above the known minimum. The worst valid fit is 10.2632 `Up` high with a reported EDM of 0.07044 `Up`. With adjacent-coordinate correlation 0.45, 119 of 256 valid results are more than 1 `Up` high. The counts agree on both platforms. [Replay source](simplex.cxx)

`SimplexParameters::Edm()` is the difference between the largest and smallest objective values at the current vertices. Comparing this spread with the tolerance gives no upper bound on the gap to the true minimum. For example, `(x−3)²+(y−3)²` started at `(0,0)` with both steps set to `0.0001` returns a valid gap of 17.9952 `Up` in seven calls. Its final vertex spread is 0.00420 `Up`. Changing both supplied steps to 0.5 reduces the gap to 0.00588 `Up`.

In a diagnostic build recording the final simplex vertices in the historical diagonal 10-dimensional cases, the 97 high-gap simplices have a median smallest-to-largest edge singular-value ratio of `1.65e−16` after scaling coordinates by the known widths. Low-gap cases can have similarly flattened simplices. Final centroid insertion also explains all 161 invalid diagonal fits. The vertex spread is at most 0.1 before that insertion and rises above 0.1 when the new minimum expands the range. All 161 finish below their 1,700-call budget.

In an independent mixture of diagonal and correlated quadratics, 59 of 256 valid 10-dimensional fits exceed 1 `Up` at tolerance 0.1 with the starting step set to half the true coordinate width. Tightening tolerance to 0.001 reduces that count to one of 253. With steps of one hundredth of the true width, 234 of 235 valid fits still exceed 1 `Up` at tolerance 0.001. MIGRAD initiated from the returned state reaches a valid gap below 0.01 `Up` for every valid SIMPLEX result in this campaign. The fixed tolerance floor in `ModularFunctionMinimizer` also limits objective-unit invariance. Scaling both the objective and `Up` by `2⁻³⁰` makes the step-0.5 example return a gap of 2 `Up`.

A separate trial that prefers the better of reflection and expansion in the first expansion branch reduced the historical diagonal count from 97 to 77 but increased the correlated count from 119 to 123. Some fits also had larger terminal gaps. The flat extrapolation fix preserves the historical and independent quadratic results. Exact zero spread still produces an undefined or unbounded step-derived error estimate in the plateau probes.

## Additional findings

**Weighted unbinned likelihoods can return the unweighted solution in FUMILI.** A unit-width Gaussian fitted to observations 0 and 2, weighted 25 and 1, has an exact mean of 0.076923. At the starting mean of 1, the weighted objective derivative is 24 while the FUMILI derivative is zero. FUMILI returns the start as valid with EDM zero, 22.15 `Up` above the minimum. MIGRAD reaches the weighted mean and literal replication of the observations gives the correct FUMILI result. An exponential rate fit reproduces the failure with a positive lower bound and a true objective gradient of −12 at the start. The adapter sums the unweighted log-PDF scores from `LogLikelihoodFCN::DataElement`, while `LogLikelihoodFCN::DoEval` passes the weight mode to MathCore. The MathCore analytical gradient is also unweighted in the Gaussian probe. MIGRAD recovers in that case, consistent with checking the supplied derivatives. A general correction needs a consistent contract for objective weights, score contributions and the FUMILI approximation to the Hessian. [Full ROOT replay](weighted-likelihood.cxx)

**Three-point parabola interpolation loses curvature under objective shifts.** Values of `16x²−6x+C` at `0, 0.125, 0.375` are represented exactly for `C=2⁵⁰`. `MnParabolaFactory` returns a quadratic coefficient of 14 and a minimum at 0.18452 instead of the exact 16 and 0.1875. Differences of adjacent function values before division give the expected interpolation. The factory also services profile crossings in `MnFunctionCross`, so changing it affects callers beyond line search. [Standalone replay](observations.cxx)

**FUMILI line-search exit can report the seed EDM and omit callback calls.** With the `ls` method and the exact differentiable minimum at the start of `x²`, the original code returns a valid zero function value, EDM `1e10`, and `NFcn=1` after nine scalar objective evaluations. The seed stores the EDM placeholder, and an unproductive line search breaks before storing a state with the final objective-call count. With `(x²−1)²` started at its stationary maximum, the same route reports valid with the same EDM despite a gap of 1 `Up`. The scaled dogleg change is independent of these status and counting paths. [Standalone replay](observations.cxx)

## Supplemental call accounting

Returning the original valid SIMPLEX fallback after a failed second MIGRAD can omit the retry from the combined call count. On the absolute-deviation control, the callback records 329 evaluations and the result reports 87. Updating the fallback state to the current count repairs all 166 discrepancies in the 247-case recovery sweep and preserves objective values, positions and validity. Apply this accounting correction after the combined budget patch. [Combined fallback call accounting](combined-fallback-calls.patch)

Updating the last accepted FUMILI state with the actual call count after the inner loop repairs the same bookkeeping omission on the eight stationary quadratic and quartic line-search cases. The least-squares campaigns are numerically identical, and the stationary quadratic still exposes the seed EDM placeholder. Apply this accounting correction after the scaled dogleg patch. [FUMILI exit call accounting](fumili-exit-calls.patch)

## Replay

Run the following with a ROOT source tree at the audited revision, standalone Minuit2 headers and static libraries, and an output directory. The optional GoogleTest arguments select its include and archive directories and run the four primary and two supplemental tests. The script patches copies in the output directory and checks exact baseline parity where applicable.

```bash
bash run.sh "$ROOT_SOURCE" "$MINUIT2_STANDALONE" "$OUTPUT" \
    "$GTEST_INCLUDE" "$GTEST_LIB"
```

The weighted-likelihood probe requires the MathCore and Minuit2 libraries from a full ROOT build.

```bash
c++ $(root-config --cflags) weighted-likelihood.cxx \
    $(root-config --libs) -lMinuit2 -o "$OUTPUT/weighted-likelihood"
"$OUTPUT/weighted-likelihood"
```
