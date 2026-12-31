# Following the conditional minimum through a failed MINOS scan

**Keep this as an experiment.** On three likelihoods a derivative-free continuation recovers most missing intervals, and the [contour extension](contours/README.md) can recover every contour whose parent fit succeeds. Two tests rule out adopting the method as a general fallback. A shifted fit center can spoil the reported errors even when the endpoint coordinates are excellent. A second nuisance minimum can make an apparently accurate endpoint wrong by almost a factor of two.

[Refining the initial fit](parent/README.md) fixes the signed errors on both the original and a second block of seeds. It introduces a separate decision about adopting a new minimum.

For an immediate remedy where the model is under the caller’s control, [form small contributions before rounding the sum](../stable/README.md). For comparisons with changes to precision, EDM or curvature see the [main study](../README.md).

[Another native MIGRAD pass](native/README.md) with a tighter derivative step also recovers the original intervals and contours. About 72% of its Poisson covariance matrices remain more than 3% off despite an accurate flag.

## One side at a time

ROOT [`5a24534344`](https://github.com/root-project/root/tree/5a24534344/math/minuit2) first attempts the original crossing. [The retry](continuation.hxx) only considers failed sides with a finite step, 2–7 free parameters, covariance status 3, precision at least 10⁻⁸ and estimated rounding below 0.003 Up. A new minimum or an exhausted crossing budget ends the scan without a retry.

1. Re-evaluate the parent and check for a resolvable local improvement. Predict the nuisance motion from the parent covariance and then from preceding corrected points.
2. At fixed scan coordinate, use the conditional covariance to choose directions. Sample three function values along a direction, evaluate the proposed quadratic minimizer and keep measured improvements. Respect external bounds and add feasible coordinate directions on boundary faces.
3. Scale the stopping estimate by the number of nuisance directions. When a sweep stalls, change the distance between samples. Interpolate the square root of the rise and check a narrow bracket around the crossing. Include the estimated uncertainty of the parent value.
4. Charge at most `min(remaining calls, 48 + 34 n)` additional FCN evaluations for n free parameters. These are local error estimates. They give no bound on a competing well. The prototype returns a crossing derived from the parent state. It does not construct an independent nuisance covariance at that point.

## Paired likelihoods

[Data and costs](../../../audit-2026-12-30/probes/minos-precision-float32.py) use seeds 0–1,999 in each family, cost arithmetic in float32 and `precision=1e-7`. A complete interval requires two valid sides. A Poisson fit has four parameters, so one failed fit removes four eligible intervals. The exponential decay controls retain all 6,000. Measured calls include the eligible parent fit once and all its MINOS scans. Contours have a separate count. All three costs use numerical derivatives.

| Platform | Model | Eligible | Complete before → after | New valid sides | Fit + MINOS FCN before → after |
|---|---|---:|---:|---:|---:|
| macOS arm64 | Gaussian | 4,000 | 2,000 → 4,000 | 3,132 | 228,264 → 303,896 |
| | Exponential decay | 6,000 | 6,000 → 6,000 | 0 | 389,511 → 389,511 |
| | Poisson | 7,992 | 1,905 → 7,978 | 11,345 | 840,142 → 1,401,383 |
| | **Total** | **17,992** | **9,905 → 17,978** | **14,477** | **1,457,917 → 2,094,790** |
| Linux x86-64 | Gaussian | 4,000 | 2,000 → 4,000 | 3,128 | 228,219 → 303,831 |
| | Exponential decay | 6,000 | 6,000 → 6,000 | 0 | 389,244 → 389,244 |
| | Poisson | 7,996 | 1,915 → 7,992 | 11,400 | 838,514 → 1,403,078 |
| | **Total** | **17,996** | **9,915 → 17,992** | **14,528** | **1,455,977 → 2,096,153** |

In the first 100 macOS seeds, Gaussian improves from 100 to 200 complete intervals and Poisson from 98 to 393 of 396. [Paired records](pair.py) retain all 21,480 previously valid float sides on macOS and all 21,457 on Linux, including their coordinates. Every parent result is unchanged. With double costs at the default precision the full 6,000 records, including 36,000 sides and 6,000 contours, remain identical on each machine. [Rebuilding iminuit](bindings.py) at `27c13b6c` against both source trees reproduces those side gains and retention counts. Comparing different installed releases would also change the underlying minimizer.

## Three different accuracy tests

For an endpoint x and fitted center m, let r and c denote the reference endpoint and center. Divide the coordinate difference `|x − r|` and the error difference `|(x − m) − (r − c)|` by `|r − c|`. For the level check, profile the nuisance parameters independently at x and compare the rise above the independent minimum with Up. A score of 3% is a diagnostic threshold in this study.

[Independent profiles](audit_profiles.py) use analytic Gaussian results, a one-dimensional rate search with linear elimination for the exponential, and signed Poisson deviance residuals with analytic derivatives for the binned likelihood. [A second implementation](likeness.py) uses a damped Newton solve for the Poisson nuisance fit. [Arithmetic and geometry checks](precision_checks.py) inspect the actual NumPy dtypes and repeat calculations with rounded input data.

| Platform | Sides | Count | Coordinate >3% vs independent / double MINOS | Signed error >3% vs independent / double MINOS | Independent rise >3% |
|---|---|---:|---:|---:|---:|
| macOS | Retained | 21,480 | 0 / 0 | 792 / 742 | 2 |
| | Recovered | 14,477 | 0 / 0 | 152 / 180 | 0 |
| Linux | Retained | 21,457 | 0 / 0 | 786 / 735 | 0 |
| | Recovered | 14,528 | 0 / 0 | 156 / 181 | 0 |

The largest recovered coordinate errors against the independent solution are 0.3662% and 0.3420%. The largest recovered errors in the rise are 0.7296% and 0.6778%. Yet the largest recovered signed errors against paired double MINOS reach 4.82% and 4.26%. Both inherited level failures are on the width of the macOS Poisson fit at seed 243. Its endpoint coordinates differ from the independent solution by less than 2%, while the signed errors can differ by 22%. A second scan of the same conditional branch cannot repair a displaced parent.

## Controls that change the decision

- **Strictly convex shoulders.** [The two-variable generator](convex-shoulder.cxx) sums two smooth convex differences in invertible affine coordinates. The exact conditional solution is a clipped line. In [43,740 cases](score_strict.py), the retry adds 16,643 sides on macOS and 16,642 on Linux. No new side fails the 3% check. All 13 previously wrong sides remain wrong on each machine. The original failures include nonfinite inputs and incorrect reported call counts.
- **Competing minima.** In [30,000 oblique two-well fits](score_replay.py), 20,872 of 21,702 new sides on macOS and 20,874 of 21,703 on Linux are wrong. On each machine, double precision is right on **481** cases that the retry accepts incorrectly. On macOS, the first case has an upper crossing near 1.000 instead of 1.978.
- **Recovering an earlier branch.** A [trace of the failed conditional fits](witness/README.md) shows that the rounded scan has already visited the better well in 356 of those 481 cases on macOS and 358 on Linux. Reusing these coordinates and adding probes when the local curvature softens detects 450 of 481 bad endpoints on each platform. A separate third-well test still fools the same check in 301 of 349 cases.
- **Identical observations.** [A smooth extra well](../hidden/README.md) produces the same sampled values as the Gaussian control. The retry returns 1.14145831 in both, after 20 calls for the side. The hidden-well solution is 1.49051096. Its rise at the reported coordinate is just 0.31238 Up. The default double scan misses this well too.
- **Budgets.** The 1,200 Gaussian budget tests add 1,071 valid sides on both machines with no new overrun or count discrepancy. A [separate probe](audit_counts.sh) isolates existing undercounts. On macOS the Poisson width at seed 668 uses 108 calls and reports 85. A bounded two-bin contour uses 119 and reports 111. Counting the failed crossing and the additional border calls separately restores the totals without changing the coordinates. The unchanged underlying failures still send 36 nonfinite input vectors on macOS and 72 on Linux in the likelihood scans.

## Replay outside the checkout

Use a local ROOT clone containing the pinned revision, a C++17 compiler, CMake and Python development headers. The paired runs used Apple Clang 21 on macOS arm64 and GCC 16.2.1 on Linux x86-64, a Release standalone archive and `-O2` probes. Run the following in the repository root. The scratch directory can be removed after comparison.

```sh
export ROOT_REPO="$HOME/code/oss/root"
q=patches/root/profile-precision
d="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/scaled-path"
uv venv --python 3.14 "$d-env"
export PYTHON="$d-env/bin/python"
uv pip install --python "$PYTHON" numpy==2.5.5 scipy==1.18.1 iminuit==2.34.0
EXACT=1 bash "$q/scaled-path/run.sh" "$d"
bash "$q/scaled-path/verify.sh" "$d"
bash "$q/scaled-path/contours/run.sh" "$d"
cat "$d"/scores/{pairs,independent,strict-score,cxx-score,counters}.txt
```

The installed 2.34.0 package is only a release control for `precision_checks.py`. The pinned standalone module runs the paired numerical experiments. `COUNT=100` gives a shorter likelihood pass. Run the full 2,000 seeds before the default five-seed contour cross-check. The scores use no external data.

For a separate check through the actual Python bindings use a fresh output directory and a local iminuit clone containing the pinned commit. [The builder](../build.sh) compiles each variant into a separate package directory. The checked variants include the one-coordinate retry.

```sh
b="$d-bindings"
bash "$q/build.sh" "$ROOT_REPO" "$HOME/code/oss/iminuit" "$b" \
    base scaled-path scaled-checked scaled-checked-refit
for precision in float double; do
    "$b/env/bin/python" -B "$q/traces.py" "$b" scaled-path scaled-checked scaled-checked-refit \
        --precision "$precision"
done
bash "$q/replay.sh" "$b" base scaled-checked scaled-checked-refit
for mode in scaled-checked scaled-checked-refit; do
    for first in 0 100 1000; do
        "$b/env/bin/python" -B "$q/check_levels.py" --base "$b/base-$first.json" "$b/$mode-$first.json"
    done
done
```
