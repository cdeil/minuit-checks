# Can another MIGRAD fit repair the center?

**Yes on the three likelihoods, with a large covariance problem.** A second MIGRAD with smaller numerical derivative steps and a wider final HESSE recovered every eligible MINOS interval and eight-point contour on two sets of draws. The signed errors all came within 3% of independent crossings. On the Poisson example, about 72% of its covariances exceeded 3% error despite covariance status 3. Keep this as a comparison with [the local model and calibrated HESSE](../parent/README.md).

## Paired results

[ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344), 2,000 Gaussian, 2,000 decay and 2,000 Poisson fits per row. The second block uses seeds 2,000–3,999. All objectives are evaluated in float32 with declared precision `1e-7`. Both methods start with ordinary MIGRAD and the same retry for an invalid fit. Each uses [scaled conditional minimizations](../README.md) and [checked contour vertices](../contours/README.md) after the change to the center. All counts include failed attempts.

| Platform and seeds | Valid fits and complete contours | Complete intervals | FCN calls before profiles | All FCN calls | Poisson covariances off by >3% |
|---|---:|---:|---:|---:|---:|
| macOS arm64, first | 5,998 | 17,992 | 1,040,431 | 4,196,315 | 1,445 / 1,998 |
| macOS arm64, second | 6,000 | 18,000 | 1,044,898 | 4,202,349 | 1,446 / 2,000 |
| Linux x86-64, first | 5,999 | 17,996 | 1,040,017 | 4,195,580 | 1,437 / 1,999 |
| Linux x86-64, second | 5,999 | 17,996 | 1,042,293 | 4,199,732 | 1,421 / 1,999 |

The selected variant is `restart-hessewide`. No change to initial validity and no lost valid sides or complete contours relative to unmodified ROOT. **All 12,000 default-precision records per platform match**, including counters and invalid results. The float32 trial had no nonfinite callback coordinates or discrepancies between observed and reported counts in these four rows. A failed initial fit never contributes successful profiles.

| Largest relative error | Signed vs double | Signed vs independent | Contour rise | Covariance eigenvalue |
|---|---:|---:|---:|---:|
| macOS, first | 2.682% | 2.678% | 0.524% | 31.95% |
| macOS, second | 2.932% | 2.900% | 0.564% | 39.18% |
| Linux, first | 2.205% | 2.265% | 0.893% | 35.20% |
| Linux, second | 2.364% | 1.961% | 0.556% | 21.16% |

The [checks](score.py) compare signed displacements around the corresponding fitted centers, independently estimated absolute endpoints and the profiled rise at each endpoint and vertex. The largest absolute endpoint error divided by the reference width is below 0.38%. Every contour made a full turn in the expected direction. The [covariance check](../parent/score_covariance.py) measures generalized eigenvalues against analytic curvature at the returned point. All Gaussian and decay covariances passed. The larger [calibrated model](../parent/README.md) has much better Poisson covariance on its adopted fits, at a higher overall FCN cost.

## Changes tried

The [instrumentation](configure.py) builds a separate C++ extension. Only the initial search or restart gets the new derivative, HESSE and line-search settings. The unmodified minimizer remains available to the conditional fits.

- Replace the large numerical gradient step by 0.2 local diagonal error units. Retain the limits on changes from the previous step. Compare line-search progress at one sixteenth of the declared relative precision. On a rounded plateau try the native Newton step up to twice per pass, allowing an increase of one estimated rounding unit. Accept only if the EDM falls by a factor of at least four and the absolute projected slope at least halves. Skip the covariance update on such a step.
- For a restart, require a valid initial result with accurate unforced covariance, at most eight coordinates, no supplied gradient, declared precision in `[1e-8,1e-4]` and estimated FCN noise at most `0.003 Up`. Decline a bound within half a marginal error, absolute correlation at least 0.98 or disagreement among seven repeat evaluations. A rejected proposal leaves the original fit in place.
- Recheck covariance with central mixed differences and a target change of `max(80 × estimated noise, 0.08 Up)`. Preserve the restart gradient. An independent `FunctionMinimum` for this last HESSE matters. Copies share state. Modifying a copy can change the original proposal and make the measured increase in its counter appear to be zero. Keep the approved MIGRAD result if HESSE fails.

A two-point first pass alone gained two valid parents **and lost two** on the first Mac block. A four-point variant with plateau handling returned all 18,000 intervals on the first Mac block with no signed misses, then missed four independent signed widths on the second block. A restart without the wider HESSE missed 4,059 covariances across all three models on the first Mac block. Aggregate validity is an inadequate comparison.

## Small controls

In seven [quadratic families](../parent/controls.py) of 100 fits each, the selected restart lost no valid fits or complete contours on either system. It also inherited 50 signed errors above 3% at limits, strong correlation or large offsets. On one sample with deterministic noise it moved farther from the known solution. Changing the first fit using smaller derivative steps and a finer line-search comparison (`native-resolved`) lost 15 valid parent fits and 21 complete contours on each platform.

The [narrow-dip example](hidden.py) is stronger. In all 64 trials the restart gave a valid x interval and **both** signed errors missed the exact target by over 3%. The worst miss decreased from 12.89% to 10.70%. A second local search can stay in the same basin.

## Reproduce

Finish the [parent replay](../parent/README.md#replay) on both seed blocks. From the repository root in the same shell run

```sh
bash "$q/scaled-path/native/run.sh" "$d"
bash "$q/scaled-path/native/verify.sh" "$d"
"$PYTHON" -B "$q/scaled-path/native/summary.py" "$d"
```

[Run](run.sh) screens ten native settings on the first block and eight on the second. Its quick check brackets the reference widths. [Verify](verify.sh) repeats default-precision records and solves independent roots for the selected setting. [Summary](summary.py) requires agreement between the two accuracy classifications. It pairs losses with unmodified ROOT for both blocks. The individual score files additionally compare coverage with earlier experiments, using `none-checked` on the first block and `model-calibrated-checked` on the second. The experiment is for these all-free likelihoods and control problems. The code assumes that every coordinate indexes a row of the covariance matrix.
