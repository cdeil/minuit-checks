# Scalar unbinned likelihood weights

Two defects persist at ROOT `5a24534344` and with the preceding scalar zero-weight and protected-log fixes. The full scalar event gradient ignores weights and the extended squared-weight objective computes its rate factor from two sums that it never accumulates.

## Objective and derivative

Let `λ(x; p)` be the model, `ν(p)` its integral over the fit range, `W = Σwᵢ`, and `W₂ = Σwᵢ²`. The scalar objective is `−Σqᵢ EvalLog(λᵢ)` for a normalized PDF and `c ν(p) − Σqᵢ EvalLog(λᵢ)` for an extended intensity.

| Weight mode | Event weight `qᵢ` | Extended coefficient `c` |
|---|---:|---:|
| `0` or negative | `1`, even when the data carry weights | `1` |
| `1` and other positive modes except `2` | `wᵢ` | `1` |
| `2` | `wᵢ²` | `W₂ / W` |

For an intensity `r f(x)` whose shape integrates to one, the rate terms are `r − W log(r)` in mode one and `(W₂/W) r − W₂ log(r)` in mode two. With `W > 0`, both have their minimum at `r = W`. The ordinary rate variance is `W` there and the covariance correction `V₁ H₂ V₁` gives `W₂`. RooFit documents and implements the same normalization. [RooFit rate correction](https://github.com/root-project/root/blob/5a24534344ecfc010308504c07caa97495aa58d6/roofit/roofitcore/src/RooAbsPdf.cxx#L675-L750)

Since `EvalLog` continues linearly below `ε = 2*DBL_MIN`, the event contribution to the gradient is `−qᵢ ∇λᵢ / max(λᵢ, ε)`. The gradient of an extended objective additionally needs `c ∇ν`. Negative weights enter the scalar mode-one objective and gradient with their sign. With a negative nonzero `W`, the squared-weight rate factor also has a negative sign and the pure-rate example has no positive optimum. A zero `W` leaves the extended mode-two factor undefined, including samples with only zero weights. The value in that case is `NaN`. Outside the extended rate term, zero-weight rows contribute zero and need no model evaluation.

## Patches

1. [Accumulate the extended squared-weight rate factor](extended-squared-weights.patch). This applies directly to the baseline or after the existing scalar patches. The scalar reduction collects `W` and `W₂` in extended mode two. The zero-sum check returns `NaN` before integrating an undefined objective. Two regressions exercise a constant and a linear intensity, exact cancellation of signed weights, and the complete `Fitter::LikelihoodFit` covariance correction.
2. [Use the effective weights in the full scalar event gradient](weighted-gradient.patch). Apply after [zero-weight events](../weighted/mathcore-zero-weight-events.patch) and the [protected-log score](../weighted/mathcore-protected-log-score.patch). It uses the shared log threshold, skips zero-weight rows, and uses the active mode on both sides of `UseSumOfWeightSquare()`. The original `FitUtil::EvaluateLogLGradient` signature remains available for unweighted callers. Two regressions compare `Gradient` and `Derivative` with finite differences and cover the protected-log branch with a zero-weight row whose model is `NaN`.

Directly constructed extended `LogLikelihoodGradFunction` objects still supply the event part of the gradient. For `λ = a + b x` on `[0,1]`, weights `{2, 0.5, 0, 1.5}` and `(a,b)=(1.7,-0.4)`, the repaired squared-weight objective has finite-difference gradient `(-2.655142052, -1.128103721)` while `Gradient` returns `(-4.280142052, -1.940603721)`. The difference is `(1.625, 0.8125)`, the derivative of the extended term. Centering the same model at `x=0.5` removes the rate contribution to the slope, and the supplied slope derivative then agrees with finite differences. `Fitter` warns and selects a nonextended objective if a model gradient is requested for an extended unbinned fit. Integrating the model gradient and repairing the separate SIMD evaluator are follow-up work. [Fitter dispatch](https://github.com/root-project/root/blob/5a24534344ecfc010308504c07caa97495aa58d6/math/mathcore/src/Fitter.cxx#L471-L483)

The extended coefficient uses the existing double-precision weight sums. Extreme weight magnitudes can underflow or overflow `W₂`, and cancellation in `W` can make the ratio ill-conditioned.

## Measurements

The [probe](probe.cxx) compares closed-form values, central differences and supplied gradients for linear intensities on `[0,1]`. It varies the intercept, slope and centering, using unit, fractional, signed, zero-sum and all-zero weight samples. It also runs 480 Minuit2 MIGRAD fits across weighted and ordinary Gaussian means and extended constant rates. A fit counts as accurate if both validity signals are true, the fitted parameter error divided by `1+|expected|` is below `1e-3`, and the covariance error is below 2%.

| Measure | Baseline | Existing scalar patches | Both follow-ups |
|---|---:|---:|---:|
| Nonextended weighted gradient components agreeing with the analytic derivative | 40/216 | 40/216 | 216/216 |
| Finite extended mode-two objectives with nonzero `W` | 0/24 | 0/24 | 24/24 |
| Accurate weighted Gaussian mean and covariance | 81/120 | 81/120 | 120/120 |
| Weighted extended fits returning success | 0/120 | 0/120 | 120/120 |
| Accurate weighted extended rate and covariance | 0/120 | 0/120 | 114/120 |
| Identical ordinary fit rows compared with the baseline | 240/240 | 240/240 | 240/240 |

All 12 extended mode-two cases with zero `W` returned `NaN` in each build. Patched finite differences agree with the closed forms across the grid to `5.08e-11` in error divided by `1+|expected|`. Every previously accurate fit still met these criteria. All six patched weighted extended covariance errors above 2% are from strategy zero, with a maximum of 4.62%. Replaying the same data at strategy one gives 120/120 accurate results and maximum relative covariance error `2.32e-4`.

For the first weighted extended fit, the baseline returns `false` from `LikelihoodFit` after HESSE fails on the squared-weight objective. `Result().IsValid()` is `true` because the stored result comes from the successful first fit. Its reported variance is `5.131824`. The repair returns `true` and a valid result with variance `11.118044` versus the closed form `11.124444`. This distinction occurred in all 120 baseline weighted extended fits.

The four new regressions fail against the baseline, and each patch passes its two regressions independently. Both complete MathCore GTest binaries pass with the two follow-ups applied, 8/8 in `GradientUnit` and 7/7 in `GradientFittingUnit`. The cumulative `testFitter` suite passes 3/3. Both gradient suites also pass with the rebuilt MathCore sources and tests compiled with assertions, AddressSanitizer and UndefinedBehaviorSanitizer. These runs use Apple clang 21 on macOS arm64 and link against the full ROOT runtime. The baseline runtime and the two rebuilt MathCore sources from `5a24534344` produce identical probe records. The runtime has IMT and experimental SIMD disabled. Full ROOT and RooFit CTest, Linux and IMT validation remain pending for these follow-ups.

## Replay

Build the baseline, the baseline with the two prerequisites in the patch list, and that cumulative tree with both follow-ups. For each build, use its runtime and `root-config` to compile the [probe](probe.cxx).

```bash
export ROOTSYS="$BUILD"
export PATH="$ROOTSYS/bin:$PATH"
export DYLD_LIBRARY_PATH="$ROOTSYS/lib${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
c++ -O2 $(root-config --cflags) probe.cxx $(root-config --libs) -lMinuit2 -o "$OUTPUT/probe-$REVISION"
"$OUTPUT/probe-$REVISION" > "$OUTPUT/$REVISION.csv"
ctest --test-dir "$BUILD" --output-on-failure -R 'gtest-math-mathcore-(GradientUnit|GradientFittingUnit|testFitter)$'
```

Compare the CSVs with [compare.py](compare.py). The optional argument `1` to the probe repeats all fits at strategy one.

```bash
python3 compare.py "$OUTPUT/baseline.csv" "$OUTPUT/prerequisites.csv" "$OUTPUT/follow-ups.csv"
"$OUTPUT/probe-follow-ups" 1 > "$OUTPUT/follow-ups-strategy-1.csv"
```
