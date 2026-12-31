# Where things stand on December 31

[Start with the ranked contributions, exact branch tips and remaining checks](ready.md).

The references are ROOT `5a24534344` and iminuit `27c13b6c`. The changes below are local experiments and review candidates. The [patch catalog](patches/root/validation-1231/catalog.tsv) contains successful **and failed** experiments. The [test and fit records](patches/root/validation-1231/results.md) distinguish completed comparisons, controls and missing runs. The [replay instructions](patches/root/validation-1231/README.md) explain how to reconstruct the exact source for each one. The [overview](overview.md) also has the history of the 17 merged ROOT changes.

## Status on 31 December, evening

- [Learn page](https://christophdeil.com/minuit-checks/learn/): the Minuit2 vocabulary (G2, seed, variable metric builder, EDM, state objects, FUMILI) with formulas, figures and pseudocode, checked against the pinned source.
- [Second review of the first contributions](patches/review-1231/README.md), with user-level examples. [Review of the held ROOT patches](patches/audit-2027-01-01/held-review/README.md) and [of the iminuit cost patches](patches/iminuit/jan01-review/README.md).
- [The second MINOS discovery](patches/audit-2026-12-31/repeat-minimum/README.md) is validated in full ROOT and RooFit on both systems. The preferred fix refits from the new minimum.

- [122 new fits with 1 to 100 parameters](fit-cases/dimensions/README.md), each with an independent reference for the minimum, the covariance and MINOS, run with 24 ways of using iminuit 2.34.0 on both systems. The default fit is correct in 87 of 117 on macOS, wrong but valid in 13, and 11 of those are also flagged accurate. [Results by method and dimension](fit-cases/dimensions/results.md).
- A [second blinded trial](fit-cases/diagnosis-2/TRIAL.md) for the skill is prepared and has not been run: 15 problems behind a closed cost function with a call budget, scoring fixed in advance. Nothing so far shows that the skill improves fitting.

- [Full ROOT and RooFit validation of the held and revised patches](patches/root/validation-0101/README.md): no test changes its outcome on either system, for any branch or for all twelve merged. The division by zero on a linear MINOS profile changes 26 and 18 records in 252,000 fits, all of them errors or contours that were invalid before.
- New lead from that run: with a constant of up to 10¹⁰ in the function and strategy 1, 1,740 of 11,941 fits have an error wrong by more than a factor of 2 after HESSE on the minimum. Without the constant it is 0 of 12,000. The cause is not known yet.

- [Audit of function-call counts and call limits](patches/audit-2027-01-02/calls/README.md): every counter of Minuit2 and iminuit compared with the actual calls of an instrumented function. iminuit counts all calls that Minuit2 makes; only `Minuit.scipy` was incomplete. ROOT master is wrong in 10,494 of 71,975 tested cells, 744 remain with the pull requests that are open, none with one more local change. Call limits are often exceeded several times over without a flag. The audit also found a MIGRAD loop that never ends and an out-of-bounds access in the combined minimizer; both have local fixes.
- [Audit of what Minuit2 reports as a message and what as data](patches/audit-2027-01-02/messages/README.md): 117 warning and error sites, of which 48 are fully available as data, 24 partly and 45 only as text. At the default settings iminuit prints or warns for none of 18 triggered problem conditions. Two results are marked good that are not: HESSE at a saddle point after shifting the matrix, and a start with a negative EDM returned as a valid minimum. The print level itself is thread local and correct; a process-wide ROOT setting, interleaved lines and an interrupt during printing are the thread problems, with local fixes.
- [Six further Minuit2 changes](patches/root/jan02/README.md), validated in full ROOT on both systems. The most important: with a large constant in the function, the derivative steps aim at a change of millions of `Up`, and HESSE reports errors that are wrong by orders of magnitude for a fit it calls valid. Limiting the change to 0.5 `Up` removes all 7,931 errors that were off by a factor of 2 in 108,000 fits.
- [The ROOT queue](patches/root/queue-0102/README.md): all local Minuit2 and RooFit changes as eleven pull requests with 24 commits, in filing order. They merge without conflicts with each other and with the ten open ones, and the merged tree passes all 65 unit tests and changes no ROOT test on either system. Two pairs of earlier patches passed all tests together and still did not work together; both are replaced. With few free slots the first three are the endless MIGRAD loop with the out-of-bounds access, the derivative steps for large function values, and the step back from NaN.
- Not pursued: keeping `NormalConstraint` finite for errors whose square is not representable. It needs float32 errors below 1e-19 or above 1e19, which is too rare to justify the extra state. NaN as infinity in the iminuit wrapper is withdrawn in favor of the Minuit2 line search.
- [Speed of the open iminuit changes](patches/iminuit/speed-1231/README.md): most are free. The accurate asy template cost takes 1.6 to 2.1 times as long, and the Poisson deviance is 1.3 times slower without Numba and faster with it. [NaN in Minuit2 or in the front end](patches/root/jan02/README.md#in-minuit2-or-in-the-front-end): the line search in Minuit2 is the better place, with 11 wrongly valid fits of 12,000 against 246.
- [`Minuit.scipy` without free parameters](patches/iminuit/scipy-all-fixed/README.md): L-BFGS-B returns a valid minimum with a function value of 0, SLSQP terminates Python on macOS, and eleven of sixteen methods raise an exception. A local patch returns the start point, as `migrad` does.
- [Root causes of eight observed misbehaviours of iminuit](patches/iminuit/jan02-leads/README.md), with C++ examples for the five that are in Minuit2.

### Leads from the new fits

- Strong common correlation: a valid fit about 1.5 standard deviations from the minimum with errors over 100 times too small, in 47 of 50 random centres for 20 parameters on macOS.
- Fits with 100 parameters: right minimum, flagged accurate, MIGRAD errors off by 9 to 41 %. `hesse()` fixes them.
- A cost that returns NaN: MIGRAD moves to NaN coordinates and keeps calling there. Returning infinity or setting limits avoids it.
- A second `migrad()` can set the accurate flag without changing errors that are 4,500 times too small.
- Logistic fits of separated classes, which have no minimum, come back valid and accurate.

### Leads from checking the learn page against the source

Reproduced with iminuit 2.34.0:

- A failed HESSE sets every error to zero, including well-measured parameters. F = (x − 1)² with an unused second parameter gives `errors == [0, 0]`.
- A second `migrad()` at strategy 0 can report an accurate covariance without HESSE, because the seed inherits the old matrix with a zero change estimate.
- For a bounded parameter `errors` and the square root of the covariance diagonal use different formulas: 0.588 and 0.499 for F = ((x − 0.2)/0.5)² on [0, 1].
- An invalid MINOS side returns plus or minus the HESSE error.
- After changing a value, `valid`, `fmin` and `covariance` still describe the previous minimum.
- Changing `errordef` does not update `FMin.edm_goal`.

From reading the source, not reproduced yet:

- The final check in `VariableMetricBuilder::Minimum` can reset a failure flag that the inner loop has set, when HESSE does not run.
- The gradient check in `MnSeedGenerator.cxx` is disabled with `#if 0`. The iminuit `strategy` docstring still describes it.
- `MnStrategy::StorageLevel` is not read by any Minuit2 code.
- `ModularFunctionMinimizer` uses the default machine precision for its tolerance floor, iminuit's EDM goal uses the user precision.
- Several comments and messages no longer match the code, for example "edm < tolerance * 10**-3" in `MnApplication.h`.

## MINOS with a user precision

**Keep the precision through a fit. The conditional minimizations still need a fix.** The problem affects the ROOT development version after [#24774](https://github.com/root-project/root/pull/24774). The bundled Minuit2 in iminuit 2.34.0 predates it.

The [one-parameter rounding example](patches/root/profile-precision/quantized/README.md) shows a limit of the accuracy target. Two strongly convex functions return identical float32 values everywhere. Any common estimate of their upper errors misses at least one by 3.85%. [Explore the two curves](https://christophdeil.com/minuit-checks/fit-cases/rounding.html).

With single-precision costs and `precision = 1e-7`, [three likelihoods](patches/root/profile-precision/README.md) give the following numbers of complete intervals. There are 2,000 data sets per model and at most 18,000 intervals before failures of the initial fit.

| Method | macOS arm64 | Linux x86-64 |
|---|---:|---:|
| Before #24774 | 17,637 | 17,585 |
| Current ROOT | 9,905 | 9,915 |
| Retry with conditional curvature checks | 17,956 | 17,951 |
| Covariance-scaled continuation | 17,978 | 17,992 |
| Refine center, continue and check contour | 17,992 | 17,996 |
| Current ROOT with better-conditioned likelihoods | 18,000 | 18,000 |

The [combined experiment](patches/root/profile-precision/scaled-path/parent/README.md) reaches every eligible interval and eight-point contour on both the original and a second set of 6,000 fits. Every signed error is within 3% of the double and independent solutions. The 12,000 default-precision records per platform match. It constructs a different initial minimum at about twice the overall cost. A smooth two-parameter example defeats that step, with valid errors off by 6.52% and 8.88%. Keep the experiment separate from release changes.

An [independent group of likelihoods](patches/root/profile-precision/scaled-path/shapes/README.md) reduces the error to a three-parameter fit with 15 observations. It has a unique optimum and needs only NumPy and iminuit. The upper endpoint is close but the displacement is 3.73% too large. Per-group likelihood differences reduce the error to 0.10%. On the full grid the reformulation loses a few previously successful results.

The [retry](patches/root/profile-precision/curvature/README.md) meets the count target on this panel. It also triples the evaluation cost and gives ±1 for a profile whose correct endpoints are ±2. A [pair of smooth examples](patches/root/profile-precision/hidden/README.md) has identical sampled values and different exact upper endpoints. The [numerical workaround](patches/root/profile-precision/stable/README.md) is useful now. Form the differences per observation before summation. Subtracting a constant from an already rounded sum can lose accurate intervals.

[Following the conditional minimum](patches/root/profile-precision/scaled-path/README.md) preserves all previously valid sides. It recovers 14,477 on macOS and 14,528 on Linux. The physical endpoint coordinates agree closely with independent references, but 180 and 181 of the new errors differ by more than 3% from double MINOS because the centers shift. A [separate contour change](patches/root/profile-precision/scaled-path/contours/README.md) can recover every eligible contour. A competing minimum gives 113 newly complete contours in the wrong region. Keep these changes experimental.

Keep the [float32 regression test](patches/iminuit/dec31/minos-float32-test.patch) on the list for iminuit now. It passes with 6.42.00 and detects the regression with the new core on both systems. Do not rely on the fallback that ignores the user's precision. It reproduces a Poisson contour point 17.76% off its target in the comparison above.

## ROOT Minuit2

[Study index](patches/audit-2026-12-31/README.md) · [Independent numerical checks](patches/audit-2026-12-31/independent/README.md) · [Tests of the test suite](patches/audit-2026-12-31/mutations/README.md)

1. Review [the seed EDM](patches/root/edm/README.md) first. `seed-edm` replaces `edm-of-seed`, keeps nonfinite objectives invalid and passes the formerly outstanding RooFit case on Linux.
2. Review [the EDM goal field](patches/root/edm-goal/README.md) separately. `edm-goal-info` rescales the stored target with `SetErrorDef`. A stricter experiment rejects 38 of 180 on the original grid for defensible reasons. A second grid finds false decisions in both directions. Keep HESSE validity unchanged.
3. Review the [call counters, fixed values and MINOS missing-covariance check](patches/audit-2026-12-31/independent/README.md) individually. [A fresh HESSE budget](patches/audit-2026-12-31/budgets/README.md) restores 90 of 180 fits on macOS and 88 on Linux. Later HESSE phases can still exceed the budget.
4. Review the [matrix storage repair](patches/audit-2026-12-31/matrix-move-storage.patch) separately. It eliminates the baseline Linux standalone leak and allows a second sanitizer check with leak detection enabled.
5. The [exact linear crossing](patches/audit-2026-12-31/parabola/README.md) and [parallel evaluation counts](patches/audit-2026-12-31/parallel.md) have focused workloads beyond the standard test run.

The [two-bin examples](patches/audit-2026-12-31/binned/README.md) isolate wrong derivatives in MathCore. Two Poisson corrections stand apart from three interacting least-squares changes. The [covariance and plot checks](patches/audit-2026-12-31/scale-check/README.md) cover three operations on fit results.

**Hold search changes with counterexamples.** Both [machine-limit designs](patches/root/migrad-machine-limit/outer/README.md) accept new fits with large objective gaps. The original `minos-machine-limit` can accept a wrong endpoint. The [2D contour restart](patches/audit-2026-12-31/independent/contour-check/README.md) fixes the saddle but can send the next fit to the wrong basin. [A scalar metric change](patches/root/scaling/units/README.md) loses well-calibrated fits on convex objectives. The [initial negative-EDM guard](patches/root/edm/README.md) alone loses nine accurate contours on each machine. The earlier inward, retry, HESSE spacing and coordinate experiments also remain on hold.

## iminuit

[Audit](iminuit-audit.md) · [Patches and measurements](patches/iminuit/dec31/README.md) · [Branch validation](patches/iminuit/dec31/validation.md) · [Independent counterexamples](patches/iminuit/independent/results.md)

- `contour-rounding` fixes 300 of 302 exceptions in the original 2,000-fit sample and all 56 in a second one. Two materially out-of-bounds inputs are still rejected. Review the separate `contour-incomplete` API after rounding.
- The high-sigma conversion, copy semantics, deferred annotations and invalid-density warning have separate tests. The cost work covers normalization, gradients, masks, support, constraints and extremes. The [one-bin fit regression](ports/cost-fits/README.md#regression-on-iminuit-develop) strengthens the Poisson fix. The original combined batch passed 1,144 tests on macOS and 1,145 on Linux.
- Hold the unconditional SciPy HESSE step change. It loses 186 correct fits among 1,728 independent quadratics. An [explicit step reset](patches/iminuit/scipy-steps/README.md) works with the released interface. The automatic scalar experiment needs more evaluations.
- The [#1328 benchmark refresh](patches/iminuit/fit-benchmarks/README.md) is rebased locally with new measurements and a documentation build. [The draft](https://github.com/scikit-hep/iminuit/pull/1328) is unchanged online. The other reviews were left to their owners. The mypy hook stays.
- The [Minuit2 update trial](patches/iminuit/dec31/minuit2-master-trial.patch) stays separate. Keep passing the explicit HESSE precision and retain `update_fmin`. The dependency update is planned for 6.44, subject to the profile regression. Eight of the 17 merged changes are on the 6.42 patch branch.

## Other implementations and fit recovery

[Implementation survey](ports.md) · [Ranked proposals](ports/proposals.md) · [Reusable skill](skills/iminuit/SKILL.md) · [Standalone fits](fit-cases/README.md) · [Interactive comparisons](https://christophdeil.com/minuit-checks/fit-cases/)

Counting nonfinite evaluations and exposing global correlations are the two small Python prototypes. The [Julia comparison](ports/native-minuit.md) and [residual solver comparison](ports/residuals/README.md) also suggest exercises for users. Evaluate a recovery policy by charging every start, gradient and solver call to the same budget, scoring against an independent target and reporting previously good fits lost. The [SIMPLEX examples](fit-cases/simplex/README.md) show why solver validity alone is insufficient. The [policy tests](skills/evaluation/results.md) evaluate concrete drivers. The effect of giving the skill to an agent on a new problem is a separate question.

[Earlier handover](https://github.com/cdeil/minuit-checks/blob/4fa1e20/next.md)
