# Rust · changing units can erase a covariance

[Source](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/user_transformation.rs#L339-L346) · [Independent fix and test](covariance.patch) · [ROOT comparison](../../root/two-sided/band.md)

## Review the covariance fix on its own

Take x = 2s in [0, 4s] and an unbounded y. The midpoint has angle u = 0 and dx/du = 2s. Feed in a covariance with diagonal (s², 4) and cross term 0.2s. Converting to the angle divides each x factor by 2s. The unit s should cancel.

| s | Expected variance of u / covariance with y | Current Rust | Proposed |
|---|---:|---:|---:|
| 1 | 0.25 / 0.1 | 0.25 / 0.1 | 0.25 / 0.1 |
| 10⁻¹² | 0.25 / 0.1 | 0 / 0 | 0.25 / 0.1 |

The current zero check compares |dx/du| with a fixed threshold of about 6 × 10⁻⁸. A perfectly ordinary midpoint in small units looks singular. For a two-sided bound, test |cos u| instead. Keep the sign of the inverse on the descending branch and the existing zero fallback for a singular angle or unrepresentable reciprocal. The choice of tolerance right at the turn deserves separate study.

The regression fails before the patch and passes after. This is a public covariance conversion helper. MIGRAD does not call it internally. One-sided limits are unchanged.

## A valid fit at the wrong point

On Rust 0.7.1, minimize **z² + (y − 2z)²** with **z = x − 1.5**. The minimum is zero at (1.5, 0). Start at (1.5, 1) with steps of 0.1. Only the upper limit changes.

| x range | First x evaluated | Returned (x, y) | Recomputed cost | Marked valid |
|---|---:|---|---:|---|
| [0, 4] | 1.5 | (1.50076, 0.00124) | 0.00000066 | Yes |
| [0, 10¹⁴] | 95,367,401 | (0, −3) | 2.25 | Yes |

This is an extreme range. It illustrates how a fit can stop at a bound even when moving inward would help. The [grid](fitgrid.rs) includes this case. Select the row starting with `0 2 100000000000000 1 1.5 1 1.5` in the original results. The covariance conversion change is independent.

## Keep the angle and search experiments separate

[angle.patch](angle.patch) uses the nearer endpoint for the outer 1% of the interval. This number controls the **formula**, not the distance moved. Valid interior inputs retain their position. Exact bounds still get the usual angle offset. [search.patch](search.patch) then restores a separate starting rule for MIGRAD and SIMPLEX. At x = 1.5 in [0, 10⁹] the first numerical MIGRAD call goes from 953.674 to 1.5 with conversion alone, then back to 953.674 with the search rule.

[1,920 fits](fitgrid.rs) mirror the [ROOT wide-interval grid](../../root/hesse/fitgrid.cpp). Fit z² with an optional (y − 2z)² term, where z measures distance from the target in units of σ. Test both orientations, widths from 4 to 10¹⁶ and both gradient modes. A pass requires a valid result, feasible x and excess cost ≤ 0.01 allowing 10⁻⁸ roundoff. An accepted miss is a valid result that fails this test.

| Cumulative changes | Pass | Gained / lost vs original | Accepted misses | Reported calls |
|---|---:|---:|---:|---:|
| Original | 1,280 | 0 / 0 | 10 | 208,586 |
| + angle | 1,644 | 387 / 23 | 81 | 115,706 |
| + search | 1,675 | 400 / 5 | 20 | 204,450 |
| + covariance | 1,675 | 400 / 5 | 20 | 204,450 |

macOS arm64 and Linux x86-64 gave these same totals. On each, every output row was identical before and after the covariance fix. The five losses with search were newly invalid fits. All 20 accepted misses occurred at widths 10¹⁴ and 10¹⁶. **Hold both search experiments** until we can separate an apparent stop at the bound from a real minimum. The usual reference cases alone would miss this change.

## Reproduce

From minuit-checks with Cargo and a clone containing [bf6f368](https://github.com/machine-made/minuit2-rs/tree/bf6f3680fa36c62ff5e6a6198c731d9e69324828). [run.sh](run.sh) uses a temporary archive, compares rows and runs the library tests. Give it a second argument to keep the rows.

```sh
rs="$HOME/code/oss/minuit2-rs"
patches/minuit2-rs/limits/run.sh "$rs"
checks/parity/run.sh patches/minuit2-rs/limits/{angle,search,covariance}.patch
```

All 81 library tests passed with the three changes. All 15 reference comparisons passed against each of ROOT 6.40.02 and 6.42. The covariance patch alone passed 342 tests with all features on macOS and 336 without defaults on Linux, one ignored in each run.
