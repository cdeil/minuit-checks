# Two bins are enough to get a wrong fit

A constant fit to two bins can end after two reported function calls with a valid result far above the minimum. The cause in these examples is in the scalar MathCore functions supplied to Minuit2. These changes leave the solvers themselves untouched.

[Two-bin reproducer](two-bins.cxx) · [Larger test](grid.cxx) · [Paired scores](score.py) · [Interactions](order.py) · [ROOT source](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/mathcore)

## Three false successes

With `ROOT::Fit::Fitter`, Minuit2 Fumili and strategy 1 the original fits all return valid **at the starting point**. The answers agree to the shown precision on macOS arm64 and Linux x86-64. The gap uses each objective's native units.

| Objective | Start | True slope at start | Exact location | Fitted after | Initial gap → final gap | Reported calls |
|---|---:|---:|---:|---:|---:|---:|
| Pearson, counts 1 and 9 | 5 | −1.28 | √41 | 6.405564 | 0.78750 → 1.86e−6 | 2 → 3 |
| Poisson, counts 20 and 1, relative widths 1 and 4 | 24/17 | −9.875 | 4.2 | 4.199907 | 8.95395 → 5.17e−9 | 2 → 13 |
| Poisson, same counts, actual widths 2 and 8 | 24/17 | −4.875 | 2.1 | 2.099784 | 1.45668 → 1.11e−7 | 2 → 4 |

For the first row the objective is `2p − 20 + 82/p`. Differentiating only the numerator of each standardized residual gives a spurious zero at the arithmetic mean. With `r = (y − μ) √(w/μ)` the correct derivative is `dr/dμ = −½ √(w/μ) (1 + y/μ)`. The squared residual has slope `w (1 − (y/μ)²)`. The [Pearson change](pearson-derivatives.patch) updates both the single residual used by FUMILI and the full gradient used by MIGRAD. It also distinguishes the exact second derivative from the residual Jacobian approximation.

For a Poisson count with expectation `μ = a p`, the slope of the extended negative log likelihood is `a − y/p`. A volume factor is already present in the derivative coefficient. The original code applies it a second time and always normalizes by the smallest width. The [volume change](poisson-bin-volume.patch) removes the second application and respects the normalization option. The initial gap of 8.95395 in the second row is about 17.91 `Up`.

## Other paths through the same two bins

- [Poisson integration](poisson-bin-integral.patch) keeps the upper edge used for the bin average available for the integral of each partial derivative. On the reference build that call has no upper edge. The new isolated regression terminates in `CalculateGradientIntegral` against the original library. With the change, supplied and numerically estimated gradients both work. For a linear shape with bin averages `a+0.5` and `a+2.5`, counts 1 and 9 have optimum `a = 1+√3.25`.
- [Integrated least-squares residuals](chi2-integral-volume.patch) need the physical width even when the prediction is averaged over a bin. With counts 20 and 1, unit errors and widths 2 and 8, the exact fitted density is `(2×20 + 8×1)/(2² + 8²) = 12/17`. A fit starting at 10.5 can report success there when the residuals leave out the widths.
- [Copying BinData](bin-data-weights.patch) must preserve the weighted flag, total content and sum of squared errors. A weighted Pearson fit to counts 1 and 9 with errors 0.5 and √18 has inverse weights 4 and ½, giving `√(89/9)`. A copy silently turns this into the unweighted problem with solution `√41`. At 5 the numerical derivative flips from +2.72 to −1.28. Comparing only to finite differences on the copied data can miss the issue. The test in the patch uses three bins including an empty bin and compares the two Fitter overloads directly.

### A separate additive constant

[Generate the separate point-value change](value.py) from the pinned source. For ordinary positive predictions `DataElement` returned `μ + y − y log(μ/y)`. The complete scalar extended Poisson objective uses `μ − y − y log(μ/y)`. At saturation the former is `2y` instead of zero. The change uses the same constant and protected logarithms as the full objective. The original point sums exceeded the full cost by `2 Σy` on all [4,096 three-bin examples](contributions.cxx), with maximum difference 134. After the change every sum matched the full value exactly and differed from an independent formula by at most `4.27e−14`. Both machines gave the same results.

FUMILI2 consumes the Poisson derivatives and discards the point value. On each machine all 30,240 fit records and all 2,520 derivative checks matched the reference byte for byte with this change alone. This change addresses direct callers of the extended, unweighted scalar objective. It does not resolve the interpretation of nonextended or weighted likelihood derivatives, or cancellation for almost equal large counts. The script checks the exact generated diff against its digest. Applying it alone produces ROOT tree `ea361242ac5f926aed284c591e53f0314c351e54`.

## Paired fit checks

One positive fitted parameter multiplies either 1 or `1 + (x−1)²/32`. The latter has a known average over each bin. Vary five count pairs, four width pairs, width treatment, integration, and three starts. Repeat with MIGRAD or FUMILI, three strategies and a supplied or numerical model derivative. Trials share data and some coincide. They test behavior under controlled changes. They cannot estimate a failure rate in real analyses.

Each fit must have both success flags, a positive parameter and an exact objective gap of at most `0.001 Up`. [The scorer](score.py) checks this with an independent algebraic difference. For Poisson the gap in units of `Up` is `2 Σy (d − log1p(d))` with `d = (p − p*)/p*`. For Pearson it is `(Σ wᵢaᵢ) (p − p*)²/p` with predictions `aᵢp`. The controls include empty bins, ordinary observed-error least squares, unit widths and disabled volume scaling. The main grid skips integrated Poisson derivatives on the original code.

| Main grid | Fits per solver | MIGRAD passing before → after | FUMILI passing before → after |
|---|---:|---:|---:|
| Observed-error least squares | 4,320 | 4,320 → 4,320 | 3,240 → 4,320 |
| Pearson | 4,320 | 2,676 → 4,320 | 464 → 4,320 |
| Weighted Pearson | 4,320 | 1,373 → 4,320 | 374 → 4,320 |
| Poisson | 2,160 | 2,160 → 2,160 | 1,080 → 2,160 |

The five changes affecting the fits take the total from 15,687 to 30,240 passes. The original code returned success in 18,793 trials, including 2,864 with a gap above 0.1 `Up`. All 2,520 configurations after the changes match the exact slope with central differences, the full gradient and the sum of the point contributions, within `1e−6 (1+|slope|)`. Copying and sharing the data give identical records after the copy fix on both platforms. This includes call counts and reported errors. The test does not score the quality of the reported errors.

An additional 4,320 integrated Poisson fits have a runnable reference once the upper edge is supplied. Of these 3,240 pass with the edge change, and all 4,320 with the volume correction as well. This is a separate comparison.

| Main grid, all attempts | Reported FCN calls | Measured model evaluations | Measured model partial derivatives |
|---|---:|---:|---:|
| macOS original | 9,563,486 | 234,609,362 | 957,464 |
| macOS five changes | 407,857 | 13,399,398 | 1,223,284 |
| Linux original | 9,563,102 | 234,596,356 | 956,034 |
| Linux five changes | 407,493 | 13,392,034 | 1,223,248 |

`FitResult::NCalls` and the model counters are different units. Multiple bin contributions, quadrature and numerical derivatives can be needed for a single objective evaluation. The model counters are shared across clones. They exclude the independent derivative checks and scoring. Many failures previously ran to a call limit. A correctly completed fit can individually take more calls.

### Which changes need to go together?

The [order experiment](order.sh) checks every subset of the three corrections affecting least squares. The counts agree on both systems. `I` is the integrated bin width, `P` the Pearson derivatives and `W` the copy of the weight metadata. Compare *the same starts* with the original 12,447 passing least-squares trials.

| Applied | Passing out of 25,920 | Original passes lost |
|---|---:|---:|
| I | 13,585 | 12 |
| P | 18,852 | 12 |
| W | 13,835 | 22 |
| I + P | 21,444 | 12 |
| I + W | 15,005 | 22 |
| P + W | 22,680 | 12 |
| I + P + W | 25,920 | 0 |

**Review the three corrections together.** No ordering preserved every prior pass after each step. For example, with counts 1 and 9, widths 0.25 and 1.5, integration and the specified weights, the exact parameter is about 4.957. The original code can accept 5 by accident. Repairing the derivatives and width while leaving out the copied metadata gives the wrong problem with a fitted value near 5.757. The two Poisson derivative changes can be tested independently of this interaction.

## Repeat

Use the [standalone baseline setup](../../root/validation-1231/README.md) to prepare the two GoogleTest libraries. Supply a matching [ROOT build](../../root/validation-1231/README.md#building-root-with-roofit) with `bin/root-config`. From the minuit-checks root, set `build` to that build directory.

```sh
q=$PWD/patches/audit-2026-12-31/binned
root=$HOME/code/oss/root
d=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks
standalone=$d/minuit2-validation
out=$d/binned-replay
bash "$q/build.sh" "$root" "$build" "$standalone" "$out"
bash "$q/example.sh" "$build" "$out"
bash "$q/contributions.sh" "$build" "$out"
bash "$q/run.sh" "$build" "$out"
bash "$q/weights.sh" "$root" "$build" "$standalone" "$out"
bash "$q/order.sh" "$build" "$out"
python3 "$q/score.py" "$out"
```

These scripts compile the changed translation units, `Fitter.cxx` and the actual MathCore test files against the reference runtime. Read both logs for each test. The expected integrated-bin failure is isolated in its own process with core files disabled. For assertion and AddressSanitizer checks run `build.sh` and `weights.sh` again with `DEBUG=1 ASAN_OPTIONS=detect_leaks=0` in a separate output directory. This instruments the compiled translation units and tests. The rest of the framework comes from the same ROOT build.

The new regressions failed on the reference. Each change passed its own MathCore suite in both configurations on macOS arm64 and Linux x86-64. The Fitter file ran two tests per run. GradientFitting ran six on macOS and nine on Linux, which also enabled the vectorized controls. The new fits exercise the scalar path. The full ROOT build and CTest comparisons are a separate check. For a combined source tree apply the volume, upper-edge, least-squares width, Pearson and weight patches in that order. The expected tree is `03e851c15167905ceb0d1a99a3e05c1d59ee253a`.
