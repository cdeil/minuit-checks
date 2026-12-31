# MINOS recovery from a failed MIGRAD point

The gradient retry repairs the single-precision Gaussian and Poisson likelihoods and preserves previously valid MINOS sides in the analytic grids. It still returns inaccurate endpoints with the valid flag. The attached patches are research candidates.

## Change and rationale

[The failed-point retry](failed-point-retry.patch) keeps the ordinary inner MIGRAD as the first pass. When that pass fails its EDM test, it can still have moved to a better nuisance basin. Retry from its finite external coordinates using a copy of the pre-fit state for curvature and errors. The retry keeps the declared FCN precision and the original inner EDM tolerance. A separate [crossing bracket](bracket-crossing.patch) checks the conditional FCN at the predicted crossing and at two nearby coordinates before accepting a recovered result.

The legacy numerical gradient picks a central step using a target proportional to `sqrt(epsilon) * (abs(F) + Up)`. At a large offset that target can span a large part of the profiled function. For a coordinate with curvature `g2`, take `L = sqrt(2*Up/abs(g2))` as its local scale and `noise = epsilon*(abs(F) + Up)` as the assumed absolute FCN rounding scale. The leading relative errors for a central derivative scale as `(h/L)^2` and `noise*L/(Up*h)`. Balancing their powers gives `h/L = cbrt(noise/Up)`. The retry uses the smaller of the ordinary target and `2*Up*(h/L)^2`. These estimates assume a smooth local objective and representative curvature.

In the original two-well example, the baseline float pass at `x=1.00766` finds the positive nuisance well and reports `F=4096.309082` with `EDM=0.00958008`, above its valid limit of 0.001. Restarting at the original seed with smaller steps discards this discovery and reports 0.999882 as the upper crossing. Starting from the failed point gives 2.120942 against the exact 2.121320.

## Likelihoods

ROOT `5a24534344` on macOS arm64, Apple Clang 21.0.0, Release. The final two patches were built together and linked to freshly compiled iminuit bindings. The [likelihood profiler](../likelihoods.py) used seeds 0–99, Python 3.14, NumPy 2.5.5 and SciPy 1.18.1. Each valid MINOS interval has both ends marked valid. Contour counts are complete eight-point contours. Endpoint discrepancies are absolute coordinate differences divided by the corresponding double MINOS error magnitude. Contour discrepancies are conditional FCN level errors in units of the requested contour level.

| Model | Valid intervals, baseline → candidate | Complete contours, baseline → candidate | Largest candidate endpoint difference | Largest candidate contour discrepancy |
| --- | ---: | ---: | ---: | ---: |
| Gaussian | 100/200 → 200/200 | 3 → 100 | 0.122% | 0.188% |
| Exponential decay | 300/300 → 300/300 | 100 → 100 | 0.007% | 0.127% |
| Poisson | 98/396 → 391/396 | 0 → 99 | 0.624% | 0.655% |

The largest discrepancies in interval widths were 0.114%, 0.006%, and 0.612%, respectively. Measuring each signed MINOS error from its own fitted center gives larger maxima of 4.571%, 1.011%, and 11.427%. The high-precision reference and single-precision fit have different centers.

The preliminary cubic-only variant, used for every profile minimization, reached 200/200 Gaussian and 380/396 Poisson intervals and completed 100 and 99 contours. It returned the wrong shoulder and two-well endpoints. It also lost 101 previously accurate MINOS sides in the correlated grid. A five-point Richardson estimate restored 383 Poisson intervals but still failed those analytic examples and lost 73 previously accurate sides. The derivative-free SIMPLEX retry with FCN spread tolerance of 0.001 Up restored 104 Gaussian and 112 Poisson intervals. This preliminary SIMPLEX prototype also had an accounting error on an unsuccessful retry.

## Analytic stress grids

The two patches preserved all previously valid MINOS sides on the four grids. The default-precision outputs matched the baseline byte-for-byte on all 179,112 configurations across the four grids, including call counts.

| Grid | Valid fitted minima | Valid sides, baseline → candidate | Newly valid sides >3% off analytic profile at fitted minimum |
| --- | ---: | ---: | ---: |
| Correlated | 3,882 | 7,222 → 7,467 | 1 |
| Shoulder | 73,101 | 100,718 → 138,075 | 99 |
| Bounded wells | 43,680 | 44,779 → 85,696 | 19,443 |
| Rotated or unbounded wells | 26,362 | 22,456 → 51,757 | 17,151 |

The shoulder has 1,540 newly valid sides more than 3% off the exact endpoint where double agrees within 3%. The difference between the true minimum and the fitted minimum explains many of these discrepancies. The bounded wells have 734 such sides and the rotated or unbounded wells have 246.

The correlated grid gained 746 complete contours with zero losses. The candidate reports 372 complete contours with a point more than 3% of Up off target, compared with 224 on the baseline. Of these, 150 are newly inaccurate complete contours. Starting the contour extrema with fine steps had lost 18 previously accurate contours in a preliminary experiment. Using the coarse-first retry for those fits preserves all previously complete contours in this grid.

Function evaluations increased from 492,545 to 548,464 for the correlated MINOS scans and from 1,829,289 to 2,552,140 for the contours. Five MINOS call count mismatches also occur on the baseline. Contour count mismatches went from 795 to 1,019. The eight-call Gaussian budget probe now returns invalid with the call-limit flag, and reports all ten evaluations it performed. A derivative batch can still take the observed number past the budget.

## Compact failures

[The existing independent examples](../independent/counterexamples.cxx) give a false-valid shoulder at 1.108748 with the retry alone, for an exact end of 1. The bracket rejects it. The original two-well example gives a valid upper end of 2.120942 with both patches, within 0.018% of the exact 2.121320.

[The remote-well reproducer](remote-well.cxx) has no parameter limits and starts exactly at its global minimum. Write `u = y - x/(2*(1+x*x))` and `s = 0.5 + u/(1+u*u)`. The objective above its minimum is a mixture `(1-s)*x*x + s*(0.1+x*x/8)` plus `(u*u-1)^2*(1+1.25*u+(1.25*u)^2)/8`. The weight `s` lies in [0, 1] and the penalty is nonnegative. At `u=-1` or `u=1` the penalty vanishes and one branch has unit weight. The exact conditional profile is therefore `min(x*x, 0.1+x*x/8)`.

The double baseline finds the upper crossing at 2.683281538. Float baseline rejects the side after 19 reported and observed evaluations. Both patches together report a valid float crossing at 1.000000161 after 48 reported and observed evaluations. Its checked local cost is 1.000000324 Up and the exact profile is 0.225000040 Up. A local bracket bounds the crossing of the nuisance basin visited by the fit. It gives no bound on a lower nuisance well.

## Reproduction

Apply [the retry](failed-point-retry.patch) and [the bracket](bracket-crossing.patch) in that order to a standalone Minuit2 archive at `5a24534344`. Build baseline and candidate from separate scratch source trees. For an archive at `$S/src` with libraries at `$S/build/lib`, compile the compact probe with the command below. Run the same command with each archive.

```bash
cmake -S "$S/src/math/minuit2" -B "$S/build" -DCMAKE_BUILD_TYPE=Release
cmake --build "$S/build" --parallel 3
c++ -std=c++17 -O3 -DNDEBUG -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
    -I"$S/src/math/minuit2/inc" -I"$S/src/math/mathcore/inc" -I"$S/src/core/foundation/inc" \
    "$PROBES/alternative/remote-well.cxx" "$S/build/lib/libMinuit2.a" \
    "$S/build/lib/libMinuit2Math.a" -o "$S/remote-well"
"$S/remote-well" double
"$S/remote-well" float
```

Set `PROBES` to the absolute path of `patches/root/profile-precision`. Compile [the oblique-well grid](../oblique-wells.cxx) with the same command and run baseline with `1` and `0`, then candidate with `1`. Pass the resulting float baseline, float candidate and double baseline files to [the scorer](score-wells.py), in that order. The other grids and scoring commands are in the [independent checks](../independent/results.md#reproduce).

The combined patch passed 30 standalone Release unit tests, 30 Debug unit tests with assertions and AddressSanitizer, and 14 Release CTests. The compact profile probes also ran under Debug with AddressSanitizer. These runs cover macOS arm64. Linux and RooFit were outside this experiment.
