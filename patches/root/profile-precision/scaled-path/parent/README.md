# Which minimum is the interval relative to?

On the three original single-precision likelihoods, changing the initial fit **before** computing errors recovers every eligible MINOS interval and every eight-point contour. The largest error in a signed displacement is 2.85% across two platforms and two blocks of seeds. Changing the fitted minimum is a substantive decision. The trial costs about twice as many evaluations as current ROOT, creates a new result from a local model and HESSE, and [misses a narrow dip](#a-small-failure). **Keep this as a research comparison.**

The [previous experiment](../README.md) recovered accurate endpoint positions. The difference between an endpoint and the fitted value could still be wrong. For example, an endpoint at 1.00 and a center at 0.05 imply a reported error of 0.95. A correct center at zero would give 1.00. Moving the contour target alone leaves the displaced center in the MINOS result.

[Three new likelihood families](../shapes/README.md) include a failure with a **unique** minimum. Fifteen Bernoulli observations suffice. Independent scalar profiling and a higher-precision solve agree.

[A native restart](../native/README.md) can return every eligible interval on the original models with fewer calls. Its Poisson covariance is substantially less accurate.

## Paired check

ROOT `5a24534344`, 2,000 Gaussian, 2,000 exponential decay and 2,000 binned Poisson fits per row, unchanged float32 objectives and declared precision `1e-7`. The three models have two, three and four free parameters. Seeds 0–1,999 were used while developing the method. Seeds 2,000–3,999 were run afterwards without tuning it. The latter test new draws from the same models. Each cell compares unmodified ROOT with the complete trial in the standalone Python extension.

| Platform and seeds | Initial fits valid, both | Complete intervals | Complete contours | Observed FCN calls |
|---|---:|---:|---:|---:|
| macOS arm64, first | 5,998 | 9,905 → 17,992 | 2,072 → 5,998 | 2,248,216 → 4,453,112 |
| Linux x86-64, first | 5,999 | 9,915 → 17,996 | 2,073 → 5,999 | 2,246,528 → 4,452,556 |
| macOS arm64, second | 6,000 | 9,907 → 18,000 | 2,070 → 6,000 | 2,248,974 → 4,460,396 |
| Linux x86-64, second | 5,999 | 9,903 → 17,996 | 2,076 → 5,999 | 2,249,006 → 4,460,583 |

The missing initial fits are Poisson. Their calls count. Their four possible intervals per fit are excluded from the eligible set. Every eligible trial interval has two valid sides. There are no lost sides or contours. Across both blocks, **12,000 default-precision records per platform match the unmodified run**, including signed zeros, invalid outcomes, contour order and counters. The [check](default.py) compares serializations of all common output fields. The new operation declined every default-precision fit. This checks the extension, not a released wrapper.

[Independent profiles](independent.py) use the [model equations and separate minimizations](../audit_profiles.py). The first column below compares each signed displacement with the matching double MINOS displacement, each computed around its own center. The second uses independently solved crossings and an independent center. The coordinate error divides the endpoint difference by the absolute reference displacement. The last two columns measure the relative error in the actual objective rise after profiling all remaining parameters.

| Worst relative error | Signed vs double | Signed vs independent | Coordinate | MINOS rise | Contour rise |
|---|---:|---:|---:|---:|---:|
| macOS, first | 2.386% | 2.025% | 0.377% | 0.749% | 0.669% |
| Linux, first | 1.678% | 1.697% | 0.363% | 0.723% | 0.709% |
| macOS, second | 1.808% | 2.033% | 0.364% | 0.728% | 0.865% |
| Linux, second | 2.846% | 2.704% | 0.377% | 0.751% | 0.861% |

All vertices bracket a 68% radial crossing within 3% on their ray from the independent minimum. Each contour advances in one direction through one full turn. These checks cover eight reported points per contour. Interpolation accuracy between points and statistical coverage are separate questions.

## What makes a difference

The [optional parent operation](parent.hxx) follows the initial MIGRAD and its invalid-fit retry. It requires a valid result, an accurate positive-definite covariance without a forced correction, one to eight free coordinates, a numerical gradient, positive `Up` and declared precision between `1e-8` and `1e-4`. Estimated numerical noise must be at most `0.003 Up`.

The [local quadratic model](model.py) uses central differences along the covariance factor at 0.29 and 0.58. Combining both slopes cancels the leading step-size bias. Mixed differences supply cross terms. Check the suggested Newton step against the bounds and sample again at the candidate. The estimated residual with its noise allowance must be smaller than the shift and below 2.5% of a marginal uncertainty. The calibrated variant adds repeated calls, sets initial internal HESSE steps from the covariance, checks central mixed derivatives and requires covariance agreement and a small HESSE EDM. The added parent work has a hard cap of 240 FCN calls per fit including unsuccessful attempts. MINOS and contour budgets remain separate.

An adopted fit has a new center, value, covariance and EDM. The experiment constructs a `FunctionMinimum` from the local model and HESSE. This records acceptance by the experimental rule. It does **not** establish fresh MIGRAD convergence. [Scaled continuation](../README.md) then follows conditional minima. [Checked contours](../contours/README.md) recheck inherited vertices, conditional minima and missing points at the current target.

Paired macOS / Linux results on the first block follow. Errors count **all** valid sides that differ by more than 3% from double MINOS. The extra calls cover only the initial refinement.

| Initial operation with scaled continuation | Sides over 3% | Complete contours | Extra parent calls |
|---|---:|---:|---:|
| Original | 922 / 916 | 2,312 / 2,310 | 0 / 0 |
| MIGRAD restart, tolerance 0.001 | 922 / 916 | 2,312 / 2,310 | 245,250 / 244,779 |
| MIGRAD restart, tolerance 0.0001 | 922 / 916 | 2,312 / 2,310 | 223,926 / 223,054 |
| SIMPLEX | 398 / 387 | 2,643 / 2,631 | 731,303 / 732,076 |
| Local model followed by MIGRAD | 36 / 36 | 2,918 / 2,918 | 457,003 / 454,533 |
| Local model and HESSE | 17 / 12 | 2,882 / 2,876 | 346,087 / 345,243 |
| Central mixed differences | 2 / 1 | 2,880 / 2,880 | 463,591 / 462,207 |
| Calibrated HESSE | 0 / 0 | 2,880 / 2,884 | 518,975 / 517,447 |
| Original with checked contours | 922 / 916 | 5,996 / 5,998 | 0 / 0 |
| Calibrated HESSE with checked contours | 0 / 0 | 5,998 / 5,999 | 518,975 / 517,447 |

Calibrating the parent alone loses 38 / 33 previously complete contours. Including the contour check fixes those losses. A further local refit of the contour target changes neither the totals nor the call counts. In the first block, 8,875 / 8,793 paired sides move farther from their double reference while remaining inside the 3% criterion. Passing a threshold does not mean uniform improvement.

## Other quantities to check

- [Independent gradient and curvature calculations](score_covariance.py) give better local EDM and generalized covariance eigenvalue errors for every adopted center. On the first block the trial adopts 5,021 / 4,995 fits. **16 / 4 Poisson covariances** still have relative eigenvalue errors above 3% despite the accurate flag. On the second block, 9 / 13 of 5,020 / 5,001 adopted fits exceed this threshold.
- [Seven quadratic controls](controls.py) each have 100 starts. Both platforms adopt 63 rounded, 66 deterministically perturbed and 78 strongly correlated cases. Each selected center improves. The check declines the time-varying noise, near-bound, active-bound and large-offset families. Reducing the cap to 39 calls declines all 700. No cap violations, lost sides or lost complete contours occurred. Repetition can expose noise but cannot prove determinism.
- Count actual calls. On the first block the trial makes 15 contour calls with nonfinite input on Linux for Gaussian seed 1021. The final vertices still pass. On the second block both platforms have 36 nonfinite MINOS inputs and an observed MINOS total 23 above the reported total. The same issue occurs in the unmodified run. These outcomes must remain visible alongside the successful endpoint checks.

## A small failure

[This two-parameter example](hidden_center.py) needs no data. At seed 4, round the following objective to float32, using `Up = 1` and `c = 0.15430561055723677`.

```text
4096 + y² + x² + c x³/(1+x²) - 0.012 exp(-(x-0.075)²/(2×0.009²))
```

The true minimum lies within one width of the narrow dip. Outside three widths the negative contribution is bounded by 0.000134 in magnitude and the rest, after removing the constant, is nonnegative. Between one and three widths, `x ≥ 0.048` and the variable part is greater than −0.00498. At 0.075 it is below −0.0063. Within one width the profile is strictly convex, so a scalar derivative solve locates the global minimum. Bracket the crossings separately.

The true center is 0.0739778. The adopted fit gives −0.00176224, covariance status 3 and two valid x sides. The coordinates miss by only 0.295% and 0.335% of the true displacements. The reported signed errors miss by **6.52% and 8.88%** on both machines. A finite set of local checks can overlook small structure between samples. See also the [separate test of competing nuisance minima](../witness/README.md).

## Replay

Run the [full standalone setup, likelihoods and contours](../README.md#replay-outside-the-checkout) with the default 2,000 seeds, then run these commands from the repository root in the same shell.

```sh
bash "$q/scaled-path/parent/run.sh" "$d"
bash "$q/scaled-path/parent/verify.sh" "$d"
"$PYTHON" -B "$q/scaled-path/parent/summary.py" "$d"
```

[The first script](run.sh) builds the extension in the scratch directory and writes the paired variants, controls and counterexample. [The second](verify.sh) runs the new seeds, independent checks and double controls. [The summary](summary.py) stops if a 3% test, completeness requirement or topology check fails. The explicitly recorded nonfinite inputs and count discrepancies are separate diagnostics.
