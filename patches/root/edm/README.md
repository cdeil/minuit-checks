# Returning a Minuit2 seed as a minimum

## Comparison on ROOT `5a24534344`, 2026-12-31

Use [seed-edm.patch](seed-edm.patch) for this defect. The older combined experiment below also changed the search and validity rules. The isolated change copies the original seed state and requires a finite FCN value for a valid result. The latter preserves rejection of a NaN after the cost is removed from the EDM slot. It also rejects both signs of infinity. It leaves the treatment of a finite negative EDM for a separate experiment.

The new unit test `EdmWithoutFreeParameters` fails against the original headers and library. At function value 125 the reported EDM is 125 instead of zero. With the change, MIGRAD makes one evaluation and returns zero EDM. In an [independent check](../../audit-2026-12-31/independent/state.cxx) four finite offsets give exactly zero EDM and remain valid. All three nonfinite values are invalid. The separate [application counter](../../audit-2026-12-31/diagnostics/all-fixed-calls.patch) still needs to record the all-fixed evaluation.

| Test | macOS arm64 | Linux x86-64 |
|---|---:|---:|
| Standalone Release / Debug with assertions and AddressSanitizer / CTest | 31 / 31 / 14 | 31 / 31 / 14 |
| ROOT with RooFit, passed / total | 720 / 721 | 724 / 725 |
| New failed tests compared by name | 0 | 0 |
| `Gaussian1DAlsoWithLikelihoodJob/1workers_seed3_WithOffsetting` | pass | pass |
| Changed external fits, endpoints, contours or HESSE results in 252,000 runs | 0 | 0 |
| Changed MINOS internal endpoint states | 3 | 0 |

Only `testHistFactory` fails in the integrated builds, also on the reference. On Linux the standalone Debug test has the same 1,424 bytes in 100 leaked allocations as the original. It passes with leak detection disabled, and with leak detection enabled after applying the [matrix storage repair](../../audit-2026-12-31/matrix-move-storage.patch) separately. See the [build and comparison scripts](../validation-1231/README.md) and [cross-checks](../../audit-2026-12-31/independent/README.md).

### A negative EDM is a different decision

[edm-status.patch](edm-status.patch) also rejects negative and nonfinite estimates. A strict guard loses nine accurate contours and one accurate MINOS interval in the macOS follow-up. An inner minimization inherits a covariance for which the gradient has a negative quadratic form. [edm-reseed.patch](edm-reseed.patch) tests constructing a diagonal metric from the available second derivatives at the same point. It recovers those results with 134 additional evaluations across the grid. It needs further checks on correlated parameters. Neither change is part of `seed-edm`. Each patch here includes its dependencies and applies independently to the reference.

---

## Historical investigation of two failed RooFit fits

The following measurements and patches describe earlier revisions. The Linux check and finite-value guard above supersede the open items in this investigation.

One of [ROOT #24707](https://github.com/root-project/root/pull/24707)'s CI failures revealed a problem on the parent revision too. In a Gaussian test with likelihood offsetting, **both fits stopped at −2.47**. The expected mean is near zero. The test explicitly expects a matrix error, then compares the answers. Its failure on the draft came from a tiny difference between two unsuccessful fits.

**Recommendation.** Keep this separate from the [conversion and CI fixes](../two-sided/ci.md). Review the three changes together. Test each independently as described below.

1. **[Preserve the estimated distance to minimum (EDM)](seed.patch).** A [constructor](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/inc/Minuit2/FunctionMinimum.h#L45-L56) copies the cost into the EDM slot when the search returns its initial state. Reuse that state. Treat negative and nonfinite estimates like the existing NaN case. With all parameters fixed, changing the cost to −42 now leaves EDM at zero.
2. **[Try one more downhill search](retry.patch).** Only after the ordinary attempts have lowered the cost but still produced a finite negative EDM. Use the magnitude of the Newton step in the downhill direction, with the existing line search. With strategy 2 an initial HESSE may still recover the original seed. [Compare the regressions](../boundary/strategy.md) before considering this retry.
3. **[Test convergence in RooFit](roofit.patch).** Replace the expected failure message in the two 1D comparisons with successful statuses, an estimate near the sample mean and errors near 0.01. Keep the existing comparisons and tolerances.

### Status on December 24

State of 2026-12-24. **Not submitted.** It waited for [ROOT #24707](https://github.com/root-project/root/pull/24707), which was merged on 2026-12-23. The local branch `edm-of-seed` in the ROOT clone is rebased onto `master` at `11a9e1b`, as one commit with the constructor change and the test `EdmWithoutFreeParameters`.

| Check on macOS arm64 | Result |
|---|---|
| Standalone Minuit2, unit tests and CTests | 31 and 14 pass |
| Unit tests with assertions and the address sanitizer | 31 pass |
| The new test with the headers and library of `master` | fails: EDM 125 in place of 0 |
| ROOT with RooFit, 719 tests | 718 pass, as with `master`. `testHistFactory` fails on both. No test changes its result |
| **The RooFit test below on Linux x86-64, with today's `master`** | **not run yet.** It is the check that decides, and a Mac cannot replace it |

**One side effect, found on 2026-12-24.** Without free parameters and with a function value of NaN, `master` calls the minimum invalid, only because the NaN sits in the EDM slot and an EDM of NaN counts as above the maximum EDM. With the fix the minimum is valid, with an EDM of 0 and a function value of NaN. The pull request has to say so, or keep such a minimum invalid with one more line and a second test.

| Fit, strategies 0 to 2 | EDM on `master` | EDM with the fix | Valid |
|---|---|---|---|
| All parameters fixed, function value 125 | 125 | 0 | yes on both |
| All parameters fixed, function value −41.75 | −41.75 | 0 | yes on both |
| All parameters fixed, function value NaN | NaN | 0 | **no on `master`, yes with the fix** |
| One free parameter, negative curvature, "Initial matrix not pos.def." (strategies 0 and 1) | −22.09, the function value | −19.09 | yes on both |

### Why it waited

`Gaussian1DAlsoWithLikelihoodJob/1workers_seed3_WithOffsetting` in `testLikelihoodGradientJob.cxx` compares the EDMs of two failed fits with an absolute tolerance of 10⁻⁵. Without the fix both contain the function value and agree. With it the real EDMs show up. All 100 tests of the file, Linux x86-64, RooFit from the ROOT 6.42.02 wheel, only Minuit2 rebuilt:

| Minuit2 | EDMs in this test | Result |
|---|---|---|
| master + EDM fix | −26783.657742 and −26783.657806 | 1 fails |
| master + EDM fix + the eight open pull requests other than #24707 | same | 1 fails |
| master + EDM fix + older version of #24707 (`8f63cde5e7`) | same | 1 fails |
| master + EDM fix + #24707 (`0d1afb1c02`, the diff that was merged) | equal | all pass |
| master + EDM fix + all nine open pull requests | equal | all pass |

Both fits still fail in this test. They only fail in the same way now, so the result depends on rounding. The last row was measured with the first versions of #24773, #24774, #24775 and #24791; their revisions were merged since, so the run has to be repeated.

- **If the two EDMs differ again.** The same block of the test compares the function value, the estimate and its error with a relative tolerance, and only the EDM with an absolute one. A relative tolerance for the EDM is a one-line change (the difference was 2.4 × 10⁻⁹ relative); the RooFit maintainers have to agree. Or first make both fits converge with [retry.patch](retry.patch) and [roofit.patch](roofit.patch), which changes the search.
- **Check on Linux x86-64.** On macOS arm64 all 100 tests pass even with the fix alone, so a pass on a Mac proves nothing here.
- **Check which library is loaded.** Build `libMinuit2.so` against the wheel as in [roofit.sh](../two-sided/roofit.sh). With the RooFit libraries of the wheel, the test loaded the wheel's own Minuit2 in spite of `LD_LIBRARY_PATH`. Copying the new library over it in a throwaway container worked. Compare the file shown by `ldd` with the build.
- **Not in the branch:** the change of `IsAboveMaxEdm` in [seed.patch](seed.patch), because that changes which fits count as valid.

## What happened in RooFit?

[Original test](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/roofit/roofitcore/test/TestStatistics/testLikelihoodGradientJob.cxx#L513-L591) · [Data generation](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/roofit/roofitcore/test/test_lib.h) · Linux x86-64, 10,000 observations, width 1, start −2.9 in [−3, 3]. One worker, seed 3.

| Gaussian1DAlsoWithLikelihoodJob | First mean | Second mean | Errors | RooFit statuses |
|---|---:|---:|---:|---:|
| Parent, no offset | 0.00751423 | 0.00751423 | 0.01000005 | 0, 0 |
| Parent, offset | −2.46825721654 | −2.46825721654 | 0 | 5, 5 |
| Draft, offset | −2.46825722402 | −2.46825722250 | 0 | 5, 5 |
| Draft + recovery, offset | 0.00751424373 | 0.00751424373 | 0.01000011 | 0, 0 |

RooFit's status and the low-level C++ validity flag are separate. Changing the reported EDM alone exposes another disagreement in this test. With the eleven earlier proposals plus the status change, the two estimates of about −26,784 differed by 0.0000645. Neither is usable.

## Why subtracting a constant matters

[Small example](gaussian.cpp) · F(x) = ((x − 0.0075)² − C) / (2 × 0.01²). Strategy 0, step 0.01. Choose C = 0 or the squared initial residual. The second version starts at zero cost. Both have the same exact minimum and curvature.

| ROOT C++ on Mac | x | Error | EDM | Calls | Valid |
|---|---:|---:|---:|---:|:---:|
| Parent, zeroed start | −2.75586 | NaN | −4086.94 | 32 | yes |
| + status fix | −2.75586 | NaN | −8639.43 | 32 | no |
| + recovery | 0.00750415 | 0.01000019 | 8.6 × 10⁻⁸ | 42 | yes |

- The physical cost is a bowl. When x = 3 sin u, the cost in u can bend **down** near a limit. Its second derivative is F″(x)(dx/du)² + F′(x) d²x/du². The second term dominates near −3.
- [Numerical differentiation](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/Numerical2PGradientCalculator.cxx#L66-L134) uses the current cost magnitude to estimate rounding noise. Starting at zero can shrink the derivative step. [The recovery search](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/NegativeG2LineSearch.cxx#L61-L139) reuses that step. Even a thousand times the step can be too short.
- The [estimated remaining cost reduction](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/VariableMetricEDMEstimator.cxx#L16-L31) uses the inverse curvature. Negative curvature can give a negative estimate. [MIGRAD then exits](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/VariableMetricBuilder.cxx#L70-L89) before its main iterations. At that point the cost can overwrite the estimate.
- [Fortran MINUIT](https://github.com/apc-llc/cernlib/blob/ef83476ab09eed4972aff95685fcb27c24e6a18c/2006/src/packlib/minuit/code/mnmigr.F#L83-L108) substitutes 1 for remaining nonpositive diagonal curvature. [Rust](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/migrad/seed.rs#L249-L279) keeps signed curvature after recovery and marks the matrix when EDM is negative. On the Mac both found 0.0075001 in the small example.

## Paired tests

[Inputs and scoring](grid.py) · 1,134 quadratics, each with and without an offset. Same targets, starts, steps, bounds, nominal strategies, error definition and tolerance. Each implementation uses its own stopping rules. A pass requires the solver's success flag and |x − target| ≤ 0.1σ. An accepted miss has the flag but misses that threshold.

| Engine | Mac passes / 2,268 | Linux passes / 2,268 | Accepted misses Mac / Linux |
|---|---:|---:|---:|
| ROOT parent | 1,885 | 1,887 | 320 / 320 |
| + status | 1,885 | 1,887 | 4 / 4 |
| + status and recovery | 2,258 | 2,260 | 4 / 4 |
| ROOT draft | 1,884 | 1,886 | 320 / 321 |
| + status and recovery | 2,259 | 2,260 | 4 / 5 |
| [Fortran MINUIT](gaussian.F) | 1,678 | 1,655 | 38 / 38 |
| [Rust](gaussian.rs) | 2,114 | 2,112 | 17 / 16 |

Against the parent, recovery gained **373 fits on each machine** with no previous passes lost. On the Mac, calls rose from 84,304 to 87,492. The draft loses four parent passes on Linux. Recovery restores three. The grid targets a specific failure mode. Its ranking need not hold on other fits.

**Open problem.** Four accepted misses on the Mac stop near 3 when the answer is 1.5. Their EDM is small and positive. The retry never runs. A separate [inward check](../boundary/) catches these four. The search also cannot enforce a hard budget while building a seed. Test expensive models and flat or noisy objectives before considering a default change.

## Verification

- On the Mac the original and recovery-only builds of the draft produced identical output in [15,920 wider fits](../coordinates/) and [1,344 bounded searches](../../../checks/maps/). Both reported the same nonfinite trial in the wider sweep. Reusing the last displacement immediately in every line search instead lost 52 previous passes. Restricting the retry to a negative diagonal EDM reduces that risk.
- [iminuit](fit.py) tests a problem without bounds, (x² − 1)², starting at 0.2 with step 10⁻⁵. The stock fit stops at 0.311 and is labelled valid. Subtract 2 and the same point is labelled invalid. With recovery the first pass reaches 1.00083. Across 336 related cases the number passing in one attempt rose from 296 to 336. The macOS iminuit suite passed 904 tests with 14 skips.
- Across the seven [parameter maps](../../../checks/maps/) and both gradient modes, first-pass successes rose by 38/9,408 on both machines. Accepted misses fell from 101 to 32 on Mac and 99 to 30 on Linux. The status fix alone flagged 70 previous misses on each. Recovery makes one of those a valid miss again, so the safeguards still deserve review.
- Including the eleven earlier changes, the two Minuit2 patches passed 25 GoogleTests, 14 standalone CTests and four covariance tests on macOS and Linux. The revised RooFit tests were run separately, without those eleven changes. All 100 gradient tests passed with all three libraries. The statistics file passed 41/41 on the parent and narrow variant, 40/41 on the draft. The independent [empty-data difference](../two-sided/ci.md) remains there. Full ROOT CI and Intel Mac remain untested.

## Reproduce

From minuit-checks with a ROOT clone containing the public PR commit and minuit2-rs at [bf6f368](https://github.com/machine-made/minuit2-rs/tree/bf6f3680fa36c62ff5e6a6198c731d9e69324828). [run.sh](run.sh) uses Python 3.10+, CMake, C++17, GNU Fortran, unzip, Cargo and the [pinned Fortran sources](../../../docs/wasm/licenses/fortran/sources.zip). An optional third argument keeps raw tables. [iminuit.sh](iminuit.sh) uses uv to build the [Python source](https://github.com/scikit-hep/iminuit/tree/e030ff15a06f50a7f15a3da3422aaa91869c427e) with its [pinned C++ snapshot](https://github.com/GooFit/Minuit2/tree/035820a70b41c3e29dafa1ea564b884b56ef0599).

```sh
root="$HOME/code/oss/root"
patches/root/test.sh "$root" patches/root/edm/{seed,retry}.patch
patches/root/edm/run.sh "$root" "$HOME/code/oss/minuit2-rs"
patches/root/edm/iminuit.sh
# Linux only, with the same dependencies as the RooFit replay.
ROOFIT_RETRY=1 patches/root/two-sided/roofit.sh "$root"
```
