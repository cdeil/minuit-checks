# Minuit2 numerical and interface audit

Reference [ROOT `5a24534344`](https://github.com/root-project/root/tree/5a24534344/math/minuit2). This extends the [API review](../../minuit2-review/report.md) and [December 30 experiments](../audit-2026-12-30/). The [current review order](../../next.md) covers the related iminuit work.

[Test and fit results by source tree](../root/validation-1231/results.md) · [Build instructions](../root/validation-1231/README.md) · [Exact cumulative diffs](../root/validation-1231/catalog.tsv) · [Test evidence extractor](../root/validation-1231/evidence.py)

A reproducer can establish a problem even when the candidate patch is unsuitable. **Review** means that the focused checks support the proposed change. **Hold** identifies adverse examples or an unresolved API decision. **Open** means the numerical or design question remains. The [variants](variants/README.md) preserve comparisons. No patch should be applied just because it builds.

## Results and decisions

| Problem | Evidence and scope | Decision |
|---|---|---|
| Precision and conditional minimization | [Single-precision likelihoods](../root/profile-precision/README.md), [known exact profiles](../root/profile-precision/curvature/README.md) and [two indistinguishable sampled functions](../root/profile-precision/hidden/README.md) | Open. Reformulating the cost helps immediately. A general retry still accepts wrong endpoints. |
| MINOS displacement and incomplete contours | [Coordinates, signed errors and exact profile levels](../root/profile-precision/scaled-path/README.md), [inherited vertices](../root/profile-precision/scaled-path/contours/README.md) | Hold. An accurate endpoint around a displaced center gives the wrong error. A new complete contour can still select the wrong well. |
| A unique optimum with inaccurate signed errors | [Three small likelihoods](../root/profile-precision/scaled-path/shapes/README.md) and [the parent experiment](../root/profile-precision/scaled-path/parent/README.md) | Open. With 15 trials and float32, the wrong center accounts for nearly all of a 3.73% displacement error. |
| Nonfinite nuisance steps and automatic refits | [Six counts, line and shifted wells](../root/profile-precision/finite-inputs/README.md) | Hold. An early stop breaks the refit. Both step alternatives expose inaccurate contour vertices. |
| Machine-limit retry | [Outer fits](../root/migrad-machine-limit/outer/README.md) and [inner minimizations](../root/migrad-machine-limit/README.md) | Hold. Newly valid fits can have large objective gaps and understated errors. |
| EDM of a seed | [Finite, NaN and infinite costs](../root/edm/README.md) | Review the isolated correction. A stricter rule for negative EDM loses accurate profiles. |
| Effective convergence target | [EDM goal and explicit HESSE](../root/edm-goal/README.md) | Review the field. Hold status reclassification. |
| MINOS at an exactly sampled crossing | [Level, slope, scale and nearby limits](parabola/README.md) | Review the narrow rising-crossing check. Hold the broader interpolation changes. |
| Fixed-parameter cache, missing nuisance covariance and count discrepancies | [Independent grid](independent/README.md) | Review the small corrections separately. Skipping one-dimensional MINOS would lose good intervals. |
| HESSE reports accurate curvature at the wrong step | [Analytic quartic, three Poisson bins and 202,720 multivariate controls](hesse-pairs/README.md) | Hold. Smaller steps can improve local errors and still spoil a minimization or a nearly singular covariance. |
| HESSE budget | [Inherited calls and later batches](budgets/README.md) | Review the entry counter. Hold the check that discards accurate results from a late batch. |
| Counting in OpenMP and MPI | [Measured counts](parallel.md) and [MPI builds](mpi/README.md) | Review independently of serial counts. MPI also needs consistent decisions across ranks. |
| Contour on a saddle | [6,000 curves](independent/README.md) and [32,768 warped contours](independent/contour-check/README.md) | Hold. The changed warm start can send a later endpoint into another basin. |
| Scalar curvature | [Strictly convex examples](../root/scaling/units/README.md) | Hold. Changing units can flip which algorithm succeeds. |
| Diagonal correction | [Analytical saddles and double wells](independent/README.md) | Keep the forced-positive-definite status visible and preserve the update metric. The first two versions have counterexamples. |
| Matrix assignment | [Repair and regression tests](matrix-move-storage.patch) and [Linux control](../root/validation-1231/README.md#capturing-the-test-evidence) | Review as a separate patch. Compare the original and repaired Debug tests with leak checks enabled. |
| Covariances, eigenvalues and text plots | [Scaled matrices and narrow axes](scale-check/README.md) | Keep the three changes separate. The first eigensolver experiment loses 460 correct spectra. The revision still has mixed-unit limitations. |
| One-dimensional weighted input | [Four constructors, six controls and 1,200 fits](weighted-input/README.md) | Review the four redundant assertions in MathCore. Keep the existing column count of the ranged iterator and Append. |
| False convergence on two bins | [Scalar Poisson and least-squares fits](binned/README.md) | Check the Poisson derivatives separately. All three corrections to weighted and integrated least squares are needed to retain every prior pass. |
| Blind spots in unit tests | [67 deliberate numerical changes](mutations/README.md) | Six focused tests raise detection from 24 to 42. The additional probes cover more cases. |

## Comparing a change

Each platform has its own deterministic baseline. The C++ standard library can generate different draws on different machines. The common follow-up uses 12,000 synthetic objectives under 21 combinations of strategy, precision and offset. A count of 252,000 represents repeated conditions. It cannot cover a solver or callback path it never invokes.

The [independent probes](independent/README.md) include external evaluations, objective and gradient counts, exact locations, profile levels and known covariances. The integrated comparison uses a fresh ROOT build with RooFit and compares CTest outcomes by name. The reference has 720 of 721 passing on macOS arm64 and 724 of 725 on Linux x86-64. The common failure is `testHistFactory`. Other ROOT configurations and additional platform-specific results need their own reference run.

For a new failure, first preserve the smallest objective, seed, bounds, steps, error definition, precision, strategy and budget. Record whether the quantity at issue is the value, uncertainty, profile level, status, point count or callback count. Check that the independent reference exercises the same objective as the original fit. A passing test that compares two solvers can still compare two wrong answers.

## Supplementary studies

Use the [filing checklist](../../ready.md) for current decisions. These focused studies record observations on individual source revisions, including early designs and negative results. Their local test counts describe the particular harness. See the [paired platform results](../root/validation-1231/results.md) for the later comparisons.

| Question | Evidence |
|---|---|
| Which results and counts can callers trust? | [Counters and wrapper statuses](diagnostics/README.md), [117 diagnostic sites](messages/README.md), [state replay](../root/interface/recheck/README.md) |
| What could an interface expose? | [Crossing status](cross-status/README.md), [MIGRAD termination](migrad-status/README.md), [matrix correction](matrix-info/README.md) |
| Where do numerical paths differ? | [Derivatives](derivatives/README.md), [solver comparisons](solvers/README.md), [SIMPLEX replay](simplex-shrink/replay.sh) |
| What happens with event weights? | [Weighted objectives](weighted/results.md), [likelihood gradients](likelihood/results.md) |
| What happens near limits or another minimum? | [Bounded contours](held-profiles/README.md), [second lower minimum](repeat-minimum/README.md), [axis probes](../root/profile-precision/axis/run.sh) |
| Which explanations can be made clearer? | [Documentation review](cleanup/README.md) |

Keep generated outputs in scratch. For scripts that write alongside the source, copy the study directory to scratch before running them.
