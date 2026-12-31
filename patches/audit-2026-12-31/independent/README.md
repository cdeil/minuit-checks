# Cross-checks of EDM, curvature, profiles and callback counts

**The numerical and accounting changes have different evidence.** The seed EDM, goal field, covariance precondition for MINOS and call counters can be reviewed separately. Hold the scalar curvature and contour retry experiments. A second set of objectives exposed regressions missed by the first grid. Keep the distinction between an invalid status and an inaccurate result.

Each comparison instruments the FCN and uses known minima, analytical derivatives or known contour levels. The original probes used Release builds on macOS arm64 with Apple Clang 21. The paired checks below ran on macOS and Linux x86-64 on ROOT `5a24534344`. Use the [catalog](../../root/validation-1231/catalog.tsv) for exact cumulative diffs, including superseded alternatives. Each linked patch in this table applies directly to the reference.

| Change | Cross-check on each system unless specified |
|---|---|
| [Preserve seed EDM](../../root/edm/seed-edm.patch) | Four finite all-fixed functions retain validity with zero EDM. NaN and both infinities are invalid. The [RooFit offset job](../../root/edm/README.md) passes on both. |
| [Expose the goal](../../root/edm-goal/edm-goal-info.patch) | The initial and rescaled goal in 1,500 fits agrees to 2.22 × 10⁻¹⁶ relative error. Reclassification from the numerical HESSE EDM would reject good solutions. [Decision and larger replay](../../root/edm-goal/README.md) |
| [Count HESSE calls from entry](../budgets/hesse-call-budget.patch) | In 120 exact quadratics the number with correct covariance and a successful status rises from 54 to 90 with a minimum and from 47 to 69 with its independently saved input state. Calling on the state after the first HESSE gives 45 to 69. No good result lost. Later batches can still overrun. |
| [Fixed parameter value](fixed-limit-value.patch) | Eight disagreements between the original FCN value and reevaluation at the reported parameters become zero in 18 tests. A separate path that installs a bound after fixing can still leave an out-of-range value. |
| [Covariance guard in MINOS](minos-covariance.patch) | Twenty-two nuisance fits after SIMPLEX avoid 1,232 calls containing 2,816 nonfinite coordinates. The 12 one-variable intervals and their counts stay identical. |
| [Count the NaN exit](nan-edm-calls.patch) | Six count mismatches in nine trials become zero. All these fits still fail. |
| [Count parameter scans](parameter-scan-calls.patch) | Fifteen mismatches become zero, totaling 113 FCN calls without a change to the scan results. |
| [Count border crossings](contour-border-calls.patch) | In 6,000 contours, count discrepancies drop from 2,719 to 40 on macOS and from 2,728 to 45 on Linux. Also include the NaN exit fix and both end at zero. No changed coordinates or actual calls. |
| [2D restart](contour-2d.patch) | Accurate contours in 6,000 go from 2,889 to 3,091 and from 2,888 to 3,090, with no losses. A separate [32,768-case experiment](contour-check/README.md) finds changed basins and partial contours. Hold. |
| [Matrix shift](shift-status.patch) | A diagonal repair should report forced positive definiteness. Preserving `Dcovar` prevents the losses in the first version's double-well comparison. Full-precision logs detect changes to the status at MINOS endpoints. |

## Full-precision comparisons

For each of 252,000 runs, the [comparison](../../root/validation-1231/precise.py) keeps the two MINOS errors separate from call counts and endpoint states. The [level check](../../root/validation-1231/profile_levels.py) independently profiles the offset-free objective at lost, recovered and changed endpoints and vertices. These tests use all coefficients printed in hexadecimal. They compare builds on the same machine.

| Build | macOS arm64 | Linux x86-64 |
|---|---|---|
| [Strict EDM guard](../../root/edm/edm-status.patch) | Three sides lost including one formerly complete interval, nine complete contours lost | No lost side, nine complete contours lost |
| [Reseed from diagonal curvature](../../root/edm/edm-reseed.patch) | No lost side or contour. Two valid sides and three complete contours move | No lost side or contour. Six complete contours move |
| [Shift status](shift-status.patch) | 498 changed MINOS internal records | 477 changed MINOS internal records |

The largest independent level discrepancy among the lost sides is 0.000155 `Up` and among the 144 lost vertices across both machines it is below 0.000861 `Up`. In the reseeding run the worst revised side discrepancy is 0.0000123 `Up` and the worst revised vertex discrepancy is below 0.000861 `Up`. The matrix shift leaves both numerical errors, the flags and call counts unchanged in the MINOS comparison. Inspecting only six-digit endpoint summaries would miss its internal effects.

The 2D restart changes 558 complete contours on macOS and 567 on Linux. Before it, 491 and 492 of the corresponding vertices miss the 3% target. With it, five and zero still miss. The largest error in that subset drops from 0.984 to 0.0325 and from 0.985 to 0.00822 in units of the requested rise. Those gains coexist with the regressions on warped contours.

## Original macOS experiment and alternatives

The following details describe the first experiment. Independent follow-ups in the [scaling study](../../root/scaling/units/README.md), [message survey](../messages/README.md) and [warped contours](contour-check/README.md) qualify the conclusions.

| Topic | Independent result | Recommendation |
| --- | --- | --- |
| `positive-scalar` | On 6,000 scaled quadratic fits, 4,491 → 5,347 met both standardized accuracy criteria. On 6,000 standalone HESSE evaluations at the known solution, 4,587 → 5,894 met them. No losses in either sample, including at tighter thresholds of 1% and 0.1%. | Hold. Scaled quadratics miss losses on other convex models. |
| `posdef-cancellation` | 76 → 244 of 350 finite-input, indefinite matrix cases produce finite positive-definite output. The patch can promote an invented covariance to the accurate status. | Mark a replacement diagonal as forced positive definite before submitting. |
| `diagonal-shift` | Keeps all 244 finite positive-definite output matrices and flags the repair in all five analytical saddle HESSE cases. It changes numerical output in 50 of 18,000 adversarial MIGRAD fits and loses 4 good locations and 13 good covariance results. | Supersede with `shift-status`. |
| `shift-status` | Preserves the covariance update metric when a diagonal shift changes the matrix status. The direct matrix and saddle tests give the same corrections as `diagonal-shift`. The output matches the baseline exactly in 12,000 scalar fit and HESSE runs and 6,000 contours. Five of 18,000 adversarial MIGRAD fits change numerical output. Two gain good locations and covariance, and zero lose them. | Keep the revision. |
| `hesse-call-budget` | Accurate covariance without a budget failure rises from 54 → 90 of 120 explicit calls on a minimum and from 45 → 69 on the user state after the earlier call. No losses. Reported FCN increments match the instrumented counts in both overloads, and the scaled covariance agrees with the exact reference to 6.36 × 10⁻¹⁶. | Keep the relative-budget change. The existing limit test leaves later HESSE phases unchecked. |
| `hesse-edm-goal` | In 1,500 curved valleys, 36 valid results become invalid and three invalid results become valid after explicit HESSE. The exact local Hessian and EDM contradict some changes in both directions. | Keep status reclassification on hold. The result field can be evaluated independently. |
| `hesse-goal` | The revised guard keeps the constructed negative-EDM saddle invalid. The same 39 changes remain for ordinary MIGRAD followed by HESSE in the valley sweep. | Hold. |
| `edm-goal-info` | All previously available state-probe results are identical to the baseline. In all 1,500 MIGRAD runs the goal is recorded and then correctly rescaled after changing `Up`, within 2.22 × 10⁻¹⁶ relative error. | Keep the additive field. |
| `seed-edm` | Four finite all-fixed objectives with different offsets retain validity and report exact zero EDM. Infinite and NaN objective values are invalid. | Keep. Current `MnApplication::NumOfCalls()` still omits the all-fixed evaluation. |
| `edm-status` | The additional guard rejects negative and nonfinite EDM values and preserves validity for signed zero and positive finite EDM. In the 252,000-case follow-up it also loses nine accurate contours and one accurate MINOS interval after an inner fit inherits a poor covariance. | Hold the strict status change alone. |
| `edm-refit`, `edm-reset`, `edm-repeat` | All three one-retry designs recover the nine accurate contours and the accurate MINOS interval at default budgets. They still lose the reduced noisy interval with explicit per-side budgets 28, 32 and 40. | Prefer a seed-only retry for the measured defect. Keep the low-budget behavior visible to callers. |
| `contour-2d` | 2,889 → 3,091 complete and accurate contours in 6,000 cases. No baseline good contour is lost. Coordinates change in 310 cases. | Hold. The warped family includes large regressions. |
| `contour-border-calls` | Count mismatches decrease from 2,719 → 40 in the 6,000-contour sweep. Linking the existing `nan-edm-calls` object as well gives zero mismatches. Returned coordinates, point counts and actual calls are identical across these builds. | Keep. The single patch covers border-crossing counts. |
| `fit-diagnostics` | At warning level in 300 cases, messages about the analytical gradient and unimproved line search decrease from 133 and 49 to zero. All four call-limit warnings remain, including in the failed line-search cases. At debug level both sets of messages remain. Numerical output, validity and calls are identical in all 600 runs. | Split the messages. Keep the line-search warning until failures can be identified. |
| `fixed-limit-value` | Eight fits with a fixed, clamped parameter change from an FCN/result disagreement of 0.5625 to exact equality on reevaluation. Ten other cases agree in both builds. | Keep for `SetValue`. Setting a limit that excludes the current fixed value still leaves that value outside the new interval in both builds. |
| `minos-needs-covariance` | 12 correct one-parameter intervals after SIMPLEX become invalid when the covariance guard is unconditional. | Supersede with `minos-covariance`. |
| `minos-covariance` | All 12 one-free-parameter intervals and their evaluation counts match the baseline exactly. In the 22 valid SIMPLEX fits with nuisance parameters, both builds reject the interval and the revision eliminates 1,232 objective evaluations containing 2,816 nonfinite coordinate values. | Keep the revision. |
| `edm-reseed` | Restores all nine contours and the one MINOS interval using already available gradient and diagonal curvature information. It also recovers the reduced noisy interval for budgets 28, 32 and 40, where the full retries failed. | Prefer this recovery for the measured negative-seed cases. |
| `nan-edm-calls` | The six NaN-EDM exits that previously lost one evaluation report the exact count. All nine cases retain their EDM and invalid status. The contour sweep gives additional nested-MIGRAD coverage. | Keep. |
| `parameter-scan-calls` | The application counter matches independent counts in 15 consecutive scans and accumulates to 113. Ordinary, clipped, reversed and short scans leave identical results. | Keep. |

## Reference problems and remaining defects

### An inaccurate covariance can be labeled accurate

For the analytical FCN `10¹⁶(x⁴ − x²) + y²` at the origin, the analytical Hessian is diagonal with entries `−2 × 10¹⁶` and `2`. HESSE is at a saddle and there is no covariance that describes a local minimum. The baseline reports covariance status 2 and nonfinite errors. The cancellation patch returns status 3, EDM zero and finite errors of approximately 1.414 and 10⁻⁸. This path replaces a cancelled diagonal entry with one and then returns an ordinary positive-definite status after checking the rescaled matrix. The baseline already has an analogous status bug at 10⁹ and 10¹⁵, where adding the shift does not cancel. The patch extends it to larger curvatures. Both revised variants return the forced-positive-definite status after either kind of diagonal correction, including the two lower-curvature cases. `diagonal-shift` resets the covariance update metric to one on the new repair path. `shift-status` preserves it.

The direct matrix checks span entries from 0 to 10³⁰⁸ and permute the two coordinates. They include overflow stresses. The supported gain is recovery of a finite positive-definite matrix on 168 additional cases. The matrix's statistical accuracy cannot be inferred from that test.

### A matrix status repair can change the next MIGRAD iteration

The adversary starts 18,000 two-parameter quartic double-well fits near the saddle and varies units, additive offsets, limits and coupling. The reference has two exact equivalent minima. Numerical gradients, analytical gradients and analytical Hessians each run at three strategies. A good location requires a valid result, an objective excess below 0.02 `Up` and a standardized well coordinate within 0.02 of either minimum. A good covariance additionally requires status 3 and a maximum scaled matrix error below 0.02 against the analytic covariance at that well. Baseline gives 15,394 good locations and 9,919 good covariances. `shift-status` raises these counts to 15,396 and 9,921. The two recovered cases had nonfinite EDM on baseline. Their finished objective excesses on `shift-status` are 3.28 × 10⁻⁸ and 1.08 × 10⁻⁹ `Up`. Some pre-existing false convergences remain at extreme unit ratios.

### Profile retries after a negative seed EDM

All nine lost contours from the larger follow-up come from strictly convex quartic chains in three or four variables. Their nuisance profiles have unique solutions. The reference minimizes the quartic chain with the constant offset and deterministic evaluation noise removed. A coordinate Newton solve uses the analytical first and second derivatives. Baseline produced eight points per contour. The maximum absolute profile-level error by case lies between 3.20 × 10⁻⁶ and 3.38 × 10⁻⁴ `Up`. The two sides of the lost MINOS interval have level errors of 2.26 × 10⁻⁴ and 1.85 × 10⁻⁴ `Up`.

In all nine cases the second profile evaluation gets a negative seed EDM. The old seed-to-minimum constructor substitutes the FCN value for that EDM and the baseline crossing continues. The actual seed is close to the exact nuisance minimum. Its objective excess over the reference profile is 1.04 × 10⁻⁸ to 3.15 × 10⁻⁵ `Up`. The sign of the EDM nevertheless reflects a bad covariance estimate. The negative quadratic form has magnitude between 7.1% and 71.3% of the sum of absolute product terms, far above dot-product roundoff. Marking all small absolute negative values as converged would hide an indefinite estimate. The seed can be retried from the same constrained point with its inherited covariance removed and judged using the new fit's usual validity criteria.

The three measured retry variants restore all nine contours and the MINOS interval. Six contours are bitwise identical to baseline. The largest profile-level discrepancy remains 3.38 × 10⁻⁴ `Up`. The reduced exact contour takes 248 FCN evaluations on baseline and 267 with the retry. The reduced noisy MINOS and contour take 51 and 311 on baseline and 62 and 322 with the retry. All match the independent call counters. At explicit noisy MINOS budgets of 28 and 32, the retry is skipped and the usual failure lacks a call-limit flag. At 40, the retry runs and reports the upper-side call limit. At 48 the accurate interval is recovered. The reseeding variant retains the same nine recovered results and reduces the exact contour to 258 evaluations and the noisy MINOS and contour to 53 and 313. It also recovers the noisy interval at budgets 28, 32 and 40. At budgets 12, 20 and 24, it matches the baseline upper call-limit flag and calls. In the 18,000 double-well fits, the strict guard and reseeding produce identical records. They invalidate 74 baseline successes whose points are all at least 0.425 standardized units from either true well. No location or covariance that satisfied the reference criteria is lost.

### A HESSE budget can be exceeded after the diagonal checks

Explicit minimum and user-state HESSE calls use quadratic objectives in 1, 2, 3, 6 and 10 dimensions at strategies 0, 1 and 2, with budgets 0, 1, 5, 10, 24, 50, 100 and 200. Fourteen patched calls on a minimum and eight on a user state report accurate covariance after using more than the positive explicit budget. A strategy-2 HESSE call on a ten-dimensional minimum made 86 evaluations with a budget of 24. Gradient refinement and mixed derivatives run after the last budget check in the shared numerical HESSE implementation.

### A computed HESSE EDM can be less trustworthy than the prior status

The curved model is `f₀ + x² + (y − bx²)²` with exact minimum at the origin. The reference EDM is `gᵀ H⁻¹ g / 2` at the reported fit, evaluated from the exact derivatives in the probe. For the 36 flips to invalid, five findings still satisfy the EDM threshold with a positive-definite exact local Hessian. For example, case 709 has objective excess and exact local EDM of about 0.000879, below the threshold of 0.184. HESSE estimates 0.266 with a constant FCN offset of about 1.17 × 10⁸, and the branch flips the fit to invalid. Two of the three flips to valid occur at points with an indefinite exact Hessian. The FCN and the fitted point are identical across each comparison.

There is also a classification error that does not require finite-difference failure. For `x² + y² + 4xy + (x−y)⁴/64` at `(0.25, −0.25)`, start from a minimum already marked above the EDM limit and explicitly disable HESSE's positive-definite repair. Both builds estimate EDM −0.127081 and report `MnNotPosDef` for the inverse Hessian. With a recorded goal of 0.002, the original status experiment clears the EDM failure and returns a valid minimum. The revised `hesse-goal` rejects this case but still changes status on the inaccurate positive HESSE EDM estimates.

### Criteria for the larger comparisons

The scalar FCN is `offset + Up × (x/unit − center)²`. A fit counts as accurate if it reports valid, its location in the scaled coordinate is within 0.02 of the reference and the ratio of the covariance standard deviation to `unit` is within 0.02 of 1. The sweep includes numerical and analytical derivatives, one-sided and two-sided limits, all three strategies, and units between 10⁻²⁰ and 10²⁰. Standalone HESSE starts at the known solution. Positive subnormal Hessians are outside the tested change's preservation rule.

Each two-dimensional contour surface is obtained by rotating a known unit bowl in the coordinates `(u, v − h(u))`. The chosen functions `h` include sinusoids and quadratic, cubic and linear polynomials. Some fits use one or two box-constrained coordinates. The origin is always feasible. An accurate contour has at least the requested number of points, stays within the stated bounds to 10⁻¹², has every point within 0.02 `Up` of the exact target, and starts from a fit with objective excess below 0.001 `Up`. The contour fallback also loses zero such contours at target tolerances of 0.01 and 0.001 `Up`.

## Validation record coverage

The companion checker compares the lossless outer minimum records with the follow-up summary, requires every experiment shard and its expected row count, and verifies that the state and summary refer to the same fit. It distinguishes a changed covariance status from numerical changes. Fresh binaries for `base`, `shift-status` and `edm-status` reproduced both stored files byte-for-byte in the 12,000-fit exact, strategy-2 shard with offsets up to 10¹⁰.

In all 252,000 follow-ups, the `shift-status` summary rows match the baseline exactly, while 26 lossless outer records change covariance status from 1 to 2 with no other recorded changes. The lossless outer records and printed follow-up summaries agree exactly across the 252,000 cases for `minos-covariance`, `contour-border-calls`, `nan-edm-calls`, `positive-scalar` and `edm-goal-info`.

The summaries print MINOS endpoints to six significant digits, contour levels to four, and provide no contour coordinates or profile values when there are nuisance coordinates. A separate lossless replay of the 12,000-fit shard above captured the full contour coordinates, per-stage call counts, MINOS outputs and endpoint states, and post-HESSE state. With `shift-status`, 66 MINOS results changed only an endpoint state's covariance status (40 lower and 47 upper states, including overlaps). The numerical endpoints, contour coordinates, calls and post-HESSE fields captured in that shard agree exactly. The other five variants above match in every captured field of that shard. The same replay records one changed MINOS result from `edm-reseed` that remains valid and two contour differences confined to correctly counted evaluations.

## Reproduce

Use [these instructions](../../root/validation-1231/README.md) to prepare the standalone build layout with `base/` for the pristine source archive and `bin/VARIANT/{inc,lib}` for the headers and libraries. `MINUIT_CHECKS_BUILDS` can point to it, and `MINUIT_CHECKS_SCRATCH` can select an output directory. The script writes the executable and a whitespace-separated result file for each variant. Set both variables to absolute paths before running it. Run the following in this directory. The three early retry variants live in [variants](../variants/).

```sh
./run.sh quadratics base positive-scalar posdef-cancellation diagonal-shift shift-status
./run.sh migrad-curvature base diagonal-shift shift-status edm-status edm-reseed
./run.sh profile-edm base seed-edm edm-status edm-refit edm-reset edm-repeat edm-reseed
./run.sh contours base contour-2d contour-border-calls
./run.sh state base seed-edm edm-status hesse-edm-goal hesse-call-budget \
  minos-needs-covariance minos-covariance fixed-limit-value nan-edm-calls \
  parameter-scan-calls edm-goal-info hesse-goal
./run.sh diagnostics base fit-diagnostics
builds=${MINUIT_CHECKS_BUILDS:-"$HOME/data/minuit-checks/tasks/night-1231"}
python3 check-measure.py "$builds/measure" shift-status edm-status
python3 precise-followups.py base shift-status minos-covariance contour-border-calls \
  nan-edm-calls positive-scalar edm-goal-info edm-reseed
```

For the combined contour comparison, run [replay.sh](replay.sh) from the standalone build directory. It links the source of `VariableMetricBuilder.cxx` with the NaN exit change ahead of the border-crossing archives, repeats the state and contour runs above and applies the [scorer](score.py). The individual `contours-VARIANT` programs accept an optional case identifier and Minuit2 print level. Case 86 at debug level shows the NaN EDM exit behind one residual count mismatch. The `profile-edm-VARIANT` programs accept an optional explicit MINOS call budget. Run the following to reproduce the lower-budget range of the two reduced cases.

```sh
scratch=${MINUIT_CHECKS_SCRATCH:-"$HOME/data/minuit-checks/tasks/root-critic"}
for budget in 12 20 24 28 32 40 48; do
  for variant in base edm-status edm-refit edm-reset edm-repeat edm-reseed; do
    "$scratch/profile-edm-$variant" "$budget"
  done
done
```

This independent run covers standalone C++ release builds. The project validation records track each patch's regression test, full CTests, Debug and sanitizer builds, Linux x86-64, Minuit2 wrappers and RooFit. These checks do not cover arbitrary contour topologies, stochastic objectives, high parameter counts or other platforms.
