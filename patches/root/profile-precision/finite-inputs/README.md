# Nonfinite inputs during MINOS and contour calculations

[Two short Python examples](small.py) · [Line fit](scientific-fit.cxx) · [Six counts](poisson-fit.cxx) · [Double well](double-well.cxx) · [Automatic refit in ROOT](wrapper.cxx)

**Hold all three changes.** A finite initial point can have a NaN error on a nuisance parameter. Using that error to set a numerical derivative step sends NaN coordinates to the model. Stopping early can prevent the bad calls and still break a later fit. Substituting a finite step recovers accurate MINOS errors but can expose a separate problem with contour points.

## Two parameters and six observations

Fit the counts 667, 743, 713, 741, 780, 832 with means `a + bx`, for `x = −2.5, −1.5, …, 2.5`. Start at (744, 29) with steps (8, 4), strategy zero and a 180-call request. Use the default numerical precision and round the final objective to float32. There are no limits. The parent fit is valid, including finite errors on both parameters, and does not receive a nonfinite input.

The exact optimum is `a = 746` and `b = 27.34629803`. The intercept follows from the total rate and the two score equations. The [independent calculation](poisson-fit.cxx) solves the slope score, then reoptimizes the intercept by bisection on each side. At a rise of one the exact endpoints are 20.84669598 and 33.84492957.

| Cost and build | Lower / upper valid | Observed MINOS calls | Reported | Nonfinite |
|---|---|---:|---:|---:|
| Raw sum, float32, iminuit 2.34.0 | No / yes | 106 / 109 | 69 / 72 | 20 |
| Raw sum, float32, ROOT `5a24534344` | No / yes | 106 / 109 | 91 / 94 | 20 |
| Raw sum, float32, stop before a missing derivative step | No / yes | 86 / 89 | 86 / 89 | 0 |
| Raw sum, double, original | Yes / yes | 27 | 27 | 0 |
| Per-bin deviance, float32, original | Yes / yes | 38 | 38 | 0 |

Pairs of counts give macOS arm64 then Linux x86-64. The raw objective sums `2(μ − n log μ)`. For these positive counts, compute `2[(μ−n) − n log1p((μ−n)/n)]` per bin before rounding. Both deviance endpoints and all twelve contour vertices then agree in level with the independent calculation to within 0.01% of the requested rise. No model evaluation of a nonpositive rate was needed. See [the larger likelihood study](../stable/README.md) for the distinction between changing the summands and subtracting a constant after reduction.

A [least-squares line](scientific-fit.cxx) gives another small example with a closed-form covariance. During MINOS on the slope, 15 out of 46 calls receive a nonfinite coordinate, all on the failing upper side. The contour calculation makes 76 calls with the same 15 nonfinite inputs and returns no points. The early stop removes those 15 calls from each operation and returns the same valid lower side.

## Why an apparent fix fails in the wrapper

For the unshifted double well, round the final value of `16 + x² + y²(1 − 5y² + 3y⁴)` to float32. Start at (0.00323, 0) with steps (0.03125, 0.5), strategy zero and a 120-call request. The valid parent has an unusable x error. The first finite observations on both sides of y are lower than the parent. Returning immediately on a NaN step hides both discoveries.

[profile-check-start](profile-check-start.patch) checks the finite fixed values and transformed free coordinates. If a necessary numerical derivative step is missing, it still takes one finite observation. This keeps both `NewMinimum` flags and replaces 32 calls, 30 with nonfinite inputs, by two. It preserves all the measured MINOS and contour results of the 252,000-fit comparison below.

Change just `x²` to `(x − 0.3 y²)²`. ROOT's `Minuit2Minimizer::GetMinosError` uses the lower observation as a new starting state. That state has a zero step on x. The automatic refit stalls. The exact solution for the positive well is (0.3, 1) with objective 15. The interval ends on that branch at `sqrt((5 ± sqrt(13))/6)`, giving errors −0.517913 and +0.197605.

| Build | Success | Refit x | Reported minimum | Lower / upper error | Calls | Nonfinite |
|---|---|---:|---:|---|---:|---:|
| Original | Yes | 0.300249 | 15.000001 | −0.518095 / +0.197411 | 137 | 30 |
| Early stop with observation | No | 0.002586 | 15.017358 | −0.252162 / +0.215520 | 185 | 0 |
| [Minimum numerical step](profile-step-floor.patch) | Yes | 0.300249 | 15.000001 | −0.518095 / +0.197411 | 115 | 0 |
| [Coordinate-based step](profile-step-scale.patch) | Yes | 0.298453 | 15.000002 | −0.517821 / +0.197685 | 125 | 0 |

In the failed refit the returned coordinates even give 15.086476 when re-evaluated. The two step alternatives use Minuit2's existing `gsmin`, or the larger of that and `0.1 max(1, |x_internal|)`, for an unusable error in the initial gradient calculation. They also check the starting coordinates in conditional fits. Neither can prevent every possible overflow. The [callback controls](callbacks.cxx) include four cases with a step as large as the largest finite double in which the early stop still permits nonfinite calls. An infinite step with finite limits can work.

## Paired measurements

The [shifted-well grid](shifts.py) combines 121 coefficients, two signs of the starting x, three offsets and three scales on the squared residual. It checks consistency of the objective with the returned coordinates, center accuracy and both signed errors. A good fit requires success, a scaled residual within 0.03, `||y|−1| ≤ 0.0075`, and both errors within 3% of the analytical solution. All 2,178 double controls per platform are unchanged. The table covers the 2,178 rounded fits on each machine.

| Build | Success | Accurate | Previously accurate fits lost | New accurate fits | Nonfinite calls |
|---|---:|---:|---:|---:|---:|
| Original | 2,112 | 2,112 | — | — | 7,260 |
| Early stop | 2,016 | 1,984 | 128 | 0 | 0 |
| Minimum step | 2,178 | 2,176 | 0 | 64 | 0 |
| Coordinate-based step | 2,178 | 2,178 | 0 | 66 | 0 |

On a separate 6,000-case panel, 5,211 / 5,212 starts are valid with finite callbacks. Each alternative removes 1,241 nonfinite inputs from the subsequent operations. The minimum step adds 36 valid sides, the coordinate-based step 35. Both add three complete contours. None of those gains misses the [analytically minimized level](levels.py) by 1%. This measures the level relative to the adopted minimum and cannot tell whether a distant lower basin exists.

On the [standard 252,000 records](../../validation-1231/README.md) the originals have 249,614 / 249,639 valid MIGRAD results. They pass nonfinite parameters to the objective 5,015 / 4,891 times in MINOS and 37,042 / 34,793 times in contours. In 21 / 11 MINOS records and 27 / 18 contour records, reported and observed counts differ. All three alternatives remove all of those calls and count disagreements in this panel. Every parent result is unchanged.

| Variant | New valid sides | New complete contours | New contours missing the level by over 3% | Previously complete contours with changed coordinates |
|---|---:|---:|---:|---:|
| Early stop | 0 | 0 | 0 | 0 |
| Minimum step | 258 / 283 | 879 / 832 | 11 / 4 | 298 / 284 |
| Coordinate-based step | 261 / 278 | 884 / 833 | 7 / 2 | 306 / 293 |

Neither step alternative loses a valid side or complete contour. All newly valid sides pass independent ±3% brackets. All changed complete contours passed the 3% level check before and after. Each step alternative also changes one explicit HESSE result from a user state on each platform. The HESSE call on a saved `FunctionMinimum` is unchanged.

[Replay the missed vertices](recheck.py) to see the individual draws. All 15 misses with the minimum step occur in curved valleys of the form `Σ aᵢdᵢ² + Σ bᵢ(dᵢ₊₁ − dᵢ²)²` with positive coefficients. The largest rise is 1.984286 for a target of one, at draw 11220 on macOS, exact arithmetic mode, offset exponent 10, strategy 2. The other seven vertices can look good. In the two-parameter example `x² + y² + 4(y − x²)²`, at the upper y intercept the conditional minima obey `x² = y − 1/8`. The repeated axis fit can stop at the saddle near zero instead.

## Replay

For all three variants the integrated ROOT comparisons match the baseline by test name. This is 720/721 on macOS and 737/738 with multithreading on Linux. Only the pre-existing HistFactory test fails. The off-level contours were found by the numerical comparison.

For a quick run use `uv run --python 3.14 --with iminuit==2.34.0 python -B small.py`. For the native tests prepare the [standalone baseline](../../validation-1231/README.md) first. Use Bash, NumPy and SciPy. The two new gtests in each patch fail on the original. Each experimental build passes 32 gtests in Release and Debug with ASan, and 14 CTests on both systems. On Linux, compare separately against the known baseline matrix allocation leak as described in the build instructions.

```sh
# Set scripts to the absolute path of patches/root/validation-1231, then work in scratch.
src=$scripts/../profile-precision/finite-inputs
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
for name in profile-check-start profile-step-floor profile-step-scale; do
    cp "$src/$name.patch" patches/
    ASAN_OPTIONS=detect_leaks=0 bash "$scripts/check.sh" "$name"
done
bash "$src/run.sh"
bash "$src/wrapper.sh"
for name in profile-step-floor profile-step-scale; do
    python3 -B "$src/panel.py" --trial "$name" > "$name-inputs.log"
    python3 -B "$scripts/profile_levels.py" --all "$name" > "$name-levels.log"
    python3 -B "$src/recheck.py" "$name" "$name-levels.log"
done
```

`run.sh` also checks binary64 controls, true parameter and call limits, fixed coordinates, gradient, G2 and full Hessian callbacks. `wrapper.sh` saves the direct native records and ROOT wrapper results separately. For the shifted example, run `wrapper-study/wrapper-base 1 0 0 0 120 .3 .00323 .03125 4` after the comparison.
