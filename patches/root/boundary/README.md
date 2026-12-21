# Check the direction before stopping at a limit

[Replay a failed fit and the proposed check](https://christophdeil.com/minuit-checks/transforms/turn.html) · [ROOT draft](https://github.com/root-project/root/commit/69784e8243adead44187addc5d2a9c233203d022) · [Comparison with other solvers](../../../checks/maps/)

## A small example

Fit **(x − 1.5)² / 0.02** on [−3, 3]. Start at −2.5 with a step of 0.6. The answer is 1.5 ± 0.1 for a cost increase of 0.5. Subtracting 800 from the cost changes the size of numerical derivative probes. The transformed model has a local maximum at u = π/2, where x = 3 sin u = 3. Here the search stops very close to that maximum.

| ROOT C++ draft, macOS | x | Reported error | Calls | Marked valid |
|---|---:|---:|---:|:---:|
| Original cost | 1.49972 | 0.09997 | 29 | yes |
| Subtract 800 | 3.00000 | 1.37909 | 27 | yes |
| Subtract 800 and check inwards | 1.50001 | 0.09998 | 47 | yes |

At call 18 the internal slope is nearly zero. At call 23 the search can test x = 2.994. A step of just 0.006 reduces the cost by 0.8982. This directly disproves the apparent convergence. The [status and seed proposals](../edm/) address a different case. They cannot catch this small **positive** EDM.

## Two independent proposals

**[Count the last line search](calls.patch) · submitted as [ROOT #24780](https://github.com/root-project/root/pull/24780) on 2026-12-21.** For x² + 100000 with x ≥ 0, start 0, step 0.001 and strategy 0, the draft reports 13 calls when the model counted 24. [When a search finds no improvement](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/VariableMetricBuilder.cxx#L276-L290), the compact final state can lose the latest count [during restoration](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/VariableMetricBuilder.cxx#L343-L349). Keep the accepted point and current count together. No extra evaluations.

**[Check for an improving move](inward.patch) · experimental.** At a low EDM after a line search, look for a parameter close to a limit. Skip a measured nonnegative diagonal curvature and a slope clearly pointing outwards. Test 1% of the starting step inwards, capped at 1% of the interval. Keep the local branch and use ROOT's existing conversion and function counter. Recompute the gradient if the cost drops by more than the stopping tolerance.

The distance cutoff is the smaller of 1% and √Eps2, in units of the capped starting step. The actual converted step must be between half and twice the requested move. These choices need review. A finite probe can skip a narrow basin or cross a small barrier. Noisy costs and poor starting errors need more study. This covers one convergence path. A probe cannot certify a minimum.

## Results

[Follow-up with more seeds](strategy.md) · The wider check lost 33 / 36 previously good fits. A separate physical check can find a better point without changing the search.

[100,000 coupled fits](sweep.cpp) per seed. The first parameter is fixed. The second has a lower, upper or two-sided bound. The third is free. The exact constrained optimum is known. Starts include zero, targets include inside, outside and exactly on the limit. Test strategies 0 to 2 with numerical or analytic derivatives. Half the costs start at zero. Pass if the result is valid with excess cost in [−10⁻⁷, 0.01]. The second seed was reserved for checking the proposal.

| Seed 24710 | Pass Mac / Linux | Accepted miss Mac / Linux | Wrong call count Mac / Linux |
|---|---:|---:|---:|
| Draft | 96,802 / 96,765 | 757 / 760 | 1,980 / 1,988 |
| Count only | 96,802 / 96,765 | 757 / 760 | 0 / 0 |
| + inward check | 96,806 / 96,772 | 754 / 755 | 0 / 0 |
| + [status and recovery](../edm/) | 97,284 / 97,255 | 299 / 298 | 0 / 0 |

- The inward check added 567 and 667 evaluations across 100,000 fits. No earlier passes were lost on either seed or machine. No out-of-domain objective calls occurred. Across both seeds the count patch corrected 3,971 Mac and 4,022 Linux reports.
- Combining all four changes lost one previous pass on the Mac at draw 7127, target type 2, strategy 2. The fit became invalid. High strategy runs an initial HESSE after the line search, so the seed retry can intervene before that other recovery. Keep the changes separable.
- On the [small Gaussian grid](../edm/) the combined result was 2,263/2,268 on Mac and 2,264/2,268 on Linux. Zero and one accepted misses respectively.
- On the [544 ordinary starts](../../../checks/maps/) with analytic gradients, the draft went from 542 to 544 passes on Mac, Linux and WebAssembly. With numerical gradients the same check gained two passes on each. On the Mac the separate 128 long searches still had one rejection with analytic gradients.

The two new regressions failed on the draft on Mac. All fifteen proposed Minuit2 patches applied together on the parent passed 27 GoogleTests, 14 CTests and four covariance cases on both platforms. On Linux, loading that combined Minuit2 library with the [stronger RooFit test](../edm/roofit.patch) passed 41 statistics and 100 gradient cases. The four changes here and in the seed study passed 904 iminuit tests on Mac with 14 skipped. Full ROOT CI and Intel Mac remain untested.

## Reproduce

Use the published PR revision in a ROOT clone. The [driver](run.sh) uses temporary archives, CMake, C++17 and Python 3.10+. Pass an optional output directory for raw rows. The Wasm command needs an active Emscripten environment and Node. It runs the 1,344-case driver only.

```sh
root="$HOME/code/oss/root"
patches/root/boundary/run.sh "$root"
WASM=1 patches/root/boundary/run.sh "$root"
patches/root/boundary/trace.sh "$root" > /tmp/turn.json
```

[trace.sh](trace.sh) logs each internal angle before conversion. [trace.cpp](trace.cpp) verifies x = 3 sin u, the actual number of calls and solver status in each recorded run. The website uses the [macOS recording](../../../docs/transforms/turn.json) and draws only the curves in JavaScript. The demos include trial points that the line search rejected.
