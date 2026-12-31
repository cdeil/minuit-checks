# Retrying outer MIGRAD at the machine limit

Keep the baseline stop at the machine limit. In the matched tests, one additional MIGRAD pass can improve a rejected fit and still return a materially incorrect minimum with covariance status 3. Requiring a final positive-definite numerical HESSE and capping the machine limit at 2.5 times the final EDM allowance both leave a one-dimensional false acceptance.

## Measurement

The reference is [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2). The experimental retry runs once after the first HESSE if the EDM is still above the final acceptance limit but below `Eps2 * abs(FCN)`. MINOS and contour sub-fits retain baseline behavior. The default nominal EDM target is `0.0002 Up` and the final factor-of-ten allowance is `0.002 Up` in these tests.

Let `x*` be the known minimizer, `x` the returned point, `H*` the exact Hessian at `x*`, and `H(x)` the exact Hessian at `x`. The primary location measure is `(f(x) − f(x*))/Up`, evaluated for the underlying test model in double precision, with the offset and injected evaluation noise removed. The measure detects a bad objective value even when an estimated error or the reported EDM is inaccurate. For parameter error in the local quadratic approximation, use the radius `sqrt((x − x*)ᵀ H* (x − x*) / (2 Up))` and marginal errors from `2 Up (H*)⁻¹`. With `H(x) = L Lᵀ` positive-definite, the eigenvalues of `Lᵀ Ĉ L / (2 Up)` compare the returned covariance `Ĉ` with the exact local covariance in every direction. An eigenvalue of 0.1 means the variance is ten times too small in some direction. An indefinite exact Hessian is recorded separately in the fresh tests.

### 252,000 matched runs

The [archived sample](../../validation-1231/README.md) contains 12,000 synthetic objectives, repeated over three strategies and seven precision and offset conditions. The 249,614 previously valid states match, including full-precision values, errors, covariance, EDM, function value and call count. All 660 gains move to a point with a lower exact objective. All corresponding offset-free baseline fits finish within `0.0002 Up` of their known minima.

| Condition | Added valid | Gap > 0.002 Up | Gap > 0.01 Up | Largest gap / Up | Local variance ratio < 0.5 |
|---|---:|---:|---:|---:|---:|
| Float, precision `1e-7` | 33 | 1 | 1 | 0.010010 | 23 |
| Deterministic noise, precision `1e-7` | 28 | 3 | 0 | 0.006829 | 18 |
| Float, precision `1e-10` | 11 | 0 | 0 | 0.000659 | 2 |
| Double, offsets through `1e8` | 7 | 1 | 0 | 0.006393 | 4 |
| Double, offsets through `1e10` | 65 | 7 | 2 | 0.030313 | 62 |
| Double, offsets through `1e12` | 516 | 168 | 51 | 0.105285 | 494 |
| **Total** | **660** | **180** | **54** | **0.105285** | **603** |

Using the final EDM allowance as an objective gap screen and a factor of two as a variance accuracy screen, 56 gains pass both. Another 424 pass the location screen and fail the variance screen, one fails only the location screen, and 179 fail both. All 660 report covariance status 3. In 441 gains, at least one local variance is more than ten times too small, and in 139 it is more than one hundred times too small. The most extreme ratio, 0.000425, occurs at an objective gap of only `0.001041 Up`. The actual curvature at the returned point gives essentially the same counts as the curvature at the true minimum.

The largest objective gap belongs to fit 11654 at strategy 2 in the `1e12` condition. Its reported EDM is `0.001956 Up`. The exact local quadratic EDM is `0.102308 Up`, and the point is `0.325` radii from the minimum in true local quadratic units. Fit 8782 in the same condition has the largest reported pull, `5.343`. The displacement in true marginal errors is `0.258`, and the exact objective gap is `0.078317 Up`. The reported pull exaggerates the displacement because the reported errors are too small.

Of the 330 gains with valid MINOS and a valid reference, five have an error length that changes by more than 10%. The largest fractional change in a MINOS endpoint is 1.223% of the reference error length. The largest error-length change, 12.36%, comes with endpoint shifts of at most 0.37%. The location shifts largely change how the interval is split into lower and upper errors.

## Fresh objectives and a counterexample

The fresh test uses 12,000 deterministic draws, with two strategies and three offset conditions per draw. It includes rotated convex quartics, rotated parabolic and tanh valleys, and smooth narrow wells with a shoulder. Each objective has an exact global minimum at the origin. Previously valid runs reproduce their measured outputs across the three variants.

| Extra-pass rule | Added valid | Gap > 0.002 Up | Gap > 0.045 Up | Gap > 1 Up | Largest gap / Up | Local variance ratio < 0.5 | Indefinite exact Hessian |
|---|---:|---:|---:|---:|---:|---:|---:|
| Retry | 5,042 | 929 | 399 | 115 | 83.846 | 2,716 | 247 |
| Retry with mandatory final numerical HESSE and accurate matrix status | 3,801 | 655 | 278 | 71 | 83.846 | 1,773 | 152 |
| Same with `Eps2 * abs(FCN) <= 2.5 × (10 * edmval)` | 15 | 0 | 0 | 0 | 0.000238 | 3 | 0 |

Five gains in the rotated convex quartic family have gaps above `0.045 Up`, with a maximum of `0.2704 Up`. The narrow-well family produces the most extreme failures overall.

The last rule fails on a separate one-dimensional test using `50000 + 0.01 x² + 50 x² / (x² + 1e-10)`. Start at `x = 0.05` with step `0.01`, strategy 2, `Up = 1`, and default tolerance and precision. The function is even and strictly increasing for `x > 0`, so zero is its only stationary point and its global minimum. Its machine limit is `0.0029832 Up`, below the cap of `0.005 Up`. The estimate `Eps * abs(FCN)` is only `4.45e-11 Up`.

| Variant | Valid | Calls | Returned x | Reported EDM / Up | Exact gap / Up | Exact curvature |
|---|---|---:|---:|---:|---:|---:|
| Baseline | No | 24 | −0.00563693 | 0.00251091 | 49.999843 | −29.69 |
| Retry | Yes | 45 | 0.00330588 | 0.00037937 | 49.999543 | −251.15 |
| Retry with mandatory HESSE and cap | Yes | 45 | 0.00330588 | 0.00037937 | 49.999543 | −251.15 |

All three report covariance status 3. The extra pass improves the objective by `0.00030035 Up` and stops on a shoulder. At that point, centered differences using the **same offset FCN** at step lengths `1e-4` and `5e-5` give curvatures −251.53 and −251.24. The exact negative curvature explains why a small reported EDM and a positive-definite estimated Hessian cannot certify this point. Either evaluating the centered objective from the start or providing the exact gradient and Hessian yields a valid baseline fit within `1.54e-17 Up` of the minimum. The analytic run preserves the original additive offset.

## Independent builds and Linux replay

The tables above describe macOS arm64 with Apple Clang 21. A second build used Linux x86-64 with GCC 16.2.1. Both use standalone Release libraries. Two separate builds contain the [original extra pass](edm-machine-limit.patch) and the [outer-only pass](outer-machine-limit.patch). Both variants return exactly the same bytes as the experimental retry on all 72,000 standalone MIGRAD challenges on each machine. The fresh sample excludes profiling. The one-dimensional failure above reproduces on both machines, including the 24 and 45 callback counts and both successful controls.

| Check | macOS | Linux |
|---|---:|---:|
| Unchanged valid MIGRAD results on the 252,000 runs | 249,614 | 249,639 |
| Added valid results, all reporting covariance status 3 | 660 | 694 |
| Added results above the `0.002 Up` gap screen | 180 | 181 |
| Added results underestimating a local variance by more than twofold | 603 | 624 |
| Added results passing both screens | 56 | 69 |
| Largest objective gap in units of `Up` | 0.1053 | 0.1744 |
| Previously valid MIGRAD results preserved on the 72,000 fresh runs | 55,621 | 55,631 |
| Newly valid on the fresh runs | 5,042 | 5,044 |
| Newly valid with a gap over `1 Up` | 115 | 113 |
| Same with mandatory final numerical HESSE | 71 | 71 |

The gap is the actual loss of objective value, while EDM estimates that loss. The twofold variance screen is a diagnostic chosen for this comparison. Passing these screens does not imply statistical coverage. The most useful short test is the [one-dimensional failure](counterexample.cxx). The smooth objective has no competing minimum and the result is wrong even under the extra cap.

### What changes in MINOS?

The original extra pass also runs inside MINOS. Use `F(x,y) = offset + a x² + c(y − x²)²`, with positive coefficients. Minimizing over `t = x² ≥ 0` gives `t = max(0, y − a/(2c))`. The exact endpoints in `y` at the level `L` used in the test are `−sqrt(L/c)` and `L/a + a/(4c)`. The [valley generator](../../profile-precision/valley-random.cxx) checks both `L = 1` and the level above the actual parent result. [Paired scoring](../../profile-precision/check-random.py)

| Already valid parent on both builds | macOS | Linux |
|---|---:|---:|
| First 6,000 draws, matched parents | 3,589 | 3,590 |
| Additional complete intervals on those parents | 102 | 104 |
| Additional intervals outside 3% | 1 | 1 |
| All 60,000 draws, matched parents | 35,575 | 35,565 |
| Additional complete intervals on those parents | 1,080 | 1,090 |
| Additional intervals outside 3% | 4 | 4 |

In draw 3445 the maximum endpoint error is 12.795% on both machines. The parent gap is only `3.69e−6 Up`. The outer-only version leaves these earlier intervals alone. On all 60,000 draws, including newly valid parents, the original and restricted retries add respectively 1,560 and 327 intervals on macOS, 1,563 and 317 on Linux. Eleven and five of those additions miss the exact level by more than 3% in endpoint coordinates on each machine. Accounting for the actual parent level leaves four and two misses. No complete interval is lost, and earlier complete interval endpoints match in this grid.

## Reproduction

Use the [standalone validation build](../../validation-1231/README.md), Python 3.11 or later, and NumPy for the archive analysis. `run.sh` builds two probes against the baseline standalone libraries and generates temporary source overlays for the three experimental variants. It leaves all generated source and tables in the requested output directory. Commands below run from the project root.

```sh
scripts=$PWD/patches/root/migrad-machine-limit/outer
validation=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/minuit2-validation
output=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/outer-migrad
bash "$scripts/run.sh" "$validation" "$output"
python3 "$scripts/fresh.py" "$output"

# Place both patches in "$validation/patches" and build with check.sh before this step.
bash "$scripts/follow.sh" "$validation" "$output"

# If the original paired follow-up tables are present, recover the archive scores.
# Generate the model geometry with the same C++ standard library as the data.
python3 "$scripts/archive.py" "$validation/measure" "$output" --rows "$output/gains.tsv"
```

`run.sh` accepts an optional draw count and seed. Pass the same draw count with `--fits` to the analysis scripts. The four `counterexample-*.tsv` files record the baseline and experimental one-dimensional runs. The `counterexample-centered.tsv` and `counterexample-analytic.tsv` files record the two independent controls. Fit IDs and counts are paired within the same compiler and standard library.
