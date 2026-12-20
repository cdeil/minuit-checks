# Check the first contour prediction

[Review patch](contours.patch) for [ROOT 13fa475](https://github.com/root-project/root/tree/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2). The Minuit2 tree also matches [b20684f](https://github.com/root-project/root/tree/b20684f4eb9675ce53cd568907f5441e289fed15/math/minuit2). This concerns the raw C++ vertices, before any Python interpolation.

## Is it worth the extra calls?

For a quick plot of a circle, the difference is small. A 1.55% error in the profiled cost increment means about 0.77% in radius here. The 1% criterion is an internal stopping test. It gives no general guarantee about contour accuracy or statistical coverage.

At [iminuit's default of 100 points](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/minuit.py#L2149-L2158), these are actual cost calls after MIGRAD, including refits of the third parameter. The error is the largest absolute deviation in the profiled cost increment as a fraction of the target.

| Profile | Worst error before → after | Calls before → after | Change |
|---|---:|---:|---:|
| Unit circle | 1.55% → below 10⁻¹²% | 1,340 → 1,628 | +21% |
| Narrow ellipse, ρ = 0.95 | 5.43% → 0.042% | 2,104 → 1,788 | −15% |
| Circle cut by [−0.8, 0.8]² | 0.566% → 0.566% | 1,328 → 2,032 | +53% |

The narrow ellipse makes the strongest case for the change. The clipped circle needs more work. It spends 704 extra calls with no improvement in the worst error. Keep this proposal under review, especially for costly likelihoods. The independent [Python interpolation fix](../../iminuit/contours/) costs no extra model evaluations.

## Why the circle misses

In the [three-parameter example](../../../checks/profiles/README.md), minimizing over z leaves a unit circle. The midpoint between neighbouring vertices of the 32-point circle has radius `r = cos(π/32)`. Its cost `r² ≈ 0.990393` already passes the 1% test. [MnFunctionCross](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnFunctionCross.cxx#L139-L145) accepts the midpoint's cost but returns the fractional radial correction `1/r − 1`. [MnContours](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnContours.cxx#L313-L365) multiplies that fraction by a normal scaled to the full contour widths. The new point can overshoot. All 24 misses at 64 points were unevaluated.

The patch changes two steps.

1. For a midpoint on an unclipped contour, project the radius from the fitted centre onto the unit chord normal **n**. The resulting direction is **n** times the signed distance from the centre to the chord. On a circle this gives the radial vector exactly. For a quadratic profile the two endpoints have equal cost, so the midpoint gradient is perpendicular to the chord. Removing the tangential component of the radius preserves the first-order cost change. Keep the existing scale for clipped contours, retries and nonpositive projections.
2. When the initial midpoint already passes, check a nonzero two-coordinate prediction using the existing second minimization. Return its displacement and state together if the score passes, otherwise keep the accepted midpoint. Skip refinement when the call budget is spent or a limit clamps the trial. Existing minimization failure and new-minimum checks still apply. The single-coordinate MINOS path keeps its original return.

Always returning the midpoint would pass the tolerance, but subdividing the chords would leave the 32-point polygon area unchanged. With this patch the circle area at 32, 64 and 128 points is 3.121445, 3.136548 and 3.140331.

## Replay

From minuit-checks run

```sh
patches/root/contours/run.sh /path/to/root
```

The clone must contain the pinned commit. The script uses Git, Bash, CMake, a C++17 compiler, Python 3, curl, tar and shasum. It archives the standalone sources, downloads and verifies GoogleTest 1.17.0, then runs the same test file and [probe](probe.cpp) against each build. Temporary files under `$MINUIT_CHECKS_DATA/tasks` (default `~/data/minuit-checks/tasks`) are removed on exit. Some stress cases deliberately lack a crossing, so ROOT can print diagnostics. To apply separately in a ROOT checkout, use `git apply --check /path/to/contours.patch` followed by `git apply /path/to/contours.patch`.

## Measurements

On macOS arm64 with Apple Clang 21, the two new GoogleTests fail on the base and all 13 tests in `testMinuit2.cxx` pass after the change. The table shows 64 requested points. A miss means the absolute error in the analytically profiled increment exceeds 0.01 × Up. The worst error is divided by Up. Calls count actual objective evaluations during contour construction, excluding the initial MIGRAD fit.

| Profile | Misses before → after | Worst error before → after | Calls before → after |
|---|---:|---:|---:|
| Circle with nuisance z | 24 → 0 | 0.01547 → 4.4e−16 | 1052 → 1052 |
| Circle without z | 24 → 0 | 0.01547 → 2.2e−16 | 160 → 160 |
| Shifted ellipse, scales 0.6 and 3, ρ = 0.6 | 0 → 0 | 0.00466 → 0.000445 | 1296 → 1184 |
| Scales 0.2 and 5, ρ = 0.9 | 22 → 0 | 0.01617 → 0.001135 | 1278 → 1214 |
| Circle, offset 10,000 and Up = 2.3 | 24 → 0 | 0.01547 → 6.9e−13 | 924 → 924 |
| Narrow ellipse, ρ = 0.95 | 22 → 0 | 0.05431 → 0.000421 | 1464 → 1212 |
| Circle in [−1.2, 1.2]² | 24 → 0 | 0.01547 → 2.8e−13 | 1128 → 1128 |
| Circle clipped to [−0.8, 0.8]² | 0 → 0 | 0.00566 → 0.00566 | 1008 → 1424 |
| Curved profile x² + (y − 0.5x²)² | 6 → 0 | 0.01895 → 0.00168 | 1288 → 1176 |

The separate two-parameter grid varies scales, correlations, curvature, box sizes and requested counts. Complete, feasible contours with every point within 1% rose from 326 to 636 of 672 unbounded cases and from 129 to 188 of 336 bounded cases. No previously passing case failed this criterion on this machine. The grid includes boxes with no solution.

## Would a smaller change work?

The [replay](run.sh) tests each change separately. The grid has 1,008 cases. A pass requires the requested number of points, every point inside its limits and every profiled cost within 1% of the target increment. The area columns use a separate unit circle with a nuisance parameter. Its exact area is π.

| Variant | Pass | Gained | Lost | Grid calls | Area at 64 | Area at 128 |
|---|---:|---:|---:|---:|---:|---:|
| ROOT C++ | 455 | — | — | 222,825 | 3.15542 | 3.14236 |
| Return the accepted midpoint | 795 | 345 | 5 | 215,608 | 3.12145 | 3.12145 |
| Verify the first prediction only | 802 | 347 | 0 | 236,757 | 3.12907 | 3.13947 |
| Change the normal length only | 785 | 331 | 1 | 200,149 | 3.13655 | 3.14033 |
| Both changes | **824** | **369** | **0** | 221,483 | 3.13655 | 3.14033 |

The five losses with the one-line midpoint change all had limits. Verifying the prediction alone preserved all previous passes on macOS arm64. Adding the geometry change raised the pass count by 22 and saved 15,274 calls across this grid. The same combined patch also applied to [ROOT #24753 at c6a3d0a](https://github.com/root-project/root/commit/c6a3d0a48c3f404e0210a5c2acbd8b008cd20b13). Both new tests failed there before the patch, all 15 passed afterwards and the grid again went from 455 to 824 passes.

## Limits of this proposal

- More samples can cost more. The 128-point profiled circle used 1,564 → 2,076 calls. The clipped 64-point case also shows an existing accounting discrepancy. `ContoursError::NFcn()` reports 688 → 1,104, below the actual counts above.
- The [later secant](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnFunctionCross.cxx#L262-L276) and parabolic exits can still return untested predictions. For example, 42 of 64 shifted-ellipse vertices had no sampled coordinate pair within 1e−10 in normalized units. They all passed the analytic score check.
- Some strongly curved profiles remain incomplete. The clipped circle returns 126 of 128 vertices on both builds. In [−0.25, 0.25]² the target is unreachable and both return four boundary points. A separate change would need to distinguish truncation from a valid level crossing.
