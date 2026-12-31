# Warped two-parameter contours

This probe checks the two-free-parameter restart in [`contour-2d`](../contour-2d.patch) on smooth, unbounded surfaces. All have a unique exact minimum of zero. For each function, write

```text
v = y
u = (x - centerline(v)) / scale(v)
FCN(x,y) = u² + v²
scale(v) = exp(spread × tanh((v - center) / width))
```

The centerline is a linear term plus a Gaussian bump times `v`, a shifted hyperbolic tangent, or a Lorentzian bump times `v²`. Because the scale is positive, the map has a smooth inverse and each positive level is one simple closed curve. Its exact level-`Up` parameterization is `v = sqrt(Up) × sin(t)` and `x = centerline(v) + scale(v) × sqrt(Up) × cos(t)`. A fixed-coordinate slice can still have multiple stationary points.

The deterministic sample varies the warp, start and confidence level across all three optimizer strategies and requests 8, 16 or 24 points. It uses each successful MIGRAD fit whose covariance is available and whose objective excess is below `10⁻⁴ Up`. It evaluates the signed error `FCN / Up − 1` at each returned point. A complete contour with accurate levels has the requested point count and absolute errors at most 1%. MINOS validity and objective calls are recorded independently of point-count and level checks.

## Results

32,667 of 32,768 initial fits qualified with standalone Release libraries for ROOT `5a24534344` on macOS arm64. The final column is a scratch build of the patch with `migrad.State() = second.UserState()` removed. An overlay compiled with the assignment reproduced the first 8,192 records of the installed patch byte-for-byte before that experiment.

| Measure | Baseline | Patch | Preserve next start |
| --- | ---: | ---: | ---: |
| Complete contours | 25,811 | 26,282 | 26,281 |
| Complete contours within 1% at every point | 18,961 | 20,505 | 20,509 |
| Points returned | 446,114 | 449,924 | 449,908 |
| Points more than 1% above target | 4,628 | 1,649 | 1,649 |
| Points more than 1% below target | 5,306 | 5,356 | 5,349 |
| Objective calls | 7,334,385 | 7,383,020 | 7,377,448 |
| Call count mismatches | 25 | 25 | 25 |

The same comparison on Linux x86-64 gives identical totals for qualified fits, complete contours and complete contours within 1% in each column. It uses 7,332,520, 7,381,339 and 7,375,744 objective calls, with 25 count mismatches in each column. Cases 24732, 29916, 6208 and 20415 show the same changes to the quoted accuracy on both machines. The table and per-case calls below are for macOS.

The patch gains 530 complete contours and loses 59. Each loss starts with a baseline worst error above 10%. All returned coordinates and levels were finite. The same 25 call count mismatches occurred on failed MINOS results in all three builds.

| Case | Baseline | Patch | Preserve next start |
| --- | --- | --- | --- |
| 24732 | 8/8, worst +10.31%, 184 calls | 8/8, worst −85.23%, 199 calls | 8/8, worst 0.0213% in magnitude, 193 calls |
| 29916 | 8/8, worst +23.31%, 153 calls | 8/8, worst −93.39%, 173 calls | 8/8, worst 0.000064% in magnitude, 165 calls |
| 6208 | 24/24, worst +1.43%, 272 calls | 24/24, worst +2.53%, 286 calls | Same points and calls as patch |
| 31353 | 24/24, worst +11.27%, 446 calls | 8/24 within 0.030%, 384 calls | Same points and calls as patch |
| 5831 | 5/24, worst +1.96%, 375 calls | Same five points, 406 calls | Same points and calls as patch |
| 20415 | 0/16, 113 calls | 16/16 within 0.035%, 191 calls | 0/16, 126 calls |

In cases 24732 and 29916, the lower-x restart recovers an accurate seed. Carrying its state to the upper-x fit changes that fit's basin and returns a point far below the contour level. Both MINOS results still report valid. Case 24732 uses upper `x ≈ 1.23996` in all three builds, while sampling the known curve gives its true upper extent `x ≈ 2.55069`. In case 29916 these values are `1.12557` and `2.32487`. Preserving the original warm start recovers the level at the reported coordinate. The global upper extents require a different profile result.

In cases 6208 and 31353 the upper restart moves the seed to the correct branch close to the true extremum. Later interpolation increases the worst error in case 6208 and reduces the number of points in 31353. Preserving the next start has no effect on those upper-seed changes. In case 20415 the carried state allows the otherwise invalid upper fit to converge near the exact upper extent and produce an accurate complete contour. These checks cover level and point count. They provide no guarantee of angular coverage or global profile extrema in the full sample.

## Reproduce

From this directory, pass the standalone build layout with pristine ROOT source under `base/` and the two sets of Minuit2 headers and archives under `bin/{base,contour-2d}/{inc,lib}`. The probe uses C++17 and Python 3. The commands accept any explicit scratch directory.

```sh
bash run.sh "$builds" "$scratch" 32768
python3 score.py "$scratch/warped-base.tsv" "$scratch/warped-contour-2d.tsv" "$scratch/warped-keep.tsv" \
    --cases 24732 29916 6208 31353 5831 20415
"$scratch/warped-contour-2d" 32768 24732 3
```

The executable's arguments are count, optional case ID and optional Minuit2 print level. Use print level 3 for the four seed fits. The script builds the preservation experiment from the same translation unit, removes the one assignment and links the resulting object ahead of the same archives. The scorer compares all three reports.
