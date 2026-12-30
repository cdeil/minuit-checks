# Where things stand and what comes next

State of 2026-12-31, shortly after midnight. This page is the handover: what is prepared, where it lives, and in which order to continue. The [overview](overview.md) has the detail behind each line.

## ROOT Minuit2: all 17 pull requests are merged, four branches wait locally

All four sit in the local ROOT clone on `11a9e1b`. No commit touched Minuit2 on `master` since, so each rebase is a no-op. Nothing is submitted.

| Branch | What it does | State | Before it is sent |
|---|---|---|---|
| `edm-machine-limit` (`3ff1319`) | MIGRAD continues once where it stops at the machine limit and then rejects the minimum | Ready. The reviewer of #24774 asked for it | Send it alone. Say in the text that MINOS results change too, through its inner minimizations |
| `minos-machine-limit` (`cb7cb89`) | On top: MINOS uses a minimization that ends at the machine limit, under three conditions | **Not ready** | A second check found five cases where it returns a wrong interval as valid, and it repairs only 124 of 400 MINOS errors of a Poisson fit. Tighten and re-measure, or drop |
| `edm-goal` (`e057255`) | MIGRAD stores its EDM goal, so that `MnHesse` can judge its EDM | Ready, one design point open | Decide whether `SetErrorDef` rescales the goal ([3-line variant](patches/audit-2026-12-30/root-edm-goal-rescale.patch)). Say that an explicit HESSE then turns some valid minima invalid |
| `edm-of-seed` (`4b886e2`) | A fit that returns its seed no longer reports the function value as EDM | One guard and one check missing | Keep a minimum with a NaN function value invalid, with a test. Run the RooFit test on Linux x86-64 |

**The open problem that matters most:** since our own #24774, MINOS and contours fail for fits that set a precision. With `precision = 1e-7` on single-precision cost functions, valid MINOS errors fall from 379 to 98 of 396 for a Poisson likelihood. No branch repairs it. It is in ROOT `master` only. It has to be solved before the release candidate of ROOT 6.44, which is due in late April 2027 (6.44 itself in late May). [Numbers](overview.md#iminuit-on-minuit2-from-root-master-2026-12-30).

**Plan for the releases:** get everything into ROOT `master` by about March 2027, then update iminuit's Minuit2 from the 6.44 tag. The 6.42 patch releases have only 8 of the 17 fixes.

Further candidates for ROOT, each reproduced on `master` on 2026-12-30, none with a finished branch:

| Candidate | What is wrong | Material |
|---|---|---|
| `MnHesse` on a minimum counts MIGRAD's calls against its own limit | 90 of 180 valid fits lose validity and covariance after 3 calls. C++ and RooFit callers, not iminuit | [prototype](patches/audit-2026-12-30/root-hesse-own-calls.patch), after `edm-goal` |
| Contours | One of 8 contour points sits on a saddle at 1.56 `Up`; a contour cut by limits reports 186 calls and makes 206 | [start fallback](patches/audit-2026-12-30/root-contour-start-fallback.patch), [count](patches/root/contours/) |
| Thresholds that depend on units | In large units, and after a refit in small units, MIGRAD stays at its start and calls it valid | [scaling](patches/root/scaling/) |
| Fixed parameter outside its limits | Reported at the limit, function evaluated outside | one line, no patch yet |
| A message when a start value is moved | Minuit2 says nothing at any print level | [patch](patches/audit-2026-12-30/root-start-away-warning.patch); as it is, it also fires on refits and inside MINOS |
| Three additions to the interface | Restore a state, build a minimum from a state, comparison operators | [interface](patches/root/interface/), after `edm-goal` |

Deliberately not now, because each loses good fits or returns wrong results as valid: the inward check, the retry, the HESSE spacing and resolution changes, the coordinates experiment, and the seed patch of the scaling folder.

## iminuit

State of 2026-12-31, 00:30 CET, `develop` at `f0bc3d3`.

| What | State |
|---|---|
| Merged on 2026-12-30 and in the night after | #1366 to #1371, #1374 to #1378, and #1382, which repairs CI for NumPy 2.6. Twelve in all |
| Our open pull requests | #1381 (license headers, closes #1296) and #1380 (no upload to Coveralls), both green and waiting for a review. #1328 (draft, benchmarks) |
| #1379 (`Template` near the Poisson limit) | `develop` merged in and a fix pushed on 2026-12-31, see below. The tests and the coverage job pass, approval prepared. Its squash title needs `fix:` |
| #1260 (warning for a moved start value) | Needs changes from its author and a decision on the rule: warn only for moves larger than the step; coverage job; rebase |
| #1272 (keyword-only cost functions) | Conflicts with `develop`, waits for its author |
| Comment prepared, not posted | #1351: 17 merged, 8 on the patch branch; correct the two items that the trial showed to be wrong |

**A re-run does not pick up a fix on `develop`.** GitHub tests a pull request on a merge commit of its head with the base, and a re-run uses the merge commit of the first run. Checked on [#1381](https://github.com/scikit-hep/iminuit/pull/1381): the re-run after the merge of [#1382](https://github.com/scikit-hep/iminuit/pull/1382) checked out the merge with the old `develop` and failed in the same four tests. A branch needs a new commit: `develop` merged in, a rebase, or the "Update branch" button. Here `develop` was merged into the four approved branches, and each result passes the tests locally with NumPy 2.5.5 and 2.6.0 before the push.

**[#1379](https://github.com/scikit-hep/iminuit/pull/1379), fixed by a commit of ours on its branch.** Its own fix is right, but two things were wrong. `test_Template_with_model_2D` fails when numba is installed, because the fit in that test starts the template yield at 1 and can end in a side minimum; it starts at 1000 now. And a data bin below `-mu**2 / mu_var` gave NaN, because the new penalty took a plain logarithm of a value that is then zero or negative. The first idea from the review, `log_or_zero`, keeps the cost finite but changes it: 0 where `develop` gives 11.09 in the example. The pushed commit keeps the values of `develop` in that region (2000 random bins with negative counts agree to 3e-13) and writes the penalty as `2 k (beta - 1 - log(beta))` without the series of the pull request. Against an 80-digit reference the error is the same with and without the series, about 3e-13 for `mu**2 / mu_var` from 1 to 1e30. With the commit 1045 tests pass with numba and 927 with NumPy 2.6.0, the eight new tests of the pull request still fail on `develop`, and the 2D test passes.

Candidates for our own small pull requests, each reproduced on `develop`:

| Candidate | What is wrong | Material |
|---|---|---|
| `mncontour(interpolated=...)` raises since 2.34.0 | Our own #1312. 302 of 2000 contours cut by a limit raise, because Minuit2 returns a point a rounding step outside | [clip the points](patches/audit-2026-12-30/iminuit-mncontour-clip.patch); needs its test |
| `Minuit.scipy` followed by HESSE | The error is 35 times too large for limits 0.01 wide, flagged valid and accurate | [patch](patches/audit-2026-12-30/iminuit-scipy-hesse-step.patch) |
| `mncontour` returns fewer points than asked for | No warning | [patch](patches/audit-2026-12-30/iminuit-mncontour-incomplete-warning.patch), after the first one |
| Two tests before any Minuit2 update | No test notices the fix for #1106 or the MINOS regression | `hesse()` at the start value with limits (0, 1e9); MINOS with `precision=1e-7` |
| MINOS with a precision, fallback | Only if ROOT does not solve it in time | [8 lines](patches/audit-2026-12-30/iminuit-minos-precision-mitigation.patch) |
| Small bugs | Contour level at 8 sigma; `copy.copy(m)` shares its views; limits lost with string annotations; `UnbinnedNLL` warns since 2.34.0 where it was silent | no branches yet |
| Housekeeping | `CITATION.cff` cites an old DOI; Zenodo ends at 2.32.0; README images on PyPI | |

Two local branches in the iminuit clone hold larger experiments. Their diffs are saved here as well:

- `minuit2-master-trial`: iminuit against Minuit2 from ROOT `master`, with five workarounds removed in separate commits ([diff](patches/audit-2026-12-30/iminuit-minuit2-master-workarounds.patch)). For the day of the update.
- `minuit2-warnings-prototype`: Minuit2 warnings as Python warnings ([diff](patches/audit-2026-12-30/iminuit-minuit2-warnings-prototype.patch)). The mechanism works; it is too noisy to be on by default.

## Suggested order

1. Merge #1379 once its last CI jobs are green; get #1380 and #1381 reviewed.
2. Post the change requests for #1379 and #1260, with the answer on warnings from C++.
3. Fix the `mncontour` regression of 2.34.0.
4. ROOT: send `edm-machine-limit` alone, then `edm-goal`.
5. ROOT: work out the fix for MINOS with a precision. This is the piece that needs real work.
6. ROOT: `edm-of-seed` with its guard, then the status line for a negative EDM.
7. iminuit: the SciPy HESSE step, the warning for incomplete contours, the two tests, the comment on #1351.
8. The further ROOT candidates, one at a time, so that the reviewers are not flooded.

## Other implementations to learn from

[ports.md](ports.md) lists ports and rewrites of MINUIT in Julia, Python, Rust, Java, Go and Kotlin, and the wrappers in other languages. Only the Rust port has been compared here so far. The Julia port documents its own audit against the C++ code, and the pure Python port is the easiest to instrument. Reading them for differences in interface, state, messages and numerics is part of the next review of Minuit2.

## What nobody has checked

- **Platforms.** Everything ran on macOS arm64. No new test of the four ROOT branches has run on Linux x86-64, where #24707 failed first.
- **RooFit with today's `master`** for the status line, the scalar change and any change of `MnPosDef`.
- **Downstream after 2.34.0.** One project repaired test failures caused by the release; one cause is the new `UnbinnedNLL` warning.
- **SIMPLEX.** With 10 parameters, 97 of 239 valid fits of plain quadratics end more than 1 `Up` above the minimum.
- **The cost functions.** Outside contributors found six defects in `cost.py` in one week that our review and 100 % line coverage did not find. There is no numerical cross-check of that file here.
- **FUMILI, the OpenMP and MPI builds, the numerical derivator of RooFit, noisy cost functions.**

The patches in [patches/audit-2026-12-30](patches/audit-2026-12-30/) come from one day of automated research. Each was built and run by the agent that made it; most were not reviewed by a second pass. Treat them as starting points.
