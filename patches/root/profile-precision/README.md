# MINOS and contours with a declared function precision

**Hold the change to the default algorithm.** A retry recovers the single-precision likelihoods. A two-parameter example still receives a valid interval with an endpoint near 1 when the correct endpoint is 2.68328. The same example defeats double precision. A numerical check on the local solution cannot exclude a distant competing minimum.

Even with a single, strongly convex minimum, [two costs can agree at every float32 input](quantized/README.md) while their signed MINOS errors differ. No value-only algorithm can guarantee better than 3.85% on both. [Change the offset interactively](https://christophdeil.com/minuit-checks/fit-cases/rounding.html) to see what the solver can distinguish.

A [refit of the initial minimum](scaled-path/parent/README.md) combined with conditional continuation and checked contours reaches all eligible intervals on two blocks of 6,000 fits on each platform. Every signed error is within 3% of both independent and paired double solutions. It doubles the evaluation count and can accept the wrong center even on a two-dimensional example.

The [covariance-scaled continuation](scaled-path/README.md) reaches 17,978 of 17,992 eligible intervals on macOS and 17,992 of 17,996 on Linux. No newly valid coordinate differs from the independent endpoint by more than 0.37% of the correct displacement. The fitted centers matter. Measured from their own fitted centers, **180 and 181 of the new MINOS errors miss the paired double result by more than 3%**. The [contour experiment](scaled-path/contours/README.md) reaches every eligible contour if permitted to revise the local target. It also recovers 113 wrong contours with the same observations as an accurate control. Both experiments leave the original 6,000 default-precision records unchanged on each platform.

The [curvature experiment](curvature/README.md) reaches 17,956 of 17,992 eligible intervals on macOS and 17,951 of 17,996 on Linux. All newly valid sides of the three likelihoods pass an independent level and position check on each platform. In a separate [two-parameter fit](curvature/two-wells.cxx) the retry gives ±1 instead of ±2. A [smooth Gaussian profile](smooth/README.md) also shows how the safeguards can reject a correct endpoint.

**For a model author, improving the arithmetic is immediately useful.** On each machine, with unmodified Minuit2, a centered Gaussian cost, the original exponential residuals and the Poisson deviance calculated per bin give 18,000 of 18,000 intervals and 6,000 of 6,000 contours across 2,000 datasets per model. The largest independent level discrepancies are below 0.09% for endpoints and 0.22% for contour vertices. Subtracting a constant from the rounded Poisson sum loses 94 previously valid sides on macOS and 85 on Linux. The two-well counterexample survives even an exact change of offset. [Costs, evaluation counts and independent checks](stable/README.md)

[Likelihoods](likelihoods.py) · [Independent endpoint check](check_levels.py) · [Two-well example](alternative/remote-well.cxx) · [Counterexamples to the first design](independent/results.md) · [Retry from the failed point](alternative/results.md) · [Centered derivative steps](local-scaling/README.md) · [Residual check](continuation/README.md) · [Conditional fits on both platforms](basins/README.md)

A [line fit, six counts and a double well](finite-inputs/README.md) show how missing nuisance steps lead to nonfinite model inputs. An early stop preserves every endpoint and coordinate in the main panel and loses 128 correct automatic refits in a separate test. Two replacements for the missing step recover hundreds of accurate sides but also add off-level contours.

## Why the regression appears

The user precision survives a fit after [ROOT #24774](https://github.com/root-project/root/pull/24774). This fixes the stored state. It also exposes a numerical problem in the conditional minimizations inside MINOS and contours. At a large objective offset the numerical gradient samples an interval set by a target proportional to `sqrt(eps) (|F| + Up)`. At `eps = 1e-7` that interval can cover a sizeable fraction of a confidence interval. A biased gradient can leave MIGRAD above its EDM goal when it stops at its machine limit. Accepting that status without another check already gives [wrong intervals](../../audit-2026-12-30/probes/minos-rule-wrong-intervals.cxx).

The [guarded experiment](experiments/guarded.patch) first runs the original minimization. For a finite failure above the EDM goal it requires a coarse declared precision, an accurate parent covariance and enough numerical resolution and remaining calls. It retries the conditional fit with a smaller finite-difference target, limited to 1% of `Up` subject to a rounding floor. The declared precision, EDM test and ordinary outer MIGRAD are unchanged.

For a recovered one-dimensional crossing it refits at the predicted endpoint, probes the nuisance curvature along covariance directions and their pairwise sums and differences, checks the profile at two nearby coordinates and releases the parameter to look for a lower minimum. For a recovered contour it refits the nuisance parameters at each proposed vertex. The extra checks are expensive. The approach is local and the covariance checks grow quadratically in the number of nuisance parameters. It is an experiment to test the recovery criterion.

A separate test with **strictly convex objectives** also rules out the current retries. The guarded version passes a nonfinite nuisance coordinate to the model 15 times in a two-bin fit and still fails to find the upper endpoint. The original algorithm never calls this example with a nonfinite input. A second failure affects the failed-point retry in a five-parameter contour. [Two-bin reproducer](convex/two_bin.py) · [Convex models, both architectures](convex/README.md)

## Single-precision likelihoods

The same 100 seeds per model, with float32 arithmetic and precision `1e-7`. A MINOS interval requires both sides valid. A complete contour has eight distinct vertices plus closure, at 68% for the first two parameters. Each table entry lists Gaussian, exponential decay and Poisson fits, in that order. On macOS one Poisson MIGRAD fails, leaving 200, 300 and 396 possible intervals. On Linux the denominators are 200, 300 and 400. Calls are totals on macOS over valid parent fits, including unsuccessful profiles. The double reference and independent scores are excluded.

| Build | macOS intervals | macOS contours | Linux intervals | Linux contours | Fit + MINOS calls | Contour calls |
|---|---|---|---|---|---:|---:|
| iminuit 2.34.0 release wheel | 199 / 295 / 379 | 83 / 96 / 97 | 200 / 294 / 388 | 87 / 96 / 95 | 97,874 | 122,962 |
| Before the precision change | 199 / 295 / 378 | 83 / 96 / 97 | 200 / 294 / 388 | 87 / 96 / 95 | 97,949 | 123,274 |
| ROOT `5a24534344` | 100 / 300 / 98 | 3 / 100 / 0 | 100 / 300 / 95 | 3 / 100 / 0 | 72,782 | 39,396 |
| [Python fallback](../../audit-2026-12-30/iminuit-minos-precision-mitigation.patch) | 199 / 295 / 378 | 83 / 96 / 97 | 200 / 294 / 388 | 87 / 96 / 95 | 97,949 | 123,274 |
| [First retry](experiments/early.patch) | 200 / 300 / 380 | 100 / 100 / 99 | 200 / 300 / 381 | 100 / 100 / 100 | 122,613 | 134,764 |
| [Axis checks alone](experiments/axis-only.patch) | 200 / 300 / 379 | 100 / 100 / 99 | 200 / 300 / 381 | 100 / 100 / 100 | 142,812 | 164,743 |
| Guarded | 200 / 300 / 379 | 100 / 100 / 99 | 200 / 300 / 381 | 100 / 100 / 100 | 155,892 | 174,031 |
| [Two retry starts](experiments/two-starts.patch) | 200 / 300 / 386 | 100 / 100 / 99 | 200 / 300 / 380 | 100 / 100 / 100 | 163,102 | 188,203 |
| [Failed-point retry and bracket](alternative/results.md) | 200 / 300 / 391 | 100 / 100 / 99 | 200 / 300 / 391 | 100 / 100 / 100 | 109,067 | 163,672 |

The Python fallback reproduces the earlier behaviour on these samples, including a Poisson contour point 17.76% off its target level on macOS. The guarded variant reaches the release interval counts on macOS and misses seven Poisson intervals relative to the release on Linux. No version in this table meets all the accuracy, recovery and cost goals. The apparent net loss of seven Linux intervals hides gains and losses. At the level of individual sides the guarded version loses 17 valid release sides and adds 11, and two starts lose 18 and add 11. All the lost sides pass the independent accuracy check. [Trace and diagnosis](basins/README.md)

## Extending to 2,000 datasets per model

Seeds 0–99 are the original sample, 100–999 and 1,000–1,999 extend it. The totals below include the original sample. The [paired replay](traces.py) compares the parent minimum, individual valid sides including those in incomplete intervals, every vertex of an existing complete contour, and total calls. The [independent scorer](check_levels.py) separately verifies the endpoints of newly complete intervals. It uses the closed Gaussian profiles and least squares with the signed square root of the Poisson deviance and an analytic Jacobian. It also checks that a ±3% bracket about the endpoint straddles the target. For a contour the two plotted coordinates are held fixed and the other coordinates profiled in double precision.

| Platform and variant | Valid complete intervals | Complete contours | Largest endpoint difference | Largest contour level error | Fit + MINOS calls | Contour calls |
|---|---:|---:|---:|---:|---:|---:|
| macOS baseline | 9,905 | 2,072 | 1.962% | 0.195% | 1,457,917 | 789,145 |
| macOS guarded | 17,661 | 5,991 | 1.962% | 0.810% | 3,136,020 | 3,535,300 |
| macOS two starts | 17,677 | 5,993 | 1.962% | 0.810% | 3,263,882 | 3,815,026 |
| Linux baseline | 9,915 | 2,073 | 0.161% | 0.199% | 1,455,977 | 789,897 |
| Linux guarded | 17,667 | 5,988 | 0.171% | 1.090% | 3,139,394 | 3,533,268 |
| Linux two starts | 17,712 | 5,992 | 0.161% | 1.090% | 3,268,469 | 3,812,439 |

The guarded replay preserved all 21,480 macOS and 21,457 Linux previously valid **sides**, all existing complete contours and every parent fit. It added 14,163 and 14,202 valid sides respectively. On the 7,756 macOS and 7,752 Linux newly complete intervals the largest independent endpoint level discrepancies were 0.328% and 0.345% of `Up`, with no missed bracket. A count of newly complete intervals can exceed half the number of new sides because a previously incomplete interval may already have one good side.

At default precision both the guarded and two-start variants reproduce all 6,000 records exactly on both platforms. This includes 36,000 valid sides and 6,000 complete contours on each machine, with the original call counts.

The endpoint difference measures the difference in **coordinates** divided by the corresponding double MINOS error magnitude. All valid intervals had a valid double reference. Errors measured from different fitted centres can differ more. On macOS the largest relative change of a signed error was 21.795%. Poisson seed 243 has a profile level error of 3.83% on the width parameter. The same endpoints were already present in the baseline. The separation of shared and added results matters.

## The two-well test

Write `u = y − x / (2 + 2x²)`, `w = 1/2 + u/(1 + u²)`. The stiff example is

```text
F = 1024 + x² + 32 (u² − 1)² + (0.1 − 0.875 x²) w
```

Here `0 ≤ w ≤ 1`. The penalty is nonnegative, vanishing at `u = ±1` where the two extreme weights are attained. The exact profile above the global minimum is therefore `min(x², 0.1 + x²/8)`. The upper endpoint for `Up = 1` is `sqrt(7.2)`. The start at `(0, −1)` already minimizes the joint cost. At `x = 1` a local solution gives exactly the desired increase while the other well costs only 0.225.

The [probe](alternative/remote-well.cxx) gives the same numbers on both machines. Baseline float rejects the upper side. Guarded float reports a valid 0.999982296 in 120 calls, the two-start variant reports that coordinate in 126 calls, and baseline double reports 1.000000000 in 23 calls. A second, less stiff case in the same file is solved by double precision. Both guarded variants reject that case and the failed-point retry accepts the wrong well.

[The extended grid](oblique-wells.cxx) varies well separation, scales, offsets, direction of the nuisance axes, curvature, bounds and starts. Its rational weight gives an exact profile even with an unbounded nuisance range. The bounds, when present, accommodate both conditional optima. These are deliberately **adversarial** draws. The ratios do not estimate a failure rate for real applications.

| Variant | New valid sides | More than 3% off exact | Of those, double within 3% | New vs double differs by over 3% |
|---|---:|---:|---:|---:|
| Earlier ROOT, macOS | 200,402 | 162,102 | 11,534 | 33,713 |
| First retry, macOS | 192,185 | 136,573 | 3,677 | 37,998 |
| Failed point, macOS | 205,251 | 120,091 | 1,739 | 59,688 |
| Axes, macOS | 9,539 | 9,335 | 11 | 156 |
| Guarded, macOS | 4,649 | 4,521 | 0 | 85 |
| Two starts, macOS | 4,865 | 4,523 | 0 | 260 |
| Failed point, Linux | 205,240 | 120,057 | 1,718 | 59,640 |
| Axes, Linux | 9,531 | 9,327 | 11 | 158 |
| Guarded, Linux | 4,641 | 4,517 | 0 | 83 |
| Two starts, Linux | 4,860 | 4,520 | 0 | 258 |

Each row uses 210,000 paired fits. “New” refers to a side marked invalid in float on `5a24534344`. Compare the candidate and the unmodified double run separately to the exact solution. For the macOS guarded variant, only 43 of the new sides have a correct double result. On the other 4,606 sides agreement with double is weak evidence. Of the 4,649 new sides 128 reach the exact target and the rest miss it. Restricting the comparison to a correct double reference would hide most of the failures. The earlier ROOT build also loses 4,545 previously valid sides and changes another 130,133 on macOS. In contrast all retry experiments in the table preserve previously valid sides on this grid.

## Other checks on the guarded design

- On the [independent grids](independent/results.md) on macOS there are six more valid sides and 25 more contours in 7,200 correlated fits, 2,359 more valid sides in 93,312 shoulder fits and no change to valid sides on the first 48,600 two-well fits. No new side outside the 3% criterion there. Rotating and rescaling a different family of wells reversed the conclusion.
- [The curved-valley grid](stress.py) with 151,200 runs per precision changes zero records at default precision. At `1e-7` it adds 681 intervals in the second coordinate and 733 contours, with no new misses over 3%. [Another 60,000 valleys](valley-random.cxx) gain two intervals, with the originally valid intervals unchanged.
- The [paired ROOT sweep](../validation-1231/) on macOS changes 2,663 of 252,000 records. It adds 989 complete MINOS results and 1,283 contours. No outer MIGRAD changes. The parent minimum, MINOS, contours and two HESSE entry points are compared separately.
- [Call-limit probe](call-budget.cxx) across 1,200 sides, three strategies and limits 1–200. The reported counts agree with the callbacks. All 897 accepted sides stay within the limit. On 208 rejected sides a group of evaluations exceeds the limit. This remains a soft limit.
- The guarded patch includes a Gaussian regression. The new refinement getters are absent in the original API. [Compiling just the numerical assertions](regression.sh) separately reproduces the failure at the validity check. The standalone tests passed on macOS arm64 and Linux x86-64. The macOS integrated ROOT run matched the baseline on every CTest name, including the existing HistFactory failure. The adverse numerical results above are the reason to hold the patch.

## Repeat the experiments

[Build the bindings](build.sh) with Python 3.14 and the versions pinned there. The checkout needs [ROOT](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6) and [iminuit](https://github.com/scikit-hep/iminuit/tree/27c13b6c2b423f9a4d95aea8b5807d4b6173a768) as local Git objects. The historical comparison uses ROOT `aeb9e49268`. The release wheel is a separate reference. Use a fresh build directory. Run from the repository root.

```sh
q=$PWD/patches/root/profile-precision
v=$PWD/patches/root/validation-1231
d=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/profile-replay
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
names='base guarded pre wrapper release642 early axis-only two-starts failed-point'
bash "$q/build.sh" "$HOME/code/oss/root" "$HOME/code/oss/iminuit" "$d" $names
QUICK=1 bash "$q/replay.sh" "$d" $names
bash "$q/replay.sh" "$d" base guarded two-starts
for name in guarded two-starts; do
    for first in 0 100 1000; do
        "$d/env/bin/python" "$q/check_levels.py" --base "$d/base-$first.json" "$d/$name-$first.json"
    done
done
"$d/env/bin/python" "$q/check_levels.py" "$d/guarded-100.json"
for precision in float double; do
    "$d/env/bin/python" "$q/traces.py" "$d" guarded two-starts --precision "$precision"
done
(cd "$q" && "$d/env/bin/python" -m unittest -q test_levels)
# Optional independent comparisons in a fresh directory
d2="$d-other"
bash "$q/build.sh" "$HOME/code/oss/root" "$HOME/code/oss/iminuit" "$d2" base stencil centered bracket
for variant in base stencil centered bracket; do
    for first in 0 100; do
        PYTHONPATH="$d2/$variant" "$d2/env/bin/python" -B "$q/likelihoods.py" --first "$first"
    done
done
for precision in float double; do
    "$d2/env/bin/python" -B "$q/traces.py" "$d2" stencil centered bracket --precision "$precision" --count 200
done
```

For the C++ tests use the [standalone instructions](../validation-1231/README.md), including the Linux leak control. Each variant is a complete diff against the same reference. The option `QUICK=1` on `wells.sh` selects the first 30,000 draws alone. The older-build comparison uses an additional standalone build of the pre-change code.

```sh
bash "$v/prepare.sh" "$HOME/code/oss/root" "$d/native"
cd "$d/native"
bash "$q/variants.sh"
for name in base early guarded axis-only two-starts failed-point; do
    bash "$v/check.sh" "$name"
done
bash "$q/regression.sh"
bash "$q/wells.sh" guarded axis-only two-starts failed-point early
python3 "$q/stress.py" base guarded
for name in base guarded; do
    bash "$v/probe.sh" "$name" "$q/valley-random.cxx" "$name-random"
    "./$name-random" 60000 > "random-$name.log"
done
python3 "$q/check-random.py" guarded
bash "$v/probe.sh" guarded "$q/call-budget.cxx" budget
./budget > budget.txt
awk 'NR>1 {v+=$4; m+=($7!=$8); o+=($8>$2); u+=($4 && $8>$2)} END {print NR-1,v,m,o,u}' budget.txt
```
