# What to contribute first · 31 December 2026

**Start with `seed-edm` in ROOT and `contour-rounding` in iminuit.** Both fix a reproducible problem without changing the optimization strategy. Follow with `minos-float32-test` before the dependency update and `poisson-deviance-fit` for large counts.

Branch links open the patch or its reproduction instructions. No upstream submission is implied by a branch name.

**Submitted:** `seed-edm` as [#24877](https://github.com/root-project/root/pull/24877), `fixed-limit-value` as [#24878](https://github.com/root-project/root/pull/24878), `matrix-move-storage` as [#24879](https://github.com/root-project/root/pull/24879).

**Status on 31 December, evening.** The first six (`seed-edm`, `fixed-limit-value`, `matrix-move-storage`, `contour-rounding`, `minos-float32-test`, `poisson-deviance-fit`) passed a [second review](patches/review-1231/README.md) and are prepared as pull requests for a last personal check. `poisson-deviance-fit` moved to `8a5ccb24` after the review found a jump for single-precision counts without Numba. `matrix-move-storage` is `df947011df` with the same tree and a corrected title. A second group is prepared in the same way: `call-counts` (the five call-count rows as five commits, because their tests conflict as separate pull requests), `minos-covariance`, `contour-sigma`, `copy-minuit` and `citation-doi`. `minos-retry` (the refit variant of the second MINOS discovery) is validated and prepared too. All other rows are local.

## ROOT · ready to submit individually

Each row is a single commit on `5a24534344`. Each added test failed on the reference on both platforms. Release and Debug with AddressSanitizer passed 31/31 unit tests each (32/32 for matrix storage) and standalone Release passed 14/14 CTests. With RooFit, the outcomes matched the reference test by test on macOS arm64 (720/721) and Linux x86-64 (724/725). HistFactory failed on both references. Linux address checks ran separately from leak checks. The matrix repair also passed with leaks enabled, and leak-enabled controls for the other rows used that repair.

The last column counts changed records in **252,000 runs per platform per patch**. No previously valid MIGRAD fit was lost. The three seed changes affect internal MINOS records. The NaN changes affect reported counts. A zero here can coexist with a failing focused test because the random grid misses some special cases.

| Branch | Commit | Effect or decision | Changed Mac / Linux |
|---|---|---|---:|
| [`seed-edm`](patches/root/edm/seed-edm.patch) | `b701e9e8c1` | Keep the seed EDM. With all parameters fixed, a cost of 125 should give EDM 0. Reject nonfinite seeds. | 3 / 0 |
| [`fixed-limit-value`](patches/audit-2026-12-31/independent/fixed-limit-value.patch) | `20ad28a2fd` | Pass the clamped fixed value to the model so it agrees with the reported parameter. | 0 / 0 |
| [`matrix-move-storage`](patches/audit-2026-12-31/matrix-move-storage.patch) | `962b7d2e9a` | Release the old storage on move assignment. The Linux leak check goes from 1,424 bytes in 100 allocations to zero. | 0 / 0 |
| [`all-fixed-calls`](patches/audit-2026-12-31/diagnostics/all-fixed-calls.patch) | `0419c5ef4b` | Count objective evaluations with no free parameters. | 0 / 0 |
| [`parameter-scan-calls`](patches/audit-2026-12-31/independent/parameter-scan-calls.patch) | `b096f53013` | Include the calls made by `MnScan::Scan`. | 0 / 0 |
| [`hesse-analytical-calls`](patches/audit-2026-12-31/diagnostics/hesse-analytical-calls.patch) | `33b1389c36` | Count function evaluations in HESSE with an analytical Hessian. | 0 / 0 |
| [`nan-edm-calls`](patches/audit-2026-12-31/independent/nan-edm-calls.patch) | `6497241d8a` | Retain the count of evaluations made before an undefined EDM. | 27 / 18 |
| [`contour-border-calls`](patches/audit-2026-12-31/independent/contour-border-calls.patch) | `792f8ab64f` | Count border searches. A bounded contour made 206 calls and reported 186. | 0 / 0 |
| [`minos-covariance`](patches/audit-2026-12-31/independent/minos-covariance.patch) | `6372bfe8d6` | Check for covariance before moving nuisance parameters. Retain the one-dimensional scan. | 0 / 0 |

[Failing test names and platform counts](patches/root/validation-1231/tests.tsv) · [Fit differences](patches/root/validation-1231/numerics.tsv) · [Independent checks](patches/audit-2026-12-31/independent/README.md) · [Rebuild](patches/root/validation-1231/README.md)

## iminuit · ready to submit individually

Each row starts from `27c13b6c`. The [branch test table](patches/iminuit/dec31/validation.md) gives the individual macOS suites and the separate Linux batch. The combined run including #1380 passed 1,144 tests on macOS and 1,145 on Linux. The stronger [Poisson branch](ports/cost-fits/README.md#regression-on-iminuit-develop) passed its own full suites (1,060 and 1,061) and 21 hooks. Use it in place of `poisson-deviance-scale`. The [gradient documentation](fit-cases/gradients/README.md) was checked separately.

| Branch | Commit | Effect or decision |
|---|---|---|
| [`contour-rounding`](patches/iminuit/dec31/contour-rounding.patch) | `82ae89f4` | Fix the 2.34.0 interpolation regression. Rounding exceptions fell from 56 to 0 in 2,000 bounded fits. Materially infeasible vertices still raise. |
| [`minos-float32-test`](patches/iminuit/dec31/minos-float32-test.patch) | `34853982` | Land before updating Minuit2. The regression passes on 6.42.00 and fails against the tested ROOT master on both platforms. |
| [`poisson-deviance-fit`](ports/cost-fits/README.md#regression-on-iminuit-develop) | `1fa3f258` | Recover a unit HESSE error where the original gave about 0.0000018. On each machine, 72 of 216 fits passed before and all 216 after. |
| [`unbinned-log-warning`](patches/iminuit/dec31/unbinned-log-warning.patch) | `fe4d739f` | Avoid a NumPy warning for unsupported PDF values in UnbinnedNLL. |
| [`contour-sigma`](patches/iminuit/dec31/contour-sigma.patch) | `0b175727` | Compute high-sigma contour levels without losing the upper tail at 8–9 sigma. |
| [`copy-minuit`](patches/iminuit/dec31/copy-minuit.patch) | `3fd4e8c3` | Give a shallow copy its own parameter views. |
| [`string-annotations`](patches/iminuit/dec31/string-annotations.patch) | `4c3d9c4d` | Preserve limits from string annotations. |
| [`strategy-gradient`](fit-cases/gradients/strategy-gradient.patch) | `0751e729` | Correct the strategy documentation for a supplied gradient. Include the zero-gradient example. |
| [`citation-doi`](patches/iminuit/dec31/citation-doi.patch) | `d4efd136` | Correct the citation metadata. The CFF schema check passed. |

## More iminuit changes

These independent cost patches have tests and individual suites. Review one numerical case at a time against the [cost audit](iminuit-audit.md). The combined Linux run does not establish a separate Linux suite for every branch.

| Branch | Commit | Effect or decision |
|---|---|---|
| [`asy-poisson-limit`](patches/iminuit/dec31/asy-poisson-limit.patch) | `27f02e68` | Stabilize the ASY likelihood near the Poisson limit |
| [`binned-empty-mask`](patches/iminuit/dec31/binned-empty-mask.patch) | `abbe88c1` | Handle an empty BinnedNLL selection |
| [`binned-mask-gradient`](patches/iminuit/dec31/binned-mask-gradient.patch) | `b3569810` | Avoid underflow in the masked BinnedNLL gradient |
| [`binned-parameterless-gradient`](patches/iminuit/dec31/binned-parameterless-gradient.patch) | `f10cf563` | Support gradients of binned likelihoods with no free arguments |
| [`constraint-scale`](patches/iminuit/dec31/constraint-scale.patch) | `b57cde4b` | Keep diagonal normal constraints stable across units |
| [`empty-cost-sum`](patches/iminuit/dec31/empty-cost-sum.patch) | `8bc077c4` | Represent an empty cost sum as a constant zero |
| [`mask-input-copy`](patches/iminuit/dec31/mask-input-copy.patch) | `5da51719` | Keep a cost mask independent of the input array |
| [`soft-l1-gradient-scale`](patches/iminuit/dec31/soft-l1-gradient-scale.patch) | `cb78486d` | Keep soft L1 gradients stable for very different scales |
| [`template-input-shape`](patches/iminuit/dec31/template-input-shape.patch) | `07afa2f2` | Validate the fields of weighted templates |
| [`template-weight-scale`](patches/iminuit/dec31/template-weight-scale.patch) | `971aaa08` | Keep weighted template gradients independent of the weight scale |
| [`template-zero-expectation`](patches/iminuit/dec31/template-zero-expectation.patch) | `f70c7112` | Reject template fits with observations and no positive prediction |
| [`unbinned-pdf-gradient`](patches/iminuit/dec31/unbinned-pdf-gradient.patch) | `ed52b979` | Differentiate the same PDF used by the unbinned cost |

### Dependent changes

| Branch | Commit | Effect or decision |
|---|---|---|
| [`contour-incomplete`](patches/iminuit/dec31/contour-incomplete.patch) | `8b400ce0` | Apply after contour-rounding. Decide on warnings and returning an open array for partial results. |
| [`constraint-dense-scale`](patches/iminuit/dec31/constraint-dense-scale.patch) | `983b2854` | Apply after constraint-scale. |
| [`multinomial-deviance-scale`](patches/iminuit/dec31/multinomial-deviance-scale.patch) | `bd1b6b7b` | Based on poisson-deviance-scale. Rebase onto the stronger fit test and rerun before filing. |
| [`cost-mixed-dtypes`](patches/iminuit/dec31/cost-mixed-dtypes.patch) | `60dcc90d` | Follows multinomial-deviance-scale. Recheck the combined dtype and Numba paths after rebasing. |

## ROOT · review separately

These have different evidence or require a decision about behavior. The [audit](patches/audit-2026-12-31/README.md) and [test records](patches/root/validation-1231/results.md) distinguish component checks from the standalone suite.

| Branch | Commit | Effect or decision | Changed Mac / Linux |
|---|---|---|---:|
| [`edm-goal-info`](patches/root/edm-goal/edm-goal-info.patch) | `92e78b75de` | Follow-up to #24791. Expose the effective EDM goal and rescale it with `SetErrorDef`. The new API is absent on master, so its test fails to compile there. No HESSE status change. | 0 / 0 |
| [`hesse-call-budget`](patches/audit-2026-12-31/budgets/hesse-call-budget.patch) | `03e94577e3` | Give an explicit HESSE its own budget. A final batch can still exceed it. | 1 / 0 |
| [`bracket-limit-hit`](patches/audit-2026-12-31/parabola/bracket-limit-hit.patch) | `ad4b97917e` | Handle an exact linear profile crossing at a limit. Review the changed search path separately. | 25 / 17 |
| [`minos-last-status`](patches/audit-2026-12-31/diagnostics/minos-last-status.patch) | `71b233efc7` | Clear stale MINOS flags when the next call cannot start. Review the status contract. | 0 / 0 |
| [`hesse-wrapper-status`](patches/audit-2026-12-31/diagnostics/hesse-wrapper-status.patch) | `8936700920` | Preserve the documented HESSE failure status. Check downstream consumers before changing observable codes. | 0 / 0 |
| [`weighted-one-dim`](patches/audit-2026-12-31/weighted-input/weighted-one-dim.patch) | `1819a824d6` | MathCore. Allow weighted one-dimensional data with assertions enabled. Separate test in testFitter, 1,200 unchanged release comparisons per platform. | component |
| [`roofit-invalid-status`](patches/audit-2026-12-31/diagnostics/roofit-invalid-status.patch) | `148d48c94f` | RooFit. Review how a failing minimization propagates its status. | component |
| [`roofit-minos-refresh`](patches/audit-2026-12-31/diagnostics/roofit-minos-refresh.patch) | `32c964ef4b` | RooFit. Refresh the saved asymmetric errors after a second successful MINOS run. | component |

## What the benchmark work established

The [449 standalone fits](fit-cases/README.md) include 54 NIST starts, simulated data and compact counterexamples. A [blinded diagnosis trial](fit-cases/diagnosis/TRIAL.md) used 24 independent sessions. Both groups solved all 12 cases, including seven faults and five clean controls. The guided solutions used 28 extra model or Jacobian calls in total on each platform. This trial gives no reason to adopt automated retries by default.

## Next work and holds

1. Review the existing [iminuit #1328](https://github.com/scikit-hep/iminuit/pull/1328) refresh. Local `fit-benchmarks` at `497976c9` was rebased and the [benchmark page](benchmarks.md) remeasured. The remote draft was left unchanged. #1380 awaits review.
2. Finish the full ROOT and RooFit comparison for [the second MINOS discovery](patches/audit-2026-12-31/repeat-minimum/README.md). The local patch restored a consistent result in 1,404 of 1,620 targeted cases. Keep it out of the first batch.
3. Keep ROOT #24774. Hold both machine-limit changes, HESSE reclassification and [contour retries](patches/audit-2026-12-31/held-profiles/README.md). There are wrong intervals or lost complete contours. Hold the SciPy HESSE change after 186 losses among 1,728 quadratics. Save the wide-limit HESSE test for the dependency update.
4. Use the [standalone fit cases](https://christophdeil.com/minuit-checks/fit-cases/) to compare successful fits, missed minima, function calls and gradient calls. Evaluate the [skill](skills/README.md) on new blinded cases before proposing it upstream. The [port comparison](ports.md) includes NativeMinuit.jl and ideas for iminuit. No third-party change cleared the submission checks.

[Detailed status](next.md) · [History](overview.md) · [Precision experiments](patches/root/profile-precision/README.md)
