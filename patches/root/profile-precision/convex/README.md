# MINOS and contours on strictly convex single-precision models

The retries recover accurate results on two small regression models. All three still miss results returned by the historical build. In a two-bin example, the guarded and two-start variants pass NaN coordinates to the objective. The failed-point variant does the same on one five-parameter contour.

## Two-bin reproducer

[The reproducer](two_bin.py) fits two independent binomial counts, 23 of 40 and 19 of 32, with logits \(x\) and \(z=x/2+y\). It uses twice the negative log likelihood, a lower bound \(y\geq0\), and a supplied gradient. The callback computes the objective and gradient in float32 with no added offset.

The transformation from \((x,y)\) to \((x,z)\) is invertible. Each binomial term has strictly positive curvature at every finite logit and grows indefinitely in either direction. The exact conditional optimum at fixed \(x\) is \(y=\max(0,\log(19/13)-x/2)\). The unconstrained joint optimum at \(x=\log(23/17), z=\log(19/13)\) is feasible. A 60-digit bisection of the resulting profile gives \([-0.015688814960,\ 0.625378681471]\) at \(\Delta F=1\). The nuisance optimum at the upper endpoint is about 0.0668, above the bound.

| Build | Upper MINOS valid | Upper coordinate | MINOS FCN / gradient calls | NaN-input MINOS calls | Contour vertices | macOS contour FCN / gradient calls |
|---|---|---:|---:|---:|---:|---:|
| Baseline | No | 0.630572868 | 30 / 3 | 0 | 0 | 22 / 2 |
| Before the precision change | Yes | 0.625382092 | 24 / 4 | 0 | 8 | 116 / 15 |
| Guarded | No | 0.630572868 | 55 / 4 | 15 | 0 | 63 / 4 |
| Two starts | No | 0.630572868 | 64 / 5 | 15 | 0 | 70 / 4 |
| Failed point | No | 0.630572868 | 30 / 3 | 0 | 0 | 22 / 2 |

Every parent fit is valid with an accurate covariance and takes 38 FCN and 3 gradient calls. The lower side is valid in every build. The historical contour's largest vertex level error on macOS is 0.0810%. Linux reproduces the MINOS results and contour outcomes. The historical contour takes 121 FCN calls there. On macOS all five builds return accurate intervals and eight vertices in the unbounded float32 control and the bounded float64 control, with finite coordinates on every callback.

The guarded trace shows an inner fit seeded with a numerical gradient because the supplied gradient has no second derivatives. At fixed \(x=0.6254588643\), the numerical seed has internal gradient \(-0.00177\). After a positive step in the internal nuisance coordinate, the supplied gradient gives \(-0.00745\). The curvature update compares these two gradients and produces a negative inverse-Hessian diagonal. MIGRAD calls that fit valid. Converting its state to external coordinates takes the square root of the negative diagonal. The endpoint check seeds a new minimization from the resulting NaN parameter error, and the next numerical derivative calls the objective with \(y=\mathrm{NaN}\).

## Five-parameter panel

[The models](models.py) are a grouped binomial response and a robust pseudo-Huber calibration. Both use an intercept and four overlapping covariates. The largest absolute correlations from the local inverse Hessian range from 0.68 to 0.72. Each model has two seeded datasets and runs with unrestricted parameters and with a lower limit. The bounded binomial contours meet the exposure limit. The calibration limit clips the lower ambient interval and can bind while profiling a different parameter. The MINOS scans have four nuisance parameters. The contour scans have three.

The 48 cases for each arithmetic precision cross the two bound settings with offsets of 0, 1024 and 4096 and with numerical and supplied gradients. The float32 callback declares precision \(10^{-7}\). The float64 control uses default precision. The usual wrapper run allows MIGRAD retries and the SIMPLEX fallback. The direct run calls MIGRAD once with the fallback disabled. On both platforms all five builds share the same 48 valid parents with the usual wrapper and 35 with the direct call.

Each cell below gives counts for macOS and Linux, respectively. All reported valid sides and complete contours pass the independent accuracy criteria. Each build reproduces all 48 default-precision baseline records, including calls, in each mode on both platforms.

| Build | Valid sides, usual | Valid sides, direct | Complete intervals, usual | Complete intervals, direct | Complete contours, usual | Complete contours, direct |
|---|---:|---:|---:|---:|---:|---:|
| Baseline | 273 / 271 | 262 / 261 | 116 / 115 | 114 / 113 | 25 / 25 | 25 / 25 |
| Before the precision change | 478 / 478 | 350 / 350 | 239 / 239 | 175 / 175 | 48 / 48 | 35 / 35 |
| Guarded | 361 / 361 | 288 / 289 | 166 / 166 | 133 / 133 | 33 / 33 | 28 / 28 |
| Two starts | 361 / 361 | 288 / 289 | 166 / 166 | 133 / 133 | 33 / 33 | 28 / 28 |
| Failed point | 419 / 419 | 290 / 290 | 195 / 195 | 131 / 131 | 38 / 38 | 28 / 28 |

All three retries preserve every baseline valid side exactly. Each of the guarded and two-start variants changes one previously complete contour, and that contour still meets the accuracy criterion. With the usual macOS wrapper and a supplied gradient, the baseline and failed-point builds produce 180 valid sides and 17 contours, the guarded variants produce 192 and 19, and the historical build produces 240 and 24. With numerical gradients the respective counts are 93 and 8 for baseline, 239 and 21 for failed point, 169 and 14 for each guarded variant, and 238 and 24 for the historical build.

Across both platforms, the largest MINOS coordinate discrepancy is 0.207% of the exact displacement, and the largest level discrepancy on an unclipped valid side is 0.405% of `Up`. The largest contour vertex level error is 2.638% on the historical build and 0.925% across the retries. The largest valid parent objective gap is 0.001190 in units of `Up`.

Call totals include unsuccessful operations. The Python counts agree with the recorded callbacks, and all per-interval `MError.nfcn` counts agree with those callbacks. The table gives FCN and gradient calls for each platform. The [summary script](summarize.py) also prints the direct-call totals.

| Build | macOS usual MINOS | macOS usual contour | Linux usual MINOS | Linux usual contour |
|---|---:|---:|---:|---:|
| Baseline | 17,656 / 734 | 21,793 / 1,495 | 17,706 / 738 | 21,730 / 1,509 |
| Before the precision change | 22,623 / 667 | 41,747 / 1,798 | 22,799 / 673 | 41,636 / 1,787 |
| Guarded | 45,910 / 861 | 38,433 / 1,682 | 46,669 / 872 | 38,775 / 1,704 |
| Two starts | 51,189 / 908 | 40,424 / 1,693 | 51,911 / 921 | 40,883 / 1,714 |
| Failed point | 36,175 / 734 | 44,787 / 1,495 | 36,867 / 738 | 44,804 / 1,509 |

The usual wrapper's parent fits cost 8,791 FCN and 143 gradient calls on macOS and 8,624 FCN and 143 gradient calls on Linux.

The failed-point build makes 15 NaN-input calls in the usual contour panel on each platform. On macOS the failing case is `calibration/1/free/4096/numerical/float`, a rejected contour of 467 calls. This model has no bound and uses numerical gradients throughout. The trace shows an inner curvature update yielding a negative diagonal for `group`, the inner fit being accepted as valid, and the next seed sampling a NaN coordinate. The shell commands below select this exact case. The other builds make no nonfinite calls in the panel.

## Independent scoring

Both objective Hessians are a nonnegative weighted Gram matrix plus a diagonal ridge from independent Gaussian auxiliary constraints. The smallest ridge coefficient \(\mu>0\) gives a global Hessian lower bound on every conditional problem. Each constrained optimum is unique. The [oracle](oracle.py) solves these problems in float64 using damped Newton steps and an analytic Hessian. If an unconstrained nuisance solution violates the single bound, the oracle solves the problem at the bound. Strong convexity bounds the objective gap by \(\|r\|^2/(2\mu)\), where \(r\) is the gradient in the free coordinates, with any nonnegative component at a lower limit replaced by zero. The oracle checks this bound is at most \(2\times10^{-14}\), subject to float64 rounding. The [four tests](test_oracle.py) check analytic quadratic profiles, active-bound conditions, the model derivatives and the two-bin reference.

MINOS accuracy requires the correct limit status and a coordinate error within 3% of the exact one-sided displacement. An unclipped side must also reach the independently profiled level within 3% of `Up`. A complete contour has eight distinct vertices and closure at 68% confidence. Each vertex must be feasible and within 3% of the requested profile level. The score uses the higher-precision profile minimum and the returned coordinates. It checks vertex levels. Interpolation between vertices, statistical coverage and behaviour on large or multimodal problems are outside this panel.

## Reproduce

Measured on macOS arm64 and independently replayed on Linux x86-64 with the five prepared builds from [the earlier replay](../README.md#repeat-the-experiments). The macOS run used Python 3.14.10, NumPy 2.5.5 and SciPy 1.18.1. The runner checks both the Python package and compiled extension origins, records the extension SHA-256, and sets BLAS thread limits to one. The baseline uses ROOT `5a24534344` and the historical build uses `aeb9e49268`. Point `build` at the prepared builds for the platform under test.

```sh
q=$PWD/patches/root/profile-precision/convex
build=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/profile-replay
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/convex-1231
bash "$q/run.sh" "$build" "$out"

cd "$build"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export MKL_NUM_THREADS=1 BLIS_NUM_THREADS=1
for v in base pre guarded two-starts failed-point; do
    PYTHONPATH=$PWD/$v env/bin/python -B "$q/two_bin.py" "$v"
done
PYTHONPATH=$PWD/guarded env/bin/python -B "$q/two_bin.py" guarded --debug
PYTHONPATH=$PWD/failed-point env/bin/python -B "$q/probe.py" failed-point \
    "$out/failed-point-compact.json" --select '^calibration/1/free/4096/numerical/float$' --debug
```
