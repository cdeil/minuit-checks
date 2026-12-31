# Centered finite differences for failed MINOS profile fits

Both patches are research trials. Centering the derivative step restores many single-precision profiles and can return valid endpoints from the wrong nuisance well. A two-point crossing check rejects the compact shoulder case and still accepts the wrong well.

The [centered-steps patch](centered-steps.patch) runs the ordinary conditional MIGRAD first. After a finite above-EDM failure with a declared precision above the default, it retries from the failed fit's nuisance coordinates using the pre-fit curvature. The retry computes the numerical gradient step target from `abs(F - F_failed) + Up` and floors it at the estimated FCN roundoff, `epsilon * (abs(F) + Up)`. The objective, function values in the result, line-search roundoff, EDM test, and HESSE use the original scale and precision. This is equivalent to taking the offset out of the scale heuristic for this one derivative computation. It cannot remove rounding already present in the user's FCN.

Variants that also used centered machine-limit and HESSE thresholds gave identical results on the 300 likelihoods. Centering the EDM threshold alone gave 100/200 Gaussian and 318/396 Poisson intervals and no complete Poisson contours. Centering all three thresholds at the parent minimum gave 393/396 Poisson intervals and required 56,087 evaluations for the fits and MINOS.

The optional [local bracket](local-bracket.patch) profiles two points displaced by ±2% near a recovered crossing. It requires opposite signs resolved above the estimated FCN roundoff and local EDM. The measured diagonal nuisance curvatures must be positive and within a factor two across the two points. This verifies consistency around the visited local basin.

## Likelihoods

Measured with ROOT `5a24534344` on macOS arm64, Apple Clang 21.0.0, Release, Python 3.14 and NumPy 2.5.5. Each model uses seeds 0–99. Each valid interval has two valid MINOS sides. The iminuit FCN adapter counts the actual evaluations.

| Model | Baseline / centered / bracket intervals | Baseline / centered / bracket complete eight-point contours | Fit and MINOS evaluations | Contour evaluations |
| --- | ---: | ---: | ---: | ---: |
| Gaussian | 100 / 200 / 200 of 200 | 3 / 100 / 100 | 11,264 / 12,659 / 13,972 | 4,707 / 13,521 / 14,600 |
| Exponential decay | 300 / 300 / 300 of 300 | 100 / 100 / 100 | 19,465 / 19,465 / 19,465 | 28,917 / 28,917 / 28,917 |
| Poisson | 98 / 389 / 376 of 396 | 0 / 99 / 99 | 42,053 / 55,859 / 68,820 | 5,772 / 91,208 / 112,333 |

All previously valid likelihood intervals stayed valid. Both trials' largest discrepancies in absolute endpoints were 0.122% of the double MINOS error for Gaussian, 0.007% for exponential decay, and 0.624% for Poisson. The largest completed-contour level discrepancies were 0.188%, 0.127%, and 0.655% of the target level, respectively. Relative errors in signed MINOS errors from the fits' own centers reached 4.571%, 1.011%, and 11.427%. The fitted centers differ between single and double precision. [Likelihood definitions and scoring](../likelihoods.py)

The 6.42 release reference gave 199/200 Gaussian and 379/396 Poisson intervals with 83 and 97 complete contours. Its Poisson fits and MINOS used 57,375 evaluations and its contours used 65,539. On held-out seeds it gave 384/400 Poisson intervals and 93 complete contours.

On held-out seeds 100–199 the baseline, centered steps, and bracket gave 100, 200, and 200 valid Gaussian intervals out of 200 and 97, 393, and 384 valid Poisson intervals out of 400. Each build gave 300/300 decay intervals. All baseline intervals stayed valid. Poisson fit and MINOS evaluations were 42,379, 56,653, and 69,881. Completed Poisson contours were 0, 100, and 100. Actual contour evaluations were 5,897, 92,940, and 114,575. The largest held-out Poisson endpoint discrepancy was 0.117% of the corresponding double MINOS error for either trial.

## Independent binding replay

Rebuilding both variants with the [shared build script](../build.sh) reproduced the macOS numbers. For 200 datasets per model, the centered and bracket variants kept the 2,163 previously valid sides and 206 complete contours exactly and added 1,414 and 1,391 sides. Both added 393 contours. On Linux x86-64, GCC 16.2, the corresponding benchmarks kept all 2,165 previously valid sides and 206 complete contours. Centering added 1,418 sides and the bracket added 1,395, with 394 new contours each. Poisson complete intervals at seeds 0–99 were 95, 393 and 382 of 400 for baseline, centered and bracket. Seeds 100–199 gave 94, 390 and 378. Both variants completed all 200 Linux Poisson contours. All 600 records per platform at default precision matched the baseline. This agreement on likelihoods does not remove the failures in analytic profiles below.

## Analytic profiles and evaluation budgets

| Grid | Baseline / centered / bracket valid sides | Centered / bracket added valid sides >3% off analytic profile at the fitted minimum |
| --- | ---: | ---: |
| Correlated | 7,222 / 7,470 / 7,432 | 2 / 2 |
| Shoulder | 100,718 / 142,251 / 136,323 | 2,466 / 81 |
| Bounded wells | 44,779 / 85,680 / 84,982 | 19,556 / 18,998 |
| Oblique wells | 22,456 / 51,819 / 51,536 | 17,264 / 17,095 |

Of the added oblique-well sides outside 3%, 264 with centered steps and 220 with the bracket have a double-precision baseline within 3%. Neither trial lost a previously valid MINOS side on any grid. Centered steps matched the default-precision baseline output byte-for-byte on all 179,112 grid cases. On the correlated grid the trials produced 2,638 and 2,534 complete contours, compared with 1,891 on the baseline. The bracket lost one baseline contour with a point already more than 3% off target. Centered steps and the bracket added 160 and 128 complete contours with a point more than 3% off target.

On the correlated grid, actual MINOS evaluations rose from 492,545 to 533,760 and 544,570. Actual contour evaluations rose from 1,829,289 to 2,462,862 and 2,484,927. Actual shoulder-grid MINOS evaluations rose from 8,346,192 to 12,652,900 and 13,650,130. The compact Gaussian budget sweep recorded 24, 36 and 60 cases that exceeded the given budget, out of 1,200 per build. All oversized cases were invalid, and reported and counted evaluations agreed on all 1,200 cases per build. Budgets can be exceeded by a finite-difference batch. [Grid and compact probes](../independent/results.md#reproduce) · [Evaluation counter](../call-budget.cxx)

| Candidate on compact example | Baseline | Centered steps | With bracket | Exact upper endpoint |
| --- | ---: | ---: | ---: | ---: |
| Gaussian | Invalid, 4 calls | 1.141601, 7 calls | 1.141601, 15 calls | 1.141598 |
| Shoulder | Invalid, 13 calls | 1.108748, 78 calls | Invalid, 94 calls | 1 |
| Bounded wells | Invalid, 16 calls | 2.120942, 65 calls | 2.120942, 77 calls | 2.121320 |
| Remote well | Invalid, 19 calls | 1.000000, 41 calls | 1.000000, 53 calls | 2.683282 |

In the remote-well case the true conditional level at the reported crossing is 0.225 Up. The occupied well has conditional cost `x²` and nuisance curvature `1.3625 - 0.4375*x²`. It satisfies the bracket with curvatures about 0.942 and 0.907 at the two checked positions. The lower well gives cost `0.1 + x²/8` and sets the exact crossing. The double baseline finds it at 2.683282 with 54 evaluations. [Remote-well reproducer](../alternative/remote-well.cxx)

## Reproduce

Run from the notes checkout with `ROOT` and `IMINUIT` pointing to their source repositories and `S` a new scratch directory.

```bash
P="$PWD/patches/root/profile-precision/local-scaling"
bash "$P/likelihoods.sh" "$ROOT" "$IMINUIT" "$S/likelihoods"
LOCAL_BRACKET=1 bash "$P/likelihoods.sh" "$ROOT" "$IMINUIT" "$S/bracket"
```

The embedded Gaussian test fails when linked to the baseline library at the MINOS validity assertion. The centered trial passed 31 Release gtests, 31 Debug gtests with assertions and AddressSanitizer, and 14 Release CTests.

```bash
bash "$P/../../validation-1231/prepare.sh" "$ROOT" "$S/standalone"
(
    cd "$S/standalone"
    JOBS=2 bash "$P/../../validation-1231/check.sh" base
    cp "$P/centered-steps.patch" patches/
    JOBS=2 bash "$P/../../validation-1231/check.sh" centered-steps
)
```

For the compact and grid probes, build against `bin/base/lib` and `bin/centered-steps/lib` in the standalone scratch directory. The base headers in `base` suffice for both builds because the trial adds no public fields. The [compact and grid commands](../independent/results.md#reproduce) and [oblique-well scorer](../alternative/results.md#reproduction) show the invocations. Linux and RooFit were outside this experiment.
