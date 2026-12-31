# Recovering an incomplete contour after the MINOS scans

A valid MINOS error along each axis is only the first step. The contour code refits the remaining coordinates at each extreme, then inserts points between neighboring vertices. Single precision can derail either calculation. [Continuing the nuisance fit](contour.hxx) at these two stages recovers almost every contour on the three likelihoods. Promoting a partial contour without checking its existing vertices can turn an obvious failure into a wrong answer.

[Replay from pinned ROOT and iminuit](../README.md#replay-outside-the-checkout) · [Contour implementation](contour.hxx) · [Integration with MnContours](prepare.py) · [Vertex and callback checks](score.py) · [Two-well control](wells.py)

## How the variants differ

The control here is [the MINOS continuation](../README.md). It recovers many individual errors but no Poisson contours. In the first 100 macOS Gaussian fits, 81 contours then fail in the conditional MIGRAD refit at the upper x endpoint. Of 99 Poisson fits with a valid minimum, 98 fail at an axial refit and one fails at the initial MINOS scan. With axial correction alone the 98 reach insertion. Of those, 86 stop with four vertices, 11 with five and one with six.

For a new fixed coordinate, predict the nuisance coordinates using the cross-covariance with the fixed coordinates and the inverse of their covariance. Search in directions obtained from the conditional covariance. For insertion, interpolate between neighbors first. Reuse earlier fitted points along a normal to the chord. Measure the profile at and on both sides of the proposed crossing.

| Variant | Treatment after an ordinary failure |
|---|---|
| `chord-fast` | Repair axial refits and allow intervention after the first failed insertion once recovery has begun. |
| `prefer` | After the first repair, use the continuation first on remaining refits with free nuisance parameters. |
| `checked` | Also re-profile inherited vertices before returning a repaired complete contour. Preserve the partial result when verification fails. |
| `checked-refit` | Also try a complete set of rays in covariance coordinates. Permit a local center improvement of at most 2% of contour Up and use the new target. |

The last row changes the quantity estimated. The recorded parent still refers to the original fit. Axial MINOS metadata can be invalid even for a complete ray contour. Reusing the result in a public API would require a decision about that discrepancy.

## Paired eight-point contours

The [replay](replay.py) fixes the first two parameters and requests eight vertices at 68% probability. The target rise is `−2 log(0.32)` times the original Up. Seeds 0–1,999 in each likelihood give 5,998 eligible fits on macOS and 5,999 on Linux. Counts below cover contour calls only, including the MINOS work performed inside the contour calculation. Each row uses the same fitted parents.

| Variant | macOS complete | macOS FCN | Linux complete | Linux FCN |
|---|---:|---:|---:|---:|
| Unchanged ROOT | 2,072 | 789,148 | 2,073 | 789,928 |
| MINOS continuation | 2,312 | 1,631,863 | 2,310 | 1,630,129 |
| `chord-fast` | 5,996 | 2,299,696 | 5,998 | 2,298,440 |
| `prefer` | 5,996 | 2,011,445 | 5,998 | 2,009,667 |
| `checked` | 5,996 | 2,029,017 | 5,998 | 2,026,900 |
| `checked-refit` | 5,998 | 2,029,792 | 5,999 | 2,027,261 |

The two checked variants complete all Gaussian and exponential contours. With the original target, Poisson reaches 1,996 of 1,998 on macOS and 1,998 of 1,999 on Linux. On macOS, Poisson seeds 24 and 243 have measurable improvements at the parent, so the fixed-target procedure declines them. With local recentering, they cost 430 and 524 calls. Their largest independently measured vertex errors are 0.0736% and 0.3112% of contour Up.

Against the MINOS-only control, `checked-refit` adds 29,488 vertices on macOS and 29,512 on Linux. All pass a 3% profile-level check and a separate radial bracket. The worst new Poisson errors are 0.9351% and 1.1070%. The largest Gaussian errors among the new vertices are 0.4438% and 0.4535%. A second [signed-deviance least-squares calculation](crosscheck.py) on five selected Poisson seeds agrees with the Newton calculation within 2.2 × 10⁻¹⁴ Up on both systems.

[Building actual iminuit variants](../README.md#replay-outside-the-checkout) reproduces the gains over unmodified ROOT. The fixed-target variant adds 3,924 and 3,925 complete contours. The locally recentered version adds 3,926 on each platform. Both preserve every previously complete contour, every previously valid MINOS side and all 6,000 default-precision records per platform. The recentered version adds 1,877,501 and 1,877,521 calls respectively across parent, MINOS and contour work.

## Why the checks matter

**An inherited vertex above the target.** On macOS Poisson seed 1771, `chord-fast` completes a contour whose inherited upper y vertex profiles to 1.0431 times the required rise. Its ordinary axial MIGRAD refit reported a valid minimum even higher, at 1.4416. Correcting earlier with `prefer` reduces the worst vertex error to 0.5800% while reducing calls from 773 to 574.

**An inherited vertex below the target.** The [smooth control](../../smooth/README.md) with key `1/64/90/150/1/1/1` has the exact contour `x² + y² = 1`. The original five-point partial contour includes a vertex at 0.2676 Up. Adding three more good vertices makes the result look complete. `checked` detects the bad point and retains the partial contour. A fresh radial construction succeeds using 1,551 calls, versus 1,096 for the original partial contour and 351 for the ordinary double calculation on macOS.

On the 960 smooth controls, `prefer` promotes one wrong contour on macOS and two on Linux. The worst error exceeds 73%. For `checked-refit`, completeness improves from 359 to 573 on macOS and from 360 to 574 on Linux. The largest error among the 214 new contours on each machine is 1.011%. Some complete baseline contours already have bad vertices. The algorithm preserves them.

**Existing undercounts.** On 128 float two-bin controls with and without gradients, the two checked variants improve completeness from 74 to 94. The largest new level error is below 0.88%. On macOS, `checked-refit` raises actual FCN calls from 16,854 to 19,179 with 904 gradient calls throughout. The original border helper can omit calls from the reported count. More contours now reach that helper. The number of records with mismatched counts rises from 58 to 80. The [separate accounting experiment](../audit_counts.sh) illustrates the cause.

**An unseen competing minimum.** [The compact two-well pair](wells.py) adds a nuisance coordinate to the Gaussian. Away from the extra well, the plain and modified functions return identical values. Both machines have 31 complete float contours out of 144 before correction and 144 after `checked`. All 113 newly recovered contours are accurate on the plain model. All 113 are wrong on its twin, with identical sampled points and values. The default double algorithm misses the remote well too. Reprofiling an inherited vertex cannot find a branch the fit never visits.

## Extra evaluations

The default additional allowance is bounded by the remaining budget and `100 + points × (32 + 12 n)`, where n is the original number of free parameters. [A separate test](budget.py) runs the first 100 seeds of each model at five smaller or equal caps. It checks every callback count and every failed or abandoned attempt. No additional call overruns its allowance, no completed contour is lost, and raising the cap from 25 to 75 recovers no extra contours.

| Cap | New complete on macOS | Extra FCN | New complete on Linux | Extra FCN |
|---:|---:|---:|---:|---:|
| 0 | 0 | 0 | 0 | 0 |
| 25 | 81 | 3,785 | 82 | 3,827 |
| 75 | 81 | 8,735 | 82 | 8,827 |
| 250 | 179 | 17,404 | 182 | 17,329 |
| 740 | 180 | 17,509 | 182 | 17,329 |

To inspect the individual stages after [the full replay](../README.md#replay-outside-the-checkout), use the same Python environment and scratch directory.

```sh
export MINUIT_RESEARCH="$PWD/$q"
export MINUIT_SCALED_PATH="$d"
cd "$d/contours"
MINUIT_CONTOUR_TRACE=1 MINUIT_CONTINUATION_MODE=scaled-stop MINUIT_CONTOUR_MODE=checked \
    ./smooth 1/64/90/150/1/1/1
MINUIT_CONTOUR_TRACE=1 MINUIT_CONTINUATION_MODE=scaled-stop MINUIT_CONTOUR_MODE=chord-fast \
    "$PYTHON" -B replay.py --kinds poisson --first 1771 --count 1 --precisions float
```
