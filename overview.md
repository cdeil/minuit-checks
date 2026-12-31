# iminuit pull requests and issues

[Ready contributions and next steps](ready.md) lists the current filing order and replaces earlier recommendations.

## December 31 results

Start with [the current state and review order](next.md). It supersedes the older recommendations below. The [precision study](patches/root/profile-precision/README.md) compares proposed recoveries with independently profiled likelihoods. A stable cost formulation recovers the single-precision test panel. A general change to MINOS is still open. [Endpoint coordinates and reported errors](patches/root/profile-precision/scaled-path/README.md) can disagree in their accuracy. [Rechecking contour vertices](patches/root/profile-precision/scaled-path/contours/README.md) catches one source of wrong results even on a convex function.

[Changing the initial minimum](patches/root/profile-precision/scaled-path/parent/README.md) and checking conditional fits reaches the 3% displacement target on two sets of seeds. The example of a narrow dip shows why the proposed change still needs work.

- [ROOT numerical checks and experiments](patches/audit-2026-12-31/README.md) cover the updated seed and goal fields, call counts, estimates of curvature, contours, parallel evaluation and test sensitivity. [Exact inputs and comparison tools](patches/root/validation-1231/README.md)
- [The iminuit audit](iminuit-audit.md) includes the bounded-contour regression, covariance counterexamples, cost functions, the Minuit2 update and documentation fixes. [Refreshed RooFit benchmarks](patches/iminuit/fit-benchmarks/README.md)
- [The implementation survey](ports.md), [portable fitting skill](skills/iminuit/SKILL.md) and [standalone fit cases](fit-cases/README.md) cover diagnostics, evaluation budgets, alternative starts and independent error checks.

## Historical snapshot, December 30 at 23:30 CET

The following lists retain their original ordering and earlier branch assessments. The [December 31 results](next.md) include subsequent Linux checks and newly discovered regressions.

## Next steps

**The handover page with all prepared work, its state and the suggested order is [next.md](next.md).**

1. **MINOS with a precision set by the user is broken on ROOT `master`, by our own [ROOT #24774](https://github.com/root-project/root/pull/24774).** Found on 2026-12-30 by building iminuit against Minuit2 from `master`. The prepared follow-up repairs only part of it. This comes first, see [the trial](#iminuit-on-minuit2-from-root-master-2026-12-30). It is in no ROOT release.
2. **Then send the ROOT follow-ups,** all local and applying cleanly on `master` (`5a24534`): [MIGRAD and MINOS at the machine limit](patches/root/migrad-machine-limit/) (asked for in the review of #24774, to be revised for item 1), [EDM goal](patches/root/edm-goal/) (offered in [ROOT #24791](https://github.com/root-project/root/pull/24791)), and the [EDM fix](patches/root/edm/README.md) (one check on Linux x86-64 open).
3. **Plan for the releases:** get everything into ROOT `master` before the 6.44 release candidate, then update iminuit's Minuit2 from the 6.44 tag. ROOT makes a feature release every six months, in late May and late November, with a release candidate about four weeks before; 6.44 is due in late May 2027. The 6.42 patch releases bring iminuit almost nothing: only 8 of the 17 fixes are on that branch, and not the ones behind [#1106](https://github.com/scikit-hep/iminuit/issues/1106) and the workarounds.
4. **iminuit pull requests:** seven were merged on 2026-12-30. Four are approved here and wait for the merge ([#1371](https://github.com/scikit-hep/iminuit/pull/1371), [#1376](https://github.com/scikit-hep/iminuit/pull/1376), [#1377](https://github.com/scikit-hep/iminuit/pull/1377), [#1378](https://github.com/scikit-hep/iminuit/pull/1378)), two need changes from their authors ([#1379](https://github.com/scikit-hep/iminuit/pull/1379), [#1260](https://github.com/scikit-hep/iminuit/pull/1260)). [State](#iminuit-pull-requests-8-open).
5. **Two small pull requests of ours are open:** [#1381](https://github.com/scikit-hep/iminuit/pull/1381) removes the license headers of `pdg_format` ([#1296](https://github.com/scikit-hep/iminuit/issues/1296), agreed on 2026-12-28), and [#1380](https://github.com/scikit-hep/iminuit/pull/1380) stops the upload to Coveralls, because the coverage job already fails below 100 %.
5a. **CI is red on every pull request since NumPy 2.6.0 (2026-12-28); [#1382](https://github.com/scikit-hep/iminuit/pull/1382) by the other maintainer repairs it in three parts.** Tests: SciPy 1.18.1 calls `numpy.isfortran`, which NumPy 2.6 deprecates, and pytest turns the warning into an error, so four `test_scipy_method[trust-exact-*]` tests fail; the pull request ignores that message (SciPy 2.0.0rc1 no longer makes the call). Types: with the new stubs mypy fails in three places of `util.py` and one of `minuit.py`, which stops the stub test step of CI. Wheels: NumPy 2.6 has no wheels for 32-bit Windows, and `UV_ONLY_BINARY` is not a uv variable, so uv tried to build NumPy from source; with `UV_NO_BUILD=1` it picks NumPy 2.5.5, which has such wheels for Python 3.12 to 3.15. Checked locally on 2026-12-30: with NumPy 2.6.0, 4 tests fail on `develop` and all 918 pass with the pull request; with NumPy 2.5.5, 1036 pass; mypy, ty, pyrefly and the stub test pass with both NumPy versions; 83 comparisons of the changed lines print the same as on `develop`; the uv behaviour is reproduced with uv 0.14.0. An own branch for the type errors was dropped, because it missed the place in `minuit.py`. After the merge, the open pull requests need a new run on the new base; re-running the old jobs repeats the old merge commit.
6. **Warnings from Minuit2 in Python:** possible, a prototype exists, not ready to be on by default. [What was found](#can-minuit2-warnings-become-python-warnings-2026-12-30).
7. **Comment on [#1351](https://github.com/scikit-hep/iminuit/issues/1351):** 17 fixes are merged in ROOT, 8 of them are on the 6.42 patch branch; correct the two items there that the trial showed to be wrong (`_hesse` keeps setting the precision, `update_fmin` stays for now).
8. **Still open from before:** README images on PyPI, and the Zenodo archive that ends at 2.32.0.

## Release 2.34.0

Released on 2026-12-23, 05:05 UTC. Tag, `main` and `develop` are the same commit, `08f07d8`. The three workflows on `main` passed.

| Check | Result |
|---|---|
| PyPI | 82 files: one source archive and 81 wheels for Python 3.10 to 3.15 |
| Wheels, macOS arm64 | The test suite of the tag passes on Python 3.13 and 3.10: 1013 passed, 4 skipped |
| Source archive | Builds on macOS arm64 with Python 3.12, 853 tests pass with only SciPy installed |
| Contents | `py.typed` and the type information of the C++ module are in the wheel, the removed names are gone |
| Documentation | [scikit-hep.org/iminuit](https://scikit-hep.org/iminuit/) shows 2.34.0 and its changelog |
| conda-forge | The automatic update is open. One of its builds failed while downloading packages (a DNS error on the build machine), nothing in iminuit. It needs that one job to run again |
| Zenodo | Not archived, and 2.33.0 is not either. The last record is 2.32.0 |

**The description on PyPI shows as plain text.** This is not in iminuit. PyPI has not rendered reStructuredText descriptions of new uploads since 2026-12-07 ([pypi/warehouse#21102](https://github.com/pypi/warehouse/issues/21102)) and will render them later. The description is declared as `text/x-rst` and renders without warnings with readme-renderer 44 to 46 and docutils 0.21 to 0.23. pip 26.3.1, docutils 0.23.2, resample 1.10.4 and jacobi 1.0.0 look the same, and the page of 2.33.0 still renders.

One thing on that page is ours: the logo, the two demo pictures and the benchmark plot use paths like `doc/_static/demo_output.png`. PyPI cannot resolve them, so on the page of 2.33.0 these four images are broken.

## Minuit2 pull requests in ROOT

**Submitted on 31 December 2026, open:**

| Pull request | Change | Evidence |
|---|---|---|
| [#24877](https://github.com/root-project/root/pull/24877) | Keep the EDM of a minimum returned from its seed | [seed EDM](patches/root/edm/README.md) |
| [#24878](https://github.com/root-project/root/pull/24878) | Use the clamped value for fixed parameters | [independent checks](patches/audit-2026-12-31/independent/README.md) |
| [#24879](https://github.com/root-project/root/pull/24879) | Release the previous storage on matrix move assignment: SIMPLEX with 200 parameters leaked about 350 MB per 200,000 calls | [second review](patches/review-1231/README.md) |
| [#24880](https://github.com/root-project/root/pull/24880) | Count the function calls in five places that left them out | [second review](patches/review-1231/README.md) |
| [#24881](https://github.com/root-project/root/pull/24881) | Do not move the other parameters in MINOS without a covariance | [independent checks](patches/audit-2026-12-31/independent/README.md) |

iminuit, submitted on the same day: [#1383](https://github.com/scikit-hep/iminuit/pull/1383) (contour level for many sigmas) and [#1384](https://github.com/scikit-hep/iminuit/pull/1384) (DOI in `CITATION.cff`) and [#1385](https://github.com/scikit-hep/iminuit/pull/1385) (rounding in interpolated contours at a limit), then [#1387](https://github.com/scikit-hep/iminuit/pull/1387) (`copy.copy`), [#1388](https://github.com/scikit-hep/iminuit/pull/1388) (MINOS test in single precision), [#1389](https://github.com/scikit-hep/iminuit/pull/1389) (Poisson deviance), [#1390](https://github.com/scikit-hep/iminuit/pull/1390) (annotations on Python 3.14), [#1391](https://github.com/scikit-hep/iminuit/pull/1391) (unbinned gradient at zero density), [#1392](https://github.com/scikit-hep/iminuit/pull/1392) (AGENTS.md) and [#1393](https://github.com/scikit-hep/iminuit/pull/1393) (big-endian counts). ROOT: [#24882](https://github.com/root-project/root/pull/24882) (refit when the MINOS retry finds another lower minimum), [#24883](https://github.com/root-project/root/pull/24883) (status of a failed HESSE), [#24884](https://github.com/root-project/root/pull/24884) (MINOS status after a call that did not run), [#24885](https://github.com/root-project/root/pull/24885) (weighted one-dimensional data with assertions) and [#24886](https://github.com/root-project/root/pull/24886) (RooFit keeps stale MINOS errors). That makes ten open ROOT pull requests, the limit for a contributor without write access, so the linear MINOS profile fix waits. iminuit: [#1394](https://github.com/scikit-hep/iminuit/pull/1394) (copy the mask of a cost function), [#1395](https://github.com/scikit-hep/iminuit/pull/1395) (what the strategy does with a gradient), [#1396](https://github.com/scikit-hep/iminuit/pull/1396) (masked gradient underflow) and [#1397](https://github.com/scikit-hep/iminuit/pull/1397) (shape of weighted templates). [#1386](https://github.com/scikit-hep/iminuit/pull/1386) from a contributor (zero lower error in `pdg_format`) was merged with a follow-up for NaN errors. A [study and rework of `pdg_format`](patches/iminuit/pdg-format/README.md) against the PDG rounding rule is prepared on top of it.

State of 2026-12-31, 23:00 CET. Merged: iminuit [#1384](https://github.com/scikit-hep/iminuit/pull/1384), [#1385](https://github.com/scikit-hep/iminuit/pull/1385), [#1387](https://github.com/scikit-hep/iminuit/pull/1387), [#1388](https://github.com/scikit-hep/iminuit/pull/1388), [#1390](https://github.com/scikit-hep/iminuit/pull/1390), [#1392](https://github.com/scikit-hep/iminuit/pull/1392), [#1394](https://github.com/scikit-hep/iminuit/pull/1394), [#1395](https://github.com/scikit-hep/iminuit/pull/1395), [#1396](https://github.com/scikit-hep/iminuit/pull/1396) and [#1397](https://github.com/scikit-hep/iminuit/pull/1397), and ROOT [#24885](https://github.com/root-project/root/pull/24885). Open in iminuit: #1383, #1389, #1391, #1393, [#1398](https://github.com/scikit-hep/iminuit/pull/1398) (`pdg_format` after the PDG rounding rule), [#1399](https://github.com/scikit-hep/iminuit/pull/1399) (template fits with a yield of zero) and [#1400](https://github.com/scikit-hep/iminuit/pull/1400) (the asy template cost for templates with many entries). Nine ROOT pull requests are open; #24879 and #24880 were updated for clang-format. The folders `validation-0101`, `jan01-*`, `jan02*`, `queue-0102` and `audit-2027-01-0*` carry labels that run ahead of the calendar: all of that work was done on 2026-12-31.

State of 2026-12-24, 13:30 CET. **All 17 are merged, none is open.** The last five were approved as they were pushed.

| PR | What it fixes | State | Patch and notes here |
|---|---|---|---|
| [ROOT #24707](https://github.com/root-project/root/pull/24707) | Small distances to two-sided limits get lost ([#1106](https://github.com/scikit-hep/iminuit/issues/1106)) | Merged on 2026-12-23 as `3218bb1` | [two-sided](patches/root/two-sided/) |
| [ROOT #24773](https://github.com/root-project/root/pull/24773) | Setting new limits moves the start value | Merged on 2026-12-24 as `aeb9e49` | [state](patches/root/state/), [revision](patches/root/revisions/) |
| [ROOT #24774](https://github.com/root-project/root/pull/24774) | The precision set by the user is lost after a fit | Merged on 2026-12-24 as `ba41f2b` | [revision](patches/root/revisions/) |
| [ROOT #24775](https://github.com/root-project/root/pull/24775) | HESSE reads out of bounds without free parameters | Merged on 2026-12-24 as `b30156b` | [revision](patches/root/revisions/) |
| [ROOT #24791](https://github.com/root-project/root/pull/24791) | `MnHesse` turns a minimum that did not converge into a valid one | Merged on 2026-12-24 as `f417ef4` | [revision](patches/root/revisions/), [review](minuit2-review/report.md#10-second-pass-validation-and-the-three-fixes), finding M1 |

- **Checked on the new `master`** (`11a9e1b`, 2026-12-24): standalone Minuit2 on macOS arm64 passes its 30 unit tests and 14 CTests. In a ROOT build with RooFit 718 of 719 tests pass, and `testHistFactory` fails as before.
- **CI on `master` after the merges:** the macOS job passed at the merge commits of #24707, #24775 and #24773. At the merge commit of #24774 it fails in four graphics tests (`test-stressgraphics-chrome` and three `rcanvas` tutorials), which fail on other commits too. No test of Minuit2 or RooFit fails there.
- **The answer to the revision of #24774** takes up the note on MINOS with a coarse precision: a follow-up pull request for the contradiction in MIGRAD would be welcome. That is [MIGRAD at the machine limit](patches/root/migrad-machine-limit/).
- **The second revision of #24774 is dropped.** It was never pushed, and #24707 does most of what it was for. [What is left](patches/root/revisions/#second-revision-of-24774-not-needed-any-more).
- **Merged on 2026-12-23:** [ROOT #24778](https://github.com/root-project/root/pull/24778) (`testCovariance` checks the covariance), [ROOT #24780](https://github.com/root-project/root/pull/24780) (MIGRAD counts the calls of the last line search), [ROOT #24784](https://github.com/root-project/root/pull/24784) (`Minuit2Minimizer::Hesse` uses the current error definition) and [ROOT #24789](https://github.com/root-project/root/pull/24789) (gradients in internal coordinates get one entry per parameter, which repairs MINOS with RooFit's parallel gradient).
- **Merged before:** [ROOT #24612](https://github.com/root-project/root/pull/24612), [ROOT #24613](https://github.com/root-project/root/pull/24613), [ROOT #24614](https://github.com/root-project/root/pull/24614), [ROOT #24753](https://github.com/root-project/root/pull/24753) (MINOS at limits and in small units), [ROOT #24754](https://github.com/root-project/root/pull/24754) (HESSE step limits), [ROOT #24776](https://github.com/root-project/root/pull/24776) (state constructors with a covariance), [ROOT #24779](https://github.com/root-project/root/pull/24779) (initial covariance with a fixed parameter) and [ROOT #24781](https://github.com/root-project/root/pull/24781) (HESSE with a gradient but no Hessian).
- **On the way into a release:** eight are on ROOT's 6.42 patch branch since 2026-12-22 ([ROOT #24798](https://github.com/root-project/root/pull/24798), "for 6.42.04"): the eight under "Merged before". The last tag is 6.42.02. The nine merged on 2026-12-23 and 2026-12-24 are only in `master`.
- **For iminuit:** the fixes arrive with the next update of the bundled Minuit2, which is from ROOT 6.42.00 and comes from the standalone Minuit2 repository. That needs a ROOT release and a tag there. The workarounds for #24773, #24774 and #24775 can go with that update, and [#1106](https://github.com/scikit-hep/iminuit/issues/1106) can be closed then. [#1351](https://github.com/scikit-hep/iminuit/issues/1351) tracks this; it has no replies yet.
- **Unblocked, one check open: the wrong EDM of a fit that returns its starting point.** It waited for #24707. The branch is rebased onto the new `master`: 31 unit tests and 14 CTests pass, also with assertions and the address sanitizer, and the ROOT build with RooFit gives the same 718 of 719. The RooFit test that failed with it fails only on Linux x86-64, and that run is not repeated yet. One side effect is new. [Status](patches/root/edm/README.md).
- **Ready, not submitted: [EDM goal](patches/root/edm-goal/).** One commit on `master` that only adds lines. MIGRAD stores its goal for the EDM in the `FunctionMinimum`, and `MnHesse` on such a minimum judges its EDM with the rule that MIGRAD uses after its own HESSE. Rebased on 2026-12-24 with the same diff. In 31,500 fits followed by HESSE, 1681 of 29,997 valid minima become invalid and 558 of 1224 minima above the maximum EDM become valid, the same numbers as before the rebase. With RooFit: 718 of 719, no test changes its result.
- **Ready, not submitted: [MIGRAD and MINOS at the machine limit](patches/root/migrad-machine-limit/).** Two commits on `master`. **MIGRAD:** if the EDM after HESSE is below the machine limit but above what the last check accepts, MIGRAD continues once from the result of HESSE. In 216,000 random fits 660 become valid, none more than 0.5 errors from the true minimum, and every fit that is valid on `master` returns the same numbers. **MINOS:** the first commit does not repair what #24774 costs MINOS with a coarse precision, because the minimizations inside MINOS run without HESSE. The second lets MINOS use such a minimization if its EDM is below the machine limit and below 0.01 `Up`, and if MINOS starts from a fit with an accurate covariance. With a precision of 1e-7, MINOS is valid in 11,933 of 11,978 fits before #24774, in 11,654 on `master`, in 11,660 with the first commit and in 11,860 with both. Using every minimum below the machine limit is not safe: intervals are then wrong by up to 76 % in a valley-shaped test function. The rule is not perfectly clean: in about 400,000 MINOS runs it adds 2 wrong intervals and 1 contour with a wrong point. **Checked independently on 2026-12-24:** 32 unit tests and 14 CTests pass, the unit tests also with assertions and the address sanitizer, and each new test fails without its commit. All tables rebuilt from the patches in a fresh folder come out the same. All 350,767 MINOS results that are valid with the first commit are identical with both. In a ROOT build with RooFit each of the two states gives 718 of 719 like `master`, and no test changes its result. Not checked: Linux, fits with limits, MINOS with more than 4 parameters.
- **The three together** merge without conflicts, also with the MINOS commit. In a ROOT build with RooFit, the EDM goal, the EDM fix and the MIGRAD commit together give 718 of 719 like `master`, and no test changes its result.
- **Not ready:** [contours](patches/root/contours/) (some clipped contours need more calls for nothing), [MIGRAD search](patches/root/boundary/strategy.md) and [HESSE steps](patches/root/hesse/) (both also lose good fits).
- **Developed, held back:** three additions to the Minuit2 interface from the [review](minuit2-review/report.md#5-proposals-for-minuit2): a constructor that restores a `MnUserParameterState`, a `FunctionMinimum` built from a user state, and equality operators. [Patches and test results](patches/root/interface/). The bug fixes are merged now, so these are next after the two follow-ups. Feedback in [#1351](https://github.com/scikit-hep/iminuit/issues/1351) is still welcome; there is none so far.

### Changes requested in ROOT

**Outcome:** all four revisions were approved and merged on 2026-12-24. What follows is the state before that.

Each review confirms the bug and the test, and names one case that the pull request makes worse than `master`. Read against the code, all four are right. For three of them the review gives the fix and a test for it. All four are now revised and tested locally: [patches, probes and results](patches/root/revisions/).

| PR | The case that gets worse | Requested fix | Other points |
|---|---|---|---|
| [ROOT #24773](https://github.com/root-project/root/pull/24773) | A start value of NaN with two-sided limits. `master` replaces it by a point inside the limits, the new `SetLimits` passes it on, because both comparisons are false for NaN. The fit then fails (status 3), in RooFit too | Write the second condition as `!(value < upper)`, as the one-sided functions do, and test NaN in all three functions | The two branches of `SetLimits` that move a value inside are not tested. One helper for the three functions would avoid such differences |
| [ROOT #24774](https://github.com/root-project/root/pull/24774) | `Minuit2Minimizer` sets the precision only if the option is positive. The state now keeps the precision, so a minimizer that is reused cannot go back to the default | Set the precision in both cases, in five places of `Minuit2Minimizer`, with a test | Setting the precision before the limits moves the stored point of a fit that ended at a two-sided limit, if the precision is coarse (1 % of the range for 1e-7). Setting it after the loop avoids that. The description should say that HESSE, MINOS and contours now use the precision. Its code example does not compile. Two more expectations for the test |
| [ROOT #24775](https://github.com/root-project/root/pull/24775) | "No covariance" is read as a failed HESSE in two more places: the weight correction after a weighted likelihood fit, and the status after Simplex or Scan with errors | Return what a release build returns today, an empty covariance marked as accurate and an EDM of 0. Then `Minuit2Minimizer::Hesse` needs no change. The test checks the covariance status and the Hessian | A fit at strategy 2 runs HESSE in the seed and reads out of bounds, too; one call in the test would cover it |
| [ROOT #24791](https://github.com/root-project/root/pull/24791) | HESSE runs out of calls on a converged minimum. The flag stays, so a later HESSE that succeeds leaves the minimum invalid | Keep only the status that the minimizer set, and add a release note | See below |

All four reviews ask for the commit trailer `Assisted-by: <tool>:<model>` in place of `Co-authored-by`.

For [ROOT #24791](https://github.com/root-project/root/pull/24791), the code suggested in the review is not enough: it reads the status through `IsAboveMaxEdm()`, which is also true for an EDM of NaN in the last state, so a NaN of HESSE stays on the minimum like the call limit did. An earlier local revision excluded the NaN case with an extra condition; that loses the flag of the minimizer if a HESSE with a NaN comes in between. The revision now lets `FunctionMinimum` add the state and keep its two flags, through a new method `AddKeepingStatus`. It is right in all sequences that were probed, except a minimization that itself ends with an EDM of NaN, which is as on `master`. 718 of 719 tests of a ROOT build with RooFit pass on macOS arm64 with the four revisions together, and `testHistFactory` fails with the Minuit2 of `master`, too.

Two points of that review matter for later:

- iminuit cannot replace `update_fmin` with this overload before a `FunctionMinimum` knows its EDM goal. It also counts calls from zero and drops the call limit of MIGRAD if HESSE is fine.
- The reviewer finds storing the EDM goal worthwhile. In 60,000 random fits, 12 % of the minima above the maximum EDM were within it after HESSE, and 3.4 % of the valid ones were above it.

One finding in the review of [ROOT #24774](https://github.com/root-project/root/pull/24774) is a candidate for its own pull request: with a coarse precision, MIGRAD returns "Edm is limited by machine accuracy" and its caller then marks the same minimum as above the tolerance. With the fix, the minimizations inside MINOS get this too: in 2640 random fits with precision 1e-7, MINOS was valid in 2596 on `master` and in 1814 with the pull request. Our own 3000 random fits show the same direction, less strongly: MINOS valid in 2975 on `master` and in 2907 with the revision. In the code, the iteration accepts an EDM below the machine limit, and the check after the loop compares the EDM with the tolerance alone.

## Review of the Minuit2 interface and of state handling

[The report](minuit2-review/report.md) of 2026-12-22 answers three questions: which constructors Minuit2 still lacks for iminuit, whether our findings are mostly state-handling bugs (partly: 13 of 34), and what can be improved without a redesign. It lists new defects in Minuit2, in ROOT's `Minuit2Minimizer` and in iminuit, with reproducers, and compares the design with FORTRAN MINUIT, minuit2-rs, ganesh, basin and others. The [notes](minuit2-review/notes/) hold the details, the [probes](minuit2-review/probes/) the test programs.

## iminuit pull requests: 8 open

State of 2026-12-30, 23:30 CET, `develop` at `45bc83a`.

| PR | What it does | State | Next step |
|---|---|---|---|
| [#1371](https://github.com/scikit-hep/iminuit/pull/1371) | Structural pattern matching | Reviewed, fine. A small commit keeps two corner cases as on `develop`, and `develop` is merged in to resolve the conflict with #1370 | Merge |
| [#1376](https://github.com/scikit-hep/iminuit/pull/1376) | `NormalConstraint` with one name for a vector ([#1373](https://github.com/scikit-hep/iminuit/issues/1373)) | Reviewed, fine. A small commit sharpens the test | Merge |
| [#1377](https://github.com/scikit-hep/iminuit/pull/1377) | Fisher information of `ExtendedUnbinnedNLL` ([#1372](https://github.com/scikit-hep/iminuit/issues/1372)) | Reviewed, fine. A small commit adds the cross-check against HESSE | Merge |
| [#1378](https://github.com/scikit-hep/iminuit/pull/1378) | `BinnedNLL` degrees of freedom: `ndata` is bins − 1 | Reviewed, fine. A small commit adds a docstring sentence on weighted data and one assertion | Merge |
| [#1379](https://github.com/scikit-hep/iminuit/pull/1379) | `Template` near the Poisson limit | The fix is right, but an existing test fails and strongly negative weighted counts give NaN | Its author has to change it |
| [#1260](https://github.com/scikit-hep/iminuit/pull/1260) | Warning when a start value is moved away from a limit | Reopened on 2026-12-28. The check is right, but it warns for negligible moves, the coverage job fails, and it needs a rebase | Its author has to change it |
| [#1328](https://github.com/scikit-hep/iminuit/pull/1328) (draft) | Benchmarks: iminuit and RooFit on the same data | Open | Ours |
| [#1272](https://github.com/scikit-hep/iminuit/pull/1272) | Keyword-only cost functions ([#981](https://github.com/scikit-hep/iminuit/issues/981)) | Conflicts with `develop` | Its author has to update it |

Merged on 2026-12-30: [#1366](https://github.com/scikit-hep/iminuit/pull/1366), [#1367](https://github.com/scikit-hep/iminuit/pull/1367), [#1368](https://github.com/scikit-hep/iminuit/pull/1368), [#1369](https://github.com/scikit-hep/iminuit/pull/1369), [#1370](https://github.com/scikit-hep/iminuit/pull/1370), [#1374](https://github.com/scikit-hep/iminuit/pull/1374) and [#1375](https://github.com/scikit-hep/iminuit/pull/1375) (`LeastSquares` gradient without overflow). Merged before, since the release: [#1261](https://github.com/scikit-hep/iminuit/pull/1261) and [#1365](https://github.com/scikit-hep/iminuit/pull/1365).

**Way of working since 2026-12-30:** small improvements found in a review (a sharper test, a docstring sentence, a one-line fix that keeps old behaviour) are pushed as a follow-up commit to the pull request branch, and the pull request is then approved and merged. Only larger points go back to the author.

## Review of six pull requests on 2026-12-30

Each pull request was reviewed twice independently (mathematics, behaviour), and a third pass re-ran every finding and tried to refute it. `develop` passed 1028 tests at that time.

| PR | Result |
|---|---|
| [#1375](https://github.com/scikit-hep/iminuit/pull/1375) | On `develop` the gradient is NaN, infinite or silently zero when data and errors are above about 1e154 or below 1e-154 (1e19 and 5e-20 in float32). The new gradient agrees with exact rational arithmetic at 17,000 scales, and rounds like `develop` at ordinary scales. 1032 tests pass, the four new ones fail on `develop` |
| [#1376](https://github.com/scikit-hep/iminuit/pull/1376) | One name with a covariance matrix raised in value, gradient and fit; with 1D errors the gradient had the shape (1, K). Now both equal the two-name form. 66,000 calls that worked before are bitwise the same |
| [#1377](https://github.com/scikit-hep/iminuit/pull/1377) | In 3000 toy fits each of two models, `cost.covariance()` agrees with HESSE and with the spread of the fitted values. On `develop` it is 1e11 or larger for a yield parameter and 3 times too large for a shape parameter with a fixed scale. The gradient is the same to rounding |
| [#1378](https://github.com/scikit-hep/iminuit/pull/1378) | For unweighted histograms a 5 % test rejects 4.6 to 6.2 % of good fits with the new number and 2.1 to 2.9 % on `develop`. For weighted histograms it is exact only if the weights have the same scale in all bins. Values, errors and `fval` are unchanged |
| [#1379](https://github.com/scikit-hep/iminuit/pull/1379) | The new values agree with a 100-digit reference, and `develop` is NaN from 13,410 counts in a model-only bin. But `test_Template_with_model_2D` fails with numba installed (the fit in that test is fragile; starting the yield at 1000 makes it pass on both), and a data bin below `-mu**2 / mu_var` gives NaN where `develop` gives a finite constant. One simpler penalty, `2 * k * (beta - 1 - log_or_zero(beta))`, solves both and the slowdown |
| [#1260](https://github.com/scikit-hep/iminuit/pull/1260) | In 2040 cases it warns exactly when the first function call differs from the start. It also warns for a start exactly on a limit and on a second fit after a fit that ended at a limit: 11 warnings in 9 existing tests, one in the basic tutorial, 42 of 200 toy fits. Warning only if the move is larger than the step of the parameter removes all of these and keeps the cases of the issue. The coverage job fails because one new line can never run. The example of [#1106](https://github.com/scikit-hep/iminuit/issues/1106) calls `hesse()`, which it does not cover |

Found on the way, the same on `develop`, each a candidate for a small pull request: the `soft_l1` gradient of `LeastSquares` is NaN for very small errors; `NormalConstraint` gives NaN for a sigma of 1e±200; MIGRAD reports a valid minimum at the start when parameter values are 1e-40 or smaller; `NormalConstraint` with one scalar parameter and several expected values fits only with `grad=False`; `cost.covariance()` returns garbage with fewer events than parameters; the `BinnedNLL` docstring says "multivariate-normal" for multinomial; `test_Template_with_model_2D` fails for 8 of 49 perturbed starts on `develop`; `Template` drops data bins with zero expectation.

## iminuit on Minuit2 from ROOT master, 2026-12-30

A trial build, local only. The standalone tree was made from ROOT `master` (`5a24534`) with ROOT's own procedure and put in place of the submodule.

- **It builds without any change in iminuit,** also with warnings as errors, and all 1028 tests pass. No test changes its result, which also means that no test notices the update.
- **[#1106](https://github.com/scikit-hep/iminuit/issues/1106) is fixed for `hesse()` and `scipy()`:** with an upper limit of 1e9 the value stays 1.5, where `develop` moves it to 953.67. `migrad()` and `simplex()` still start inside on purpose.
- **Five workarounds can go,** each removed in its own commit with all tests passing: setting value and error again after a limit change, removing limits before setting new ones, the early return of HESSE without free parameters, and setting the precision again before repeated MIGRAD and SIMPLEX calls. Two cannot: `_hesse` still has to pass the precision, and `update_fmin` stays until the EDM goal exists.
- **A regression, caused by our own [ROOT #24774](https://github.com/root-project/root/pull/24774):** with `Minuit.precision = 1e-7` on cost functions computed in single precision, MINOS and contours fail. Before, MINOS ran with the default precision by accident, and that worked.

| Valid MINOS errors, 100 data sets each | Gaussian likelihood | Poisson likelihood |
|---|---|---|
| iminuit 2.34.0 (Minuit2 6.42.00) | 199 of 200 | 379 of 396 |
| Minuit2 from ROOT `master` | 100 of 200 | 98 of 396 |
| + MIGRAD commit of the machine-limit follow-up | 100 of 200 | 96 of 400 |
| + MINOS commit of the follow-up | 200 of 200 | 124 of 400 |

The first two rows were run twice independently. So the follow-up as prepared does not repair the Poisson case, and has to be revised before it is sent. An 8-line change in iminuit (default precision on the minimum before MINOS and contours) restores the old numbers bit for bit; it is a fallback, not the fix.

- **Update paths.** The 6.42 patch branch has 8 of the 17 fixes; a build against it passes the tests, does not fix [#1106](https://github.com/scikit-hep/iminuit/issues/1106) and lets no workaround go. All 17 need `master`, so either the 6.44 release or a snapshot in the standalone repository that iminuit uses. Until 2026-12-17 iminuit pinned ROOT `master` commits, so a snapshot has precedent. The plan for now is the simple one: wait for 6.44.

## Can Minuit2 warnings become Python warnings? 2026-12-30

The question came up in [#1260](https://github.com/scikit-hep/iminuit/pull/1260): can C++ only write to stdout and stderr?

- **No. iminuit already owns the hook.** Minuit2 sends every message to `MnPrint::Impl`, and iminuit defines that function itself in `src/printimpl.cpp`. Today it calls Python's `print`, so `redirect_stdout` and pytest's `capsys` capture the text, but the `warnings` module does not see it. Warnings need `print_level` 1 or more, and errors are printed even at `print_level` 0.
- **A prototype exists** (local branch, not submitted): messages of level warning and error are collected in a thread-local buffer in C++ and emitted as Python warnings after the call, also at `print_level` 0. It costs about 0.6 µs per `migrad()`. Threads, nested fits, exceptions from the cost function, interrupts and pickling hold up in a second, sceptical pass, and the printed output at levels 1 to 4 is byte-identical.
- **It is not ready to be on by default.** In toy fits of models with limits, 5 % of good MIGRAD calls and 6 to 18 % of good MINOS calls warn about intermediate steps. A loop of fits prints one warning per fit, methods that only return their result lose it when a warning is turned into an error, and the cost of a NaN message grows with the number of parameters.
- **For the moved start value there is nothing to pass on:** Minuit2 prints nothing about it at any level, in 6.42 and on `master`. On `master` three places change a start silently: `StartAwayFromLimits`, the transformation for a value on a limit, and `SetLimits` for a value on the new limit. The result of a fit does not record the start it used; the seed is not it, because the seed can move in a line search.
- **Conclusion for [#1260](https://github.com/scikit-hep/iminuit/pull/1260):** a check in Python is needed, also after the Minuit2 update, in a form that warns only for moves larger than the step. A message in Minuit2 would be the lasting design, but a plain warning there is noisy in the same way (42 of 200 second fits, 99 of 200 MINOS calls in a scratch build).

## Review of seven pull requests on 2026-12-24

Each one is 0 commits behind `develop` at `a44b658`. Every pull request was built and installed on its own, and the installed files were compared with its commit before the tests ran.

| Check | Result |
|---|---|
| Tests on macOS arm64, Python 3.14 with all test dependencies | `develop` 1028 pass. Each pull request passes: 1028, and 1030 for #1370 and #1374, which add two tests each |
| Tests on Python 3.11 with NumPy 1.23.2, SciPy and matplotlib | `develop` 909 pass, each pull request 909 or 911 |
| All seven merged together | 1032 and 913 tests pass, and all pre-commit hooks pass |
| Conflicts | Only #1370 with #1371, in one line of `Minuit.scipy`. All other pairs merge cleanly |

**One CI job is red on all seven and says nothing about them.** `test (macos-latest, 3.11, numpy==1.23.2 scipy matplotlib)` never got a machine: the job has no steps and no runner, and is cancelled after 30 to 130 minutes. Other pull requests show the same since 2026-12-22. The second row of the table is that combination, run locally.

| PR | Result |
|---|---|
| [#1366](https://github.com/scikit-hep/iminuit/pull/1366) | `nox -l` loads the new file, and nothing else refers to the removed `python_releases.py`. `maxtest` now uses the newest Python in the classifiers, not the newest on python.org |
| [#1367](https://github.com/scikit-hep/iminuit/pull/1367) | All seven items are right, read against the code. `UnbinnedCost.covariance()` inverts the sum of outer products of the scores; no Hessian enters, so "sandwich estimator" was wrong and the new text is right |
| [#1368](https://github.com/scikit-hep/iminuit/pull/1368) | The error definition and the print level are restored after an exception and after an interrupted MINOS. The context managers cost 0.33 µs more per use. `bar + 1` on a `ProgressBar` now raises; the class is not public and iminuit only uses `bar += 1`. The removed `catch_warnings()` blocks never had a filter |
| [#1369](https://github.com/scikit-hep/iminuit/pull/1369) | A loop over the state: 28 µs to 0.3 µs. `Minuit.params`: 31 µs to 1.6 µs. `migrad()` on a simple function: 62 µs to 30 µs, with one fixed parameter 86 µs to 26 µs (best of 9, Python 3.14). The loop gives the same parameters as indexing, and the iterator stays valid after the state is gone |
| [#1370](https://github.com/scikit-hep/iminuit/pull/1370) | 700 calls of `Minuit.scipy` give the same result as on `develop`: 5 sets of fixed parameters, positional and array calls, the default and 9 named methods, and gradient, Hessian, Hessian-vector product, nonlinear constraint, linear constraint and limits. 650 run and 50 raise the same error on both. The new test also passes on `develop`, it adds coverage |
| [#1371](https://github.com/scikit-hep/iminuit/pull/1371) | Two corner cases change, see below. Everything else is the same in 37 probe calls, and indexing is not slower |
| [#1374](https://github.com/scikit-hep/iminuit/pull/1374) | On `develop`, `cov[[True, False]]` of a 3x3 matrix returns the 1x1 block and a mask of four the 2x2 block. Both raise `IndexError` now, as for `values`. The two new tests fail on `develop`. A NumPy array as mask still takes another path and returns rows; that was so before |

The two corner cases of [#1371](https://github.com/scikit-hep/iminuit/pull/1371):

- **`LeastSquares.loss`.** `case "linear"` compares with `==` before the type is checked. `loss=np.array(["linear"])` is accepted now, where `develop` raises "loss must be str or LossFunction", and a longer array raises NumPy's error about the truth value of an array. `case str("linear"):` keeps the old behaviour.
- **Limits from annotations.** The sequence pattern in `_get_limit` also matches a NumPy array, with NumPy 2.5.5 but not with 1.23.2. `Annotated[float, np.array([0.0, 1.0])]` sets limits with the new NumPy and none with the old one; on `develop` it sets none with both. `case Sequence() if not isinstance(c, (str, bytes)):` keeps the old behaviour.

With both one-line changes on the branch, 1028 tests pass, ruff is clean and the 37 probe calls print what `develop` prints.

## The earlier pull requests

For [#1261](https://github.com/scikit-hep/iminuit/pull/1261), on `develop` at `08f07d8`:

- Four files change: the two workflows, `pyproject.toml` and `version.py`. A changelog section for the next release names Python 3.11 and the new lowest versions of NumPy, SciPy, matplotlib, Numba and PySide6.
- Built from the branch, the tests pass on Python 3.11 (1026 passed, 2 skipped) and Python 3.14 (1027 passed, 1 skipped). `nox -s mintest` with NumPy 1.23.2 passes (623 passed, 209 skipped), and so do all pre-commit hooks.
- With every extra at its new lowest version, one test fails: `test_import_without_warnings`. matplotlib 3.7.0 calls names that the newest pyparsing has deprecated. The import works, only the warning counts as an error in the test. CI does not run this combination.
- `src/iminuit/_parse_version.py` is now used by tests only and could go in a later pull request.

## Review of five pull requests on 2026-12-23

Each one was compared with `develop` at `e08ffe1`. All five merge without conflicts, also all together. The merged state passes 1012 tests on Python 3.13, 898 on Python 3.10 with NumPy 1.21.3 (the macOS job that got no machine in CI), and all pre-commit hooks.

| PR | Result |
|---|---|
| [#1353](https://github.com/scikit-hep/iminuit/pull/1353) | Fixes the bug. One side effect: with `print_level` 1 or more, the warning "result is NaN" is no longer printed in `profile`, `contour`, `draw_profile` and the grid part of `scan`, because these call the cost function outside the new print level block. Three `with` statements repair it |
| [#1354](https://github.com/scikit-hep/iminuit/pull/1354) | Same covariance, and faster (200 parameters: 4.1 ms to 0.02 ms). One regression: the notebook display of an integer or boolean matrix, such as `m.covariance > 0`, raises `UFuncTypeError`. `Matrix.correlation()` divides in place; dividing into a new array repairs it |
| [#1358](https://github.com/scikit-hep/iminuit/pull/1358) | Merged. 224 comparisons of derivatives, keys, plots and text: only the run time in the output differs |
| [#1359](https://github.com/scikit-hep/iminuit/pull/1359) | Merged. 916 comparisons of costs, predictions and copies: identical. Pickles from before and after can be read by both versions |
| [#1360](https://github.com/scikit-hep/iminuit/pull/1360) | Merged. Builds with warnings as errors |

Both repairs were tried on the merged state: tests and hooks pass, and the differences are gone. A direct call of `m.fcn` still prints no NaN warning, which is acceptable.

[#1357](https://github.com/scikit-hep/iminuit/pull/1357) (contributor guide) is merged, too. With the new `cache-keys` in `pyproject.toml`, `uv sync` and `uv run` rebuild after a change in the C++ code, and only then.

## Review of #1361

Merged. [#1361](https://github.com/scikit-hep/iminuit/pull/1361) replaces the loop over the templates by the matrix product `a @ self._templates`. Checked at `a79a9b3`; the later rebase changed no line of `Template`.

- **Results:** the same up to rounding in 432 cost functions and 288 fits. float32 templates get better: the old code multiplied in float32.
- **Speed:** all six rows of its table hold on a Mac with NumPy 2.5.5. A fit with 10 templates and 1000 bins takes 4.4 instead of 6.6 ms.
- **Known limit, accepted:** with NumPy 1.21.3 and 1.26.4 the matrix product uses several OpenBLAS threads from about 10 x 1000 on. On an idle machine that costs little. When other programs use the processor, for example with several fits at once, the threads wait for each other:

| 10 templates, 1000 bins, busy machine | Loop (before) | Matrix product | `np.einsum` |
|---|---|---|---|
| Complete fit, Mac, NumPy 1.21.3 | 10 ms | 1978 ms | 6 ms |
| One product, Linux, NumPy 1.26.4 | 11 µs | 614 µs | 2.3 µs |
| One product, Linux, NumPy 2.4.0 | 9 µs | 1.3 µs | 2.4 µs |

- **If someone reports it:** `np.einsum("i,ij->j", a, self._templates)`, twice. It uses no threads. The tests of `test_cost.py` pass, and fits are about as fast as with the matrix product. NumPy 2.0.2 on a Mac also prints false `RuntimeWarning`s for the matrix product, not for `einsum`.
- **Rare change, acceptable:** one-element arrays as yields raise a `ValueError`.
- **Tests:** 18 of 18 deliberate errors in the code are caught.

## Open items of the review in [#1192](https://github.com/scikit-hep/iminuit/issues/1192)

The issue was closed on 2026-12-23. Item 74 is deferred, item 89 can wait.

The author of the review listed on 2026-12-22 what is left, and is opening the pull requests for it. We do not work on these items in parallel. Nothing on the list is urgent. Checked against `develop` at `e08ffe1`:

| Items | State | Our assessment |
|---|---|---|
| 39 | [#1353](https://github.com/scikit-hep/iminuit/pull/1353) | Agree, a real bug. `print_level` set on one object changes all others, and is lost in another thread. This changes behaviour, so it needs a changelog entry |
| 73 | [#1354](https://github.com/scikit-hep/iminuit/pull/1354) | Agree. Matters only with very many parameters |
| 75, 76, 77 | [#1358](https://github.com/scikit-hep/iminuit/pull/1358) | Agree. We had marked 77 as risky, because the two key functions raise different exceptions. 85 calls with usual and unusual keys give the same results and messages as before |
| 79 | [#1359](https://github.com/scikit-hep/iminuit/pull/1359) | Agree. 916 results are identical |
| 71 | [#1361](https://github.com/scikit-hep/iminuit/pull/1361) for the `Template` part, merged | The other part, storing log(n), halves the time of the chi2 loop for 10,000 bins with numba (75 to 36 µs). Its author does not want it: counts may be changed in place, and a stored value would then be wrong. We had missed that |
| 74 | Open, a contributor has offered to do it | Agree. Starting each point from the last result needed 14 % and 30 % fewer calls in two tests, with the same profile |
| 80 | [#1360](https://github.com/scikit-hep/iminuit/pull/1360) | Agree |
| 86, 87, 89 | Open | Small clean-up. 87 is import sorting: do it when no other pull request is open, because it touches most files |
| 48, 72 | Dropped by the author | Agree. 72 improves with a later pybind11 |

Not on that list, but on [ours](ideas.md#what-is-left-checked-on-2026-12-22): contours at 8 sigma or more, limits lost with string annotations, `precision` in some paths, and `copy.copy(m)`.

## iminuit issues: 9 open

Two are new, opened on 2026-12-23 within seconds by the same reporter, each with a reproducer, a proposed fix and the offer of a pull request. Both are checked on `develop` at `a44b658`, macOS arm64, Python 3.14.

**[#1372](https://github.com/scikit-hep/iminuit/issues/1372), `ExtendedUnbinnedNLL.fisher_information()` and `covariance()`: confirmed.** The pointwise scores of the extended likelihood subtract the gradient of the integral, divided by the number of events, from each score. Their sum is right, so the gradient is right. The sum of their outer products loses the term of the Poisson count.

| Variance of the normalization, 1000 events | Value |
|---|---|
| HESSE | 999.94 |
| `cost.covariance()` on `develop` | 9.9e11 |
| With the scores of the proposed fix | 999.94 |

Over 300 samples the fitted normalization has a variance of 1028. HESSE and the proposed scores estimate 1003 on average, `develop` 2.8e12 (median). The variances of the shape parameters are the same before and after, the proposed gradient is the one of `develop` written out, and `UnbinnedNLL` is not affected.

**[#1373](https://github.com/scikit-hep/iminuit/issues/1373), `NormalConstraint` with one name for a vector: confirmed in part.**

| `NormalConstraint("par", (1.0, 2.0), ...)` | Value | Gradient | Fit |
|---|---|---|---|
| 2D covariance | raises `ValueError` | raises `ValueError` | raises `ValueError` |
| 1D errors | right | shape (1, 2) in place of (2,) | runs and is valid |
| Two names, 2D covariance | right | right | |

The report says that the fit with 1D errors fails inside Minuit2. Here it runs. The shape of the gradient is wrong as reported.

The other seven:

[#1257](https://github.com/scikit-hep/iminuit/issues/1257) (release) was closed on 2026-12-23: 2.34.0 is out, and what is left of it lives in [#1261](https://github.com/scikit-hep/iminuit/pull/1261). [#1351](https://github.com/scikit-hep/iminuit/issues/1351) is the reminder to update the bundled Minuit2 when the upstream fixes are in a ROOT release; it has one update comment and no replies. The others: [#1296](https://github.com/scikit-hep/iminuit/issues/1296) (licence header), [#1115](https://github.com/scikit-hep/iminuit/issues/1115) (custom integrator), [#1106](https://github.com/scikit-hep/iminuit/issues/1106) (huge limits), [#981](https://github.com/scikit-hep/iminuit/issues/981) (keyword-only), [#695](https://github.com/scikit-hep/iminuit/issues/695) (MCMC tutorial) and [#309](https://github.com/scikit-hep/iminuit/issues/309) (JOSS paper). Closed since 2026-12-20: [#1311](https://github.com/scikit-hep/iminuit/issues/1311), [#1297](https://github.com/scikit-hep/iminuit/issues/1297), [#1243](https://github.com/scikit-hep/iminuit/issues/1243), [#1192](https://github.com/scikit-hep/iminuit/issues/1192), [#982](https://github.com/scikit-hep/iminuit/issues/982), [#718](https://github.com/scikit-hep/iminuit/issues/718), [#661](https://github.com/scikit-hep/iminuit/issues/661) and [#660](https://github.com/scikit-hep/iminuit/issues/660). The assessments are in the [older table](#issues-14-open).

## Release review on 2026-12-20

The [release discussion](https://github.com/scikit-hep/iminuit/issues/1257#issuecomment-7877088210)
targets Monday evening. These results use [`develop` at 382dc9c](https://github.com/scikit-hep/iminuit/commit/382dc9c54cd93ac9aa3e250bfe1020241637b0a4).

- [#1306](https://github.com/scikit-hep/iminuit/pull/1306) adds the 100% statement coverage gate.
  [#1307](https://github.com/scikit-hep/iminuit/pull/1307) implements yield gradients for histogram templates.
  [#1308](https://github.com/scikit-hep/iminuit/pull/1308) collects the release notes.
  [#1309](https://github.com/scikit-hep/iminuit/pull/1309) shows how to fit a JAX pytree and
  [#1310](https://github.com/scikit-hep/iminuit/pull/1310) grouped downstream projects by field (merged after the snapshot).
- [#1216](https://github.com/scikit-hep/iminuit/pull/1216) speeds up the bare import by about 27 ms on
  one Apple silicon machine. The first fit loads NumPy and has similar timings with either version.
  Two import orders leave a module in place of the public `minimize` function.
  [Reproducer and timing method](checks/imports/).
- [#1299](https://github.com/scikit-hep/iminuit/pull/1299), [#1300](https://github.com/scikit-hep/iminuit/pull/1300),
  [#1301](https://github.com/scikit-hep/iminuit/pull/1301) and [#1302](https://github.com/scikit-hep/iminuit/pull/1302)
  merged. The extra change in #1301 handles a mask selecting no data.
- [#1298](https://github.com/scikit-hep/iminuit/pull/1298) now shows how to install the build requirements.
  [#1304](https://github.com/scikit-hep/iminuit/pull/1304) keeps unrelated figures intact during widget redraws.
  It includes the first-slider fix from [#1198](https://github.com/scikit-hep/iminuit/pull/1198).
  Combining these two pending changes with [#1283](https://github.com/scikit-hep/iminuit/pull/1283),
  [#1292](https://github.com/scikit-hep/iminuit/pull/1292) and [#1303](https://github.com/scikit-hep/iminuit/pull/1303)
  gave 942 passes and three skips on macOS with Python 3.13.
- [#1260](https://github.com/scikit-hep/iminuit/pull/1260) should explain the
  [inward displacement](https://christophdeil.com/minuit-checks/limits/) and name the effective start.
  Even a representable number like 1.5 can be moved by the guard. Starting exactly at a bound is common.
- [#1272](https://github.com/scikit-hep/iminuit/pull/1272) needs fixes. In `0421afa`, a keyword-only
  function with `**kwargs` and reordered explicit names can silently attach an annotated bound to the wrong parameter.
  Keyword-only second derivatives and pickling objects with a gradient also need attention.
- [#1305](https://github.com/scikit-hep/iminuit/pull/1305) needs migration guidance if included in a release.
  The replacements are `jacobi.propagate`, `f._parameters` and `bins`.
- [#1126](https://github.com/scikit-hep/iminuit/pull/1126) closed. The integration question remains in
  [#1115](https://github.com/scikit-hep/iminuit/issues/1115).
- [#718](https://github.com/scikit-hep/iminuit/issues/718) already has a working example in the
  [benchmark guide](https://scikit-hep.org/iminuit/benchmark.html). In the issue's manual split,
  `len(x) // 8` loses the final observations if the length is not divisible by eight. Use slice boundaries
  `i * len(x) // 8` and `(i + 1) * len(x) // 8` to include every observation.

## Earlier snapshot

State of 2026-12-20, 03:00 CET, against `develop` at [`29e8c2f`](https://github.com/scikit-hep/iminuit/commit/29e8c2f).

How this was checked: `develop` was built and passes 915 tests (macOS, Python 3.14). Every open pull request was merged into a scratch copy of it and tested
there, alone and all together (956 passing tests with all of them, including the eight branches of the night to 2026-12-20). New reviews and comments were read, and the suggestions in them were tried out.

## Pull requests: 16 open

Merged on 2026-12-17 and 2026-12-18: 21, among them [#1175](https://github.com/scikit-hep/iminuit/pull/1175) (no sorting before the sum in `UnbinnedNLL`, [large fits 5 to 6 times faster](benchmarks.md#unbinned-fits-became-slower), details in [summation.md](summation.md)).
Merged on 2026-12-19: [#1242](https://github.com/scikit-hep/iminuit/pull/1242), [#1273](https://github.com/scikit-hep/iminuit/pull/1273), [#1274](https://github.com/scikit-hep/iminuit/pull/1274), [#1275](https://github.com/scikit-hep/iminuit/pull/1275), [#1277](https://github.com/scikit-hep/iminuit/pull/1277), [#1278](https://github.com/scikit-hep/iminuit/pull/1278), [#1279](https://github.com/scikit-hep/iminuit/pull/1279), [#1280](https://github.com/scikit-hep/iminuit/pull/1280), [#1281](https://github.com/scikit-hep/iminuit/pull/1281), [#1282](https://github.com/scikit-hep/iminuit/pull/1282), [#1284](https://github.com/scikit-hep/iminuit/pull/1284), [#1285](https://github.com/scikit-hep/iminuit/pull/1285), [#1287](https://github.com/scikit-hep/iminuit/pull/1287), [#1289](https://github.com/scikit-hep/iminuit/pull/1289), [#1290](https://github.com/scikit-hep/iminuit/pull/1290), [#1291](https://github.com/scikit-hep/iminuit/pull/1291), [#1293](https://github.com/scikit-hep/iminuit/pull/1293), [#1294](https://github.com/scikit-hep/iminuit/pull/1294) and [#1295](https://github.com/scikit-hep/iminuit/pull/1295). That is 19, and 40 since 2026-12-17.
Merged in the night to 2026-12-20: [#1286](https://github.com/scikit-hep/iminuit/pull/1286), [#1288](https://github.com/scikit-hep/iminuit/pull/1288) and [#1276](https://github.com/scikit-hep/iminuit/pull/1276). [#1267](https://github.com/scikit-hep/iminuit/pull/1267) was closed in favour of the docs-only [#1298](https://github.com/scikit-hep/iminuit/pull/1298).

### From contributors

| PR | Lines | What it does | State on 2026-12-19 | Next step |
|---|---|---|---|---|
| [#1260](https://github.com/scikit-hep/iminuit/pull/1260) | +59 | Warns when `migrad` or `simplex` move a start value away from a two-sided limit | Ready for review since 2026-12-18, CI green, merges cleanly. Checked here: it warns exactly where Minuit2 moves the value (upper limits of 10⁹ and 10¹² in the example of [#1106](https://github.com/scikit-hep/iminuit/issues/1106)). The last commit also warns for a start exactly on a limit, which is common: 11 warnings in iminuit's own tests, among them `iminuit.minimize` with `x0` on a bound and the Qt widget. There the value moves by 10⁻⁶ of the range and the text ("too close to be represented") does not fit | Ask to warn only for starts strictly inside the limits, or to keep the tests free of warnings. Merge is independent of the Minuit2 fix, because the minimizers keep moving their start |
| [#1272](https://github.com/scikit-hep/iminuit/pull/1272) (draft) | +210 | Cost functions with keyword-only parameters or `**kwargs` ([#981](https://github.com/scikit-hep/iminuit/issues/981)) | The three findings of 2026-12-18 are fixed: attributes of a cost object are passed on (`ndof` 3 instead of NaN, `grad` used, `visualize` found), wrong names raise at once, coverage is back. 912 tests pass on today's `develop` after resolving one conflict (both sides added a test at the end of `tests/test_util.py`). Pickle, deep copy, `hesse` and `minos` work; gradient calls are the same as for a positional cost function. No documentation yet, and no answer yet on the design from the maintainer who asked for the feature | Author: merge `develop`, add a note to the `Minuit` docstring, mark as ready. Then review; rather after the release |
| [#1216](https://github.com/scikit-hep/iminuit/pull/1216) | +65 | Lazy imports | On hold since September: PySide6 breaks with the lazy imports of Python 3.15. New conflict in `_repr_html.py` | Wait for PySide6; its author rebases |
| [#1198](https://github.com/scikit-hep/iminuit/pull/1198) (draft) | +19 −24 | First slider move after a fit in the notebook widget. Items 47, 48 and the rest of 45 touch the same lines and wait for it | Conflict in `ipywidget.py`. Its author was asked on 2026-12-19 whether they want to finish it. Checked here: the bug still exists on `develop` (the test of the pull request fails there), and a rebased copy of the commit merges cleanly and passes all 904 tests | Wait for the answer; the rebased commit is ready |
| [#1126](https://github.com/scikit-hep/iminuit/pull/1126) | +582 −26 | Custom integrators for PDFs | Conflicts in `cost.py` and its tests. Labelled "needs decision" on 2026-12-18; a maintainer wants to think about a smaller variant (Romberg or Simpson in the existing code) | Not for this release |

### From this review

| PR | Lines | What it does | State on 2026-12-20 | Next step |
|---|---|---|---|---|
| [#1292](https://github.com/scikit-hep/iminuit/pull/1292) | +108 −125 | The module hiding helper leaves the package and becomes a pytest fixture (item 54), [background](module-hiding.md) | Conflict resolved on 2026-12-19 by merging `develop` into the branch (commit `3cfda8e`). The coverage check fails by 0.003 points only because 37 covered lines leave the package. A review was requested | Wait for the review |
| [#1283](https://github.com/scikit-hep/iminuit/pull/1283) | +41 | FAQ: an own integration rule for a binned fit, as an answer to [#1115](https://github.com/scikit-hep/iminuit/issues/1115) without new code | No review yet, a reviewer is assigned | Wait for the review |
| [#1261](https://github.com/scikit-hep/iminuit/pull/1261) | +15 −33 | Python 3.11 or newer | Decided on 2026-12-18 | Merge right after the release |
| [#1298](https://github.com/scikit-hep/iminuit/pull/1298) | +8 | Contributor guide: an editable install without build isolation, so that editors find the C++ headers. Replaces [#1267](https://github.com/scikit-hep/iminuit/pull/1267) | Opened on 2026-12-20. The commands were run in fresh copies with `pip` and `uv pip`: all include paths in `compile_commands.json` exist and clangd reports no errors in the 24 C++ files | Needs an approval from another maintainer |
| [#1299](https://github.com/scikit-hep/iminuit/pull/1299) | +15 −4 | `minimize(jac="2-point")` raises a `ValueError`, not a bare `AssertionError`; `hess_inv` is NaN and no longer a matrix of ones when there is no covariance (item 37) | Opened on 2026-12-20. Two tests fail without it, 916 pass | Same |
| [#1300](https://github.com/scikit-hep/iminuit/pull/1300) | +91 −5 | Clear errors for an unknown name in `make_with_signature` and for a boolean mask of the wrong length; a slice of `Minuit.params` stays a `Params` (item 40) | Opened on 2026-12-20. Three tests fail without it, 918 pass. A mask that is too long was silently cut off and is an error now | Same |
| [#1301](https://github.com/scikit-hep/iminuit/pull/1301) | +61 −4 | Weighted histogram without filled bins, `visualize` with a mask, scalar model output, attribute error of `iminuit.cost` (item 40) | Opened on 2026-12-20. Five test cases fail without it, 920 pass | Same |
| [#1302](https://github.com/scikit-hep/iminuit/pull/1302) | +65 −1 | `minos()` with all parameters fixed, counters for g2 and Hessian calls after `minos()`, start value that is not a number (item 40) | Opened on 2026-12-20. Nine test cases fail without it, 924 pass | Same |

Also opened on 2026-12-20, both waiting for an approval: [#1303](https://github.com/scikit-hep/iminuit/pull/1303) (Qt widget: the pyplot figure is closed with the widget, `_block_signals` restores the previous
state; items 47 and 48; three tests fail without it) and [#1304](https://github.com/scikit-hep/iminuit/pull/1304) (notebook widget: the commit of [#1198](https://github.com/scikit-hep/iminuit/pull/1198) with its author unchanged, then min/max boxes
rounded outwards and the figure cleared before each draw; items 45 and 47; eight test cases fail without it).

Opened last on 2026-12-20, also waiting for an approval: [#1305](https://github.com/scikit-hep/iminuit/pull/1305).

| PR | Lines | What it does | Checked |
|---|---|---|---|
| [#1305](https://github.com/scikit-hep/iminuit/pull/1305) | +11 −306 | Removes `util.propagate` (deprecated since v2.11.1, March 2022), `util.make_func_code` and the keyword `nbins` of `UnbinnedCost.visualize` (both since v2.22.0, June 2023), and with them the helper module `_deprecated.py`. Settles item 28 by deletion | 906 tests pass. Merges cleanly with every open pull request of this review; 933 tests pass with all of them together |

Two points of item 48 are left unchanged in both widgets. The `warnings.catch_warnings()` block without a filter is not a no-op: it makes a warning
of the plot function come out on every redraw, which fits the notebook widget, whose output is cleared on every redraw. And `raise_on_exception=True`
raises from the first draw and under pytest; later redraws run in Qt slots or in an output widget, which catch the exception.

**Deprecation helper.** `src/iminuit/_deprecated.py` had 53 lines and three users. `deprecated_parameter` was used once, for `nbins` → `bins` in
`UnbinnedCost.visualize`; `deprecated` for `util.propagate` and `util.make_func_code`. Decided on 2026-12-20: remove all three and the helper.
Use on GitHub, from a code search: `from iminuit.util import make_func_code` is in about 80 files of 63 repositories, mostly course material and
analysis scripts; two have more than 20 stars, with last commits in 2019 and 2020. `from iminuit.util import propagate` is in 6 files. No call of
`visualize` with `nbins` in the [245 downstream repositories](slots-downstream.md). For future deprecations the standard library has
`warnings.deprecated` from Python 3.13 on (backport: `typing_extensions.deprecated`); [pyDeprecate](https://borda.github.io/pyDeprecate/) also handles
renamed arguments. The renamed names of item 81 (`BarlowBeestonLite`, `barlow_beeston_lite_chi2_*`, `multinominal_chi2`, `method="hpd"`, since
v2.17.0, September 2022) are still there; they are not used in any of the 245.

**Coverage.** Tracked in [#1297](https://github.com/scikit-hep/iminuit/issues/1297), for later. CI reports 13 of 4048 lines as not covered (99.68 %). Ten are in `Minuit.__init__` (`g2` and `hessian` given as `True`, `False` or with a wrong
type), one each in the text output (`Ng2`), the soft L1 cost for an infinite residual, and `MaskedCostWithPulls._ndata`. A handful of tests would bring
it to 100 %, and then removing covered code no longer lowers the number.

### The moved start value: [#1106](https://github.com/scikit-hep/iminuit/issues/1106) and [#1260](https://github.com/scikit-hep/iminuit/pull/1260)

Minuit2 maps every value that is closer than 1.5·10⁻⁸ of the range to a two-sided limit onto one point, 9.5·10⁻⁷ of the range inside.
For the start of a minimizer this helps: without it `migrad` accepts a wrong minimum about twice as often (4.1–5.5 % instead of 2.4–2.8 % of 3000 random fits that start there).
For everything else it is a bug: `hesse()` alone evaluates the function at 954 instead of 1.5 in the example of the issue, and `scipy()` reports a minimum at 0.00095 instead of 6·10⁻⁸.

A fix for Minuit2 was submitted on 2026-12-18 as [root-project/root#24707](https://github.com/root-project/root/pull/24707): the transformation keeps small distances to the limits, and only the minimizers move their start.
With it `hesse()` stays at 1.5, the minimizers start where they started before, the 14 standalone tests and 14 unit tests of Minuit2 pass on macOS and Linux, and iminuit passes its 828 tests.
A value exactly on a limit is still evaluated slightly inside.
An independent review of the fix found a regression for a start exactly on a limit; it is fixed and covered by a test.

**The draft had three relevant CI failures.** The new formulas change rounding in the outer half of the interval. Two RooFit tests failed. A [narrower formula](minuit2-limits.md) keeps existing arithmetic outside the old guard band. It passed all 141 active cases in the two RooFit files on Linux. The draft passed 139. A separate Intel macOS failure comes from comparing different sine overloads at very large angles. A [same-precision test](patches/root/two-sided/ci.md) passed a Linux x87 reproduction without relaxing the tolerance. The draft remains unchanged pending review. Full ROOT CI and Intel macOS still need verification.

**Checked again on 2026-12-22**, iminuit `develop` with Minuit2 from ROOT `master` (`ba4b294`), without and with #24707. Limits (0, 10⁹), start 1.5, minimum at 3:

| | first call, without | first call, with | result without | result with |
|---|---:|---:|---|---|
| `hesse` | 953.67 | 1.5 | error at the wrong point | error at 1.5 |
| `scipy` | 1.5 | 1.5 | 953.67, invalid | 3, valid |
| `migrad` | 953.67 | 953.67 | 3.0003, valid | 3.0003, valid |

iminuit's tests pass with it (800 passed, 120 skipped for optional packages). In 2,400 one-parameter fits with upper limits from 10³ to 10¹², MIGRAD succeeds equally often: all fits up to 10¹⁰, 317 and 315 of 400 at 10¹¹, 136 of 400 at 10¹². No fit was valid but wrong. So limits wider than about 10¹⁰ times the scale of the parameter stay a problem with the fix.

### Prepared and tested, not submitted

State of 2026-12-19. Everything submitted on 2026-12-18 is listed above or merged.

| What | State |
|---|---|
| Suggestion from the review of [#1276](https://github.com/scikit-hep/iminuit/pull/1276) | Applied in a scratch copy: same results, 904 tests pass. Not pushed; can be accepted on GitHub |
| Rebased commit of [#1198](https://github.com/scikit-hep/iminuit/pull/1198) (local branch `widget-slider-rebase`) | Merges cleanly into today's `develop`, 904 tests pass, its test fails without the change |
| `asy-zero-prediction` (+25 −1), `asy-parametric-zero-mean` (+49 −1) | Two alternatives for `Template(method="asy")` with a zero prediction, follow-up to [#1231](https://github.com/scikit-hep/iminuit/pull/1231). Tested on 2026-12-17 only |
| `docs-wide-parameter-limits` (+13) | FAQ on very wide limits. Revise after the Minuit2 fix |
| Narrow Minuit2 fix | Prototype outside of any repository, see [minuit2-limits.md](minuit2-limits.md) |

Four older branches need a rebase before they can be judged (`partial-signature`, `covariance-cast-check`, `validate-covariance-cast`, `observe-python-g2-callback`).

### Asserts: later, in their own pull requests

Asserts in the library are handled separately and later. Details are in [ideas](ideas.md#3-no-assert-in-library-code).

## Issues: 14 open

| Issue | Opened | Topic | Assessment | Next step |
|---|---|---|---|---|
| [#1297](https://github.com/scikit-hep/iminuit/issues/1297) | 2026-12-19 | Improve test coverage | Opened as a reminder after the review of [#1292](https://github.com/scikit-hep/iminuit/pull/1292): reach 100 % and exclude what cannot be covered, so that the check stays stable. 13 lines are not covered today, see [above](#from-this-review) | A test-only pull request |
| [#1296](https://github.com/scikit-hep/iminuit/issues/1296) | 2026-12-18 | Licence header in `pdg_format.py` and its test file | Two files carry a BSD 2-Clause text from 2020, all others fall under the MIT licence of the repository. No answer yet | Wait for the answer of the author of the header; not needed for the release |
| [#1257](https://github.com/scikit-hep/iminuit/issues/1257) | 2026-12-15 | Release planning | Active. Open point: a change of `pyproject.toml` starts the full wheel build with more than 50 jobs | [#1175](https://github.com/scikit-hep/iminuit/issues/1175) is merged. Left before the release: the approved pull requests, then one pull request that raises the version and fills the changelog (47 commits since 2.33.0). Plan: keep merging and fixing for a few days, release around Monday, 2026-12-21 |
| [#1243](https://github.com/scikit-hep/iminuit/issues/1243) | 2026-12-06 | Analytic gradient for `cost.Template` | Good proposal with derivation and numbers (up to 5 times fewer calls). `Template` is the only cost function without a gradient | Invite a pull request |
| [#1192](https://github.com/scikit-hep/iminuit/issues/1192) | 2026-09-08 | Review with 91 items | Most items are merged now, see [below](#status-of-the-review-in-1192) | Post the status; close it when the four open pull requests are merged and the optional rest has a new home |
| [#1115](https://github.com/scikit-hep/iminuit/issues/1115) | 2025-10-30 | Custom integrator | A maintainer wants the feature, but not as in [#1126](https://github.com/scikit-hep/iminuit/issues/1126). The branch `docs-custom-bin-integration` shows in the FAQ how to do it today with an own `scaled_cdf` | Wait for the maintainers' answer in the pull request |
| [#1106](https://github.com/scikit-hep/iminuit/issues/1106) | 2025-08-26 | Huge limits move the start value | Confirmed. Comes from the variable transformation in Minuit2. A user wrote that the value should never move | Fix in Minuit2 is [submitted](#the-moved-start-value-1106-and-1260): [root-project/root#24707](https://github.com/root-project/root/pull/24707). It reaches iminuit with the next update of the bundled Minuit2 |
| [#982](https://github.com/scikit-hep/iminuit/issues/982) | 2024-04-05 | Arrays of different sizes as arguments | Still not possible. The discussion ended with "not a good fit" | Close, with a short FAQ example on packing parameters into one array |
| [#981](https://github.com/scikit-hep/iminuit/issues/981) | 2024-04-02 | Keyword-only cost functions | Still fails on `develop`: `def cost(*, a, b)` gives "a is not one of the parameters []" | The draft [#1272](https://github.com/scikit-hep/iminuit/pull/1272) implements it and works in the checks of 2026-12-19 |
| [#718](https://github.com/scikit-hep/iminuit/issues/718) | 2022-03-03 | Parallel computation | Documented on the benchmark page; works with numba | Add the [note on threads](benchmarks.md#parallel-fits), then close |
| [#695](https://github.com/scikit-hep/iminuit/issues/695) | 2021-10-25 | Tutorial on MCMC | No activity since 2021 | Close unless somebody wants to write it |
| [#661](https://github.com/scikit-hep/iminuit/issues/661) | 2021-06-04 | Global Bayesian optimization | Asked again on 2026-12-18. First answer: no features that no user asked for | Close if nobody objects |
| [#660](https://github.com/scikit-hep/iminuit/issues/660) | 2021-06-04 | nlopt | Same as [#661](https://github.com/scikit-hep/iminuit/issues/661). An interface to register minimizers was suggested as the alternative | Close if nobody objects |
| [#309](https://github.com/scikit-hep/iminuit/issues/309) | 2018-09-11 | JOSS paper | No activity since 2021 | Decide: write it or close |

Closed on 2026-12-18 with an answer: [#1142](https://github.com/scikit-hep/iminuit/issues/1142) (link to the new FAQ entry) and [#1041](https://github.com/scikit-hep/iminuit/issues/1041). [#1250](https://github.com/scikit-hep/iminuit/issues/1250) was closed on 2026-12-17.
Closed on 2026-12-19 by merged pull requests: [#746](https://github.com/scikit-hep/iminuit/issues/746) ([#1280](https://github.com/scikit-hep/iminuit/pull/1280)) and [#639](https://github.com/scikit-hep/iminuit/issues/639) ([#1279](https://github.com/scikit-hep/iminuit/pull/1279)).
With the suggestions above, 7 more issues could be closed soon: [#1106](https://github.com/scikit-hep/iminuit/issues/1106), [#982](https://github.com/scikit-hep/iminuit/issues/982), [#981](https://github.com/scikit-hep/iminuit/issues/981), [#718](https://github.com/scikit-hep/iminuit/issues/718), [#661](https://github.com/scikit-hep/iminuit/issues/661), [#660](https://github.com/scikit-hep/iminuit/issues/660) and [#695](https://github.com/scikit-hep/iminuit/issues/695).

## Status of the review in [#1192](https://github.com/scikit-hep/iminuit/issues/1192)

State of 2026-12-20, 03:00 CET. The issue marks 39 of its 91 items as done. The other 52 were checked again on `develop` at `29e8c2f`.

| Group | Items | Count |
|---|---|---|
| Done since the issue was last updated | 14 ([#1231](https://github.com/scikit-hep/iminuit/pull/1231)), 19 ([#1289](https://github.com/scikit-hep/iminuit/pull/1289)), 23 ([#1291](https://github.com/scikit-hep/iminuit/pull/1291)), 25 ([#1284](https://github.com/scikit-hep/iminuit/pull/1284)), 26 ([#1285](https://github.com/scikit-hep/iminuit/pull/1285)), 27 ([#1286](https://github.com/scikit-hep/iminuit/pull/1286)), 29 and 32 ([#1273](https://github.com/scikit-hep/iminuit/pull/1273)), 30 and 34 ([#1274](https://github.com/scikit-hep/iminuit/pull/1274)), 31 ([#1293](https://github.com/scikit-hep/iminuit/pull/1293)), 35 ([#1287](https://github.com/scikit-hep/iminuit/pull/1287)), 36 ([#1223](https://github.com/scikit-hep/iminuit/pull/1223)), 46 ([#1275](https://github.com/scikit-hep/iminuit/pull/1275)), 49–51 ([#1247](https://github.com/scikit-hep/iminuit/pull/1247)), 52 ([#1254](https://github.com/scikit-hep/iminuit/pull/1254)), 53 ([#1281](https://github.com/scikit-hep/iminuit/pull/1281)), 55 ([#1278](https://github.com/scikit-hep/iminuit/pull/1278)), 59 ([#1294](https://github.com/scikit-hep/iminuit/pull/1294)), 66 and 85 ([#1263](https://github.com/scikit-hep/iminuit/pull/1263), [#1264](https://github.com/scikit-hep/iminuit/pull/1264)), 78 ([#1288](https://github.com/scikit-hep/iminuit/pull/1288)), 88 (Python 3.9 is dropped). 33 no longer happens | 26 |
| In open pull requests | 28 ([#1305](https://github.com/scikit-hep/iminuit/pull/1305)), 37 ([#1299](https://github.com/scikit-hep/iminuit/pull/1299)), 40 ([#1300](https://github.com/scikit-hep/iminuit/pull/1300), [#1301](https://github.com/scikit-hep/iminuit/pull/1301), [#1302](https://github.com/scikit-hep/iminuit/pull/1302)), 45 ([#1290](https://github.com/scikit-hep/iminuit/pull/1290) merged, rest in [#1304](https://github.com/scikit-hep/iminuit/pull/1304)), 47 ([#1303](https://github.com/scikit-hep/iminuit/pull/1303), [#1304](https://github.com/scikit-hep/iminuit/pull/1304)), 48 ([#1303](https://github.com/scikit-hep/iminuit/pull/1303)), 54 ([#1292](https://github.com/scikit-hep/iminuit/pull/1292)) | 7 |
| Partly done | 39, 80, 81, 84, 86, 87, 89 | 7 |
| Not started | 71–74 (performance), 75–77, 79, 82, 83, 90, 91 (cleanup) | 12 |

Every item that describes wrong behaviour is merged or has an open pull request. What is left changes no result.

What "partly done" means, checked on `develop`:

| Item | Done | Left |
|---|---|---|
| 39 | The static methods of `MnPrint` are bound as static methods | `print_level` is per thread: set in the main thread, a worker thread reads 0 |
| 80 | The dead code named in the item is gone ([#1266](https://github.com/scikit-hep/iminuit/pull/1266)) | `fcn.hpp` has no include guard |
| 81 | The keyword `nbins` goes with [#1305](https://github.com/scikit-hep/iminuit/pull/1305) | The renamed names of 2022 (`BarlowBeestonLite`, `barlow_beeston_lite_chi2_*`, `multinominal_chi2`, `method="hpd"`) |
| 84 | The typo in the noxfile ([#1294](https://github.com/scikit-hep/iminuit/pull/1294)) | The other points on the noxfile were not checked again |
| 86 | No `super(Class, self)` is left | `MErrors(OrderedDict)`, `__slots__ = "value"` |
| 87 | More ruff rules are enabled ([#1263](https://github.com/scikit-hep/iminuit/pull/1263)) | Ten rule groups are still ignored with a TODO |
| 89 | mypy runs with numpy | `cmake-format` is still used |

Two points of item 48 are left as they are on purpose, see [above](#from-this-review). From item 40, the name length mismatch no longer happens, and
`hide_modules("numba")` hiding `numba_stats` goes away with [#1292](https://github.com/scikit-hep/iminuit/pull/1292).
