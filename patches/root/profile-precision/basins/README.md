# Profile fit basins and numerical rejection

On 100 Poisson datasets on Linux, the guarded and two-start experiments lose 17 and 18 valid release sides, respectively. All the lost release sides pass the independent profile check. On macOS, the corresponding experiment mainly rejects nuisance fits for EDM just above `0.0005`. A second-order estimate puts the largest remaining conditional objective gap near `0.0014 Up`. In the oblique-well grids, all newly valid sides more than 3% different from valid double MINOS results are corrections against the analytic profile. Most new sides still follow the wrong well, as does double MINOS.

## Poisson endpoint validity

The Linux rows are from the existing 100-seed replay. The macOS arm64 trace was built from ROOT `5a24534344` with Apple Clang 21.0.0, Python 3.14.10, NumPy 2.5.5 and SciPy 1.18.1. An independent double-precision least-squares fit uses the signed root of the Poisson deviance and an analytic Jacobian. Every Linux release-only endpoint is within 0.1213% of `Up` at its target level, and the interval extending 3% of the signed MINOS error on either side of the endpoint brackets the exact target. Each patch adds 11 sides absent from the release. [Likelihood definitions](../likelihoods.py) · [Independent check](../check_levels.py) · [Paired side scorer](score.py)

| Linux Poisson float32 | Release-only valid sides | Valid sides absent from release | Complete intervals |
|---|---:|---:|---:|
| Release | — | — | 388 / 400 |
| Guarded | 17 | 11 | 381 / 400 |
| Two starts | 18 | 11 | 380 / 400 |

[Instrumenting the conditional fits](instrument.py) records their trial parameters, interpolation states and acceptance checks. [Comparing this separate build with the Python replay](verify.py) reproduces the parent validity flags, fitted points, objective values and estimated errors of every valid parent, all side flags and each valid endpoint exactly. The baseline, guarded and two-start builds give 233, 772 and 779 valid sides out of 792 on macOS, and 236, 781 and 780 out of 800 on Linux. Only valid parent fits enter those denominators. [Conditional analysis](conditionals.py)

| First rejecting stage, seeds 0–99 | Guarded macOS | Two starts macOS | Guarded Linux | Two starts Linux |
|---|---:|---:|---:|---:|
| Conditional MIGRAD during crossing search, EDM above threshold | 8 | 4 | 13 | 15 |
| Conditional MIGRAD at endpoint verification, EDM above threshold | 5 | 2 | 6 | 5 |
| Final nuisance covariance ratio | 1 | 1 | 0 | 0 |
| Lower minimum found after releasing the profiled parameter | 6 | 6 | 0 | 0 |
| Total rejected | 20 | 13 | 19 | 20 |

The following examples use the macOS run.

- **Seed 0, upper background.** The final verification repeats the same point as the previous fit with a fresh nuisance state. Both float32 values equal the crossing target. The reported EDM changes from `4.42e-4` to `6.66e-4` across that refit, which rejects the side. The double-precision gradient and Hessian give a local quadratic gap estimate `4.09e-4`, and the float32 objective at that point is `4.10e-4` below its double value.
- **Seed 35, upper background.** Guarded finds the first conditional minimum and then stops at the next fixed coordinate with EDM `6.47e-4`. The two-start retry selects the second first-point solution, one float32 unit lower than the first. Its continuation reaches the crossing with EDM `1.76e-4` and verifies at `x = 20.8663667`. Seed 81, lower background, illustrates the reverse: the second start wins by one float32 unit and verification changes from valid to rejected.
- **Seed 41, lower signal position.** The endpoint refit passes the EDM test with `2.48e-6`, and the exact local quadratic gap estimate is `9.32e-6`. An approximate nuisance covariance returned at verification has one variance 6,376 times the corresponding starting variance. The guard allows a factor of 9.
- **Seed 24.** The six failures report a new minimum. Evaluation in double confirms that the released solutions improve on the original parent parameters by `0.00557` to `0.00625` in FCN units. The new-minimum threshold is `0.005`.

The macOS and Linux failure sets differ. Only seed 24 upper signal and seed 35 upper background appear among the guarded rejections on both platforms. Only seed 24 upper signal overlaps for two starts. The extra parent accepted on Linux changes which sides enter the comparison.

Float32 spacing near the large Poisson offset is about `0.000244` in FCN units. On macOS, among 538 decisions with both retries valid and different double objective values at the returned coordinates, float32 reverses their order 118 times and ties 194 times. Retaining the first result on the ties selects the higher double value in 34 cases. The median discrepancy between the two-start objective differences in float and double is `1.70e-4`. The maximum is `7.78e-4`. On Linux, among 539 decisions, float32 reverses 123 and ties 196. Keeping the first result on ties selects the higher double value in 22 cases. The EDM limit of `0.0005`, the local optimization error, and the uncertainty in selecting between starts have comparable sizes.

## Oblique wells

Among newly valid macOS sides on 210,000 paired inputs, the following counts use the analytic endpoint as the accuracy reference. “Differs” means a coordinate difference above 3% relative to the valid double MINOS endpoint. Both candidate and double accuracy use 3% of the analytic endpoint magnitude. [Objective and known profile](../oblique-wells.cxx) · [Paired exact-grid scorer](score.py)

| Outcome | Guarded | Two starts |
|---|---:|---:|
| Correct with correct double | 43 | 81 |
| Correct, differs from wrong double | 85 | 260 |
| Correct with invalid double | 0 | 1 |
| Wrong, agrees with wrong double within 3% | 4,521 | 4,523 |

A single seeded case reproduces each type of basin change. Here `u = -1` is the nuisance basin at the joint minimum and `u = +1` is the conditional global minimum when `rate*x² > cost`.

| Seed 949 draw and side | Exact endpoint | Double | Guarded | Two starts |
|---|---:|---:|---:|---:|
| 950 upper | 1.809058 | 0.999971 | rejected | 1.808822 |
| 3099 upper | 1.645564 | 1.000000 | 1.645685 | 1.645685 |
| 3099 lower | −1.645564 | −0.995330 | rejected | −1.645651 |
| 4070 lower | −2.141779 | −1.000000 | −2.141767 | −2.141767 |
| 20827 upper | 1.184032 | 1.000069 | 1.002288 | 1.002288 |

- In draw 950 the initial upper float32 search stops in the correct basin (`u = +1.0021`) above its EDM goal. Guarded repeats from the original start and switches back to the wrong basin (`u = -1.0033`). The rise check rejects it. A retry from the stopped point starts on the positive branch and follows it through the crossing.
- In draw 3099 the guarded upper retry moves from the stopped `u = +0.3082` to `u = +0.9987`. On the lower side the initial retry lands at `u = -1.0083` and the final rise check sees `0.0671`, below its `0.1` minimum. At the rejected coordinate the exact profile is `0.5287 Up`. The second start converges at `u = +1.0108` at the first lower fixed coordinate and recovers the correct side.
- In draw 20827 both starts stay at `u ≈ -1`. At the accepted upper coordinate the true profile is `0.8109 Up`, despite passing endpoint verification, covariance-direction checks, the bracket and the released fit. The released search correctly returns to the parent basin. This is compatible with a lower conditional minimum at fixed `x`, already known from the analytic profile.

## Two ways to use additional caller knowledge

**Evaluate a numerically stable equivalent objective when the model permits it.** Unmodified ROOT Minuit2 with the same declared precision and the Poisson deviance relative to the saturated model produces 400 of 400 complete intervals and 800 of 800 valid sides, with 34,929 total fit and MINOS callbacks. All sides pass the independent double profile check. The largest level error is 0.0267% of `Up`. The original raw objective produces 98 complete intervals on 99 valid parents. Guarded produces 379 complete intervals with 119,624 callbacks in the same standalone probe. The deviance is evaluated per bin so the large constant is removed before rounding into the summed FCN. Subtracting a constant from the already-rounded raw sum retains its rounding error. This example uses the same likelihood and data, with different arithmetic inside the FCN. [Stable objective and raw comparator](poisson.py)

**Certify conditional error when a caller can supply a convex region containing the actual nuisance minimum.** Suppose the Hessian is bounded below by `m I` within that region in scaled nuisance coordinates, the gradient is accurate, and the FCN error is bounded by `e`. Strong convexity gives `F(y) − F* ≤ ‖g(y)‖²/(2m)`. Therefore a value at a feasible point plus `e` is an upper bound on the profile. The value minus `e` and the gradient-based gap bound is a lower bound. Bracket the target using these bounds. This test assumes the bracket contains the crossing of interest.

A diagnostic uses analytical Poisson derivatives, one profiled-coordinate Newton update and conditional Newton corrections starting at the rejected coordinates. It checks a bracket extending 3% of the parent error on either side of the resulting coordinate. It uses `m = 0.1` in parent error units and allows `e = 0.0008` in the FCN, including another `e` for the target as computed from the parent FCN. This recovers all 14 guarded and all seven two-start numerical rejections, each with four raw values and seven or eight combined gradient and Hessian evaluations. Every bracket also passes the independent oracle. The largest absolute level deviation of these corrected coordinates is 0.143% of `Up`. The six lower-parent findings are left intact. The proof uses the supplied regional bound. In the Poisson experiment the curvature check applies to evaluated points. A proof of the bound throughout the region would require additional model analysis. Supplying accurate gradients only, with the original raw FCN and the ordinary MINOS algorithm, yields 360 of 396 valid intervals and 754 of 792 valid sides. [Derivative-based correction](conditionals.py)

In the Linux replay the same correction bracketed all 19 and 20 rejected sides. It used 76 and 80 additional raw values and 137 and 145 combined gradient and Hessian evaluations. Supplying the gradient alone gives 359 complete intervals and 758 valid sides. Stable arithmetic gives 400 intervals in 34,718 callbacks. [Extended model comparison](../stable/README.md)

Local convexity at a fitted point allows both wells in draw 20827. Certifying the actual profile needs additional knowledge that the region contains the minimizing branch. A generic guard based on more probes around the selected minimum has no such certificate. Neither experiment here changes the default MINOS or contour algorithm. Contours were outside these focused endpoint replays.

## Reproduce the experiment

Use a clean standalone source archive at ROOT `5a24534344` and its matching Release build. The shared Python module needs position-independent code on Linux. Use a fresh build directory for the commands below. Python needs NumPy, SciPy and pybind11. The script builds the guarded archive with two compilation jobs, links the trace objects, and checks the four well cases and the Poisson sample. `OUT` is a new scratch directory.

```sh
p=$PWD/patches/root/profile-precision/basins
cmake -S "$ROOT_SRC/math/minuit2" -B "$BASELINE_BUILD" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release -DCMAKE_POSITION_INDEPENDENT_CODE=ON -DBUILD_TESTING=OFF
cmake --build "$BASELINE_BUILD" --parallel 2
bash "$p/run.sh" "$ROOT_SRC" "$BASELINE_BUILD" "$PYTHON" "$OUT"
PYTHONPATH="$OUT/guarded" "$PYTHON" -B "$p/poisson.py" 0 35 41 81
"$OUT/two-starts/oblique" 1 951 949 950
"$OUT/guarded/oblique" 1 3100 949 3099
"$OUT/guarded/oblique" 1 20828 949 20827
```

To compare against the [paired replay](../README.md), use its build directory as `BUILD`.

```sh
for name in base guarded two-starts; do
    "$PYTHON" -B "$p/verify.py" "$OUT/$name/run.jsonl" "$BUILD/traces-float-2000-$name.jsonl"
done
```

Optional scoring uses the saved per-seed Linux traces and the five existing macOS well-score batches. The required artifact names match the variant names and the files produced by the [well sweep](../wells.sh).

```sh
PYTHONPATH="$p/.." "$PYTHON" -B "$p/score.py" --linux-seeds "$LINUX_TRACE_DIR"
PYTHONPATH="$p/.." "$PYTHON" -B "$p/score.py" --well-scores "$WELL_GRID_DIR"
```
