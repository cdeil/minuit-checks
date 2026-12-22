# iminuit pull requests and issues

**Start here: state of 2026-12-22, 10:00 CET.** [#1348](https://github.com/scikit-hep/iminuit/pull/1348), [#1349](https://github.com/scikit-hep/iminuit/pull/1349) and [#1350](https://github.com/scikit-hep/iminuit/pull/1350) were added at 11:00 CET, the ROOT section and the review at 12:15 CET. The sections from [the release review](#release-review-on-2026-12-20) on are older snapshots. Where they differ, this part is right.

## Next steps

1. **Review and merge the open iminuit pull requests**, see the [table](#iminuit-pull-requests-15-open). [#1346](https://github.com/scikit-hep/iminuit/pull/1346) and [#1337](https://github.com/scikit-hep/iminuit/pull/1337) change the same loop in `MErrors.__getitem__`: update whichever is merged second. The new line is the same in both. [#1331](https://github.com/scikit-hep/iminuit/pull/1331) and [#1340](https://github.com/scikit-hep/iminuit/pull/1340) conflict in the includes of `src/functionminimum_extra.cpp`: keep `#include <stdexcept>` and drop `<type_traits>`. [#1348](https://github.com/scikit-hep/iminuit/pull/1348), [#1349](https://github.com/scikit-hep/iminuit/pull/1349) and [#1350](https://github.com/scikit-hep/iminuit/pull/1350) merge cleanly with each other and with all other open ones except [#1272](https://github.com/scikit-hep/iminuit/pull/1272).
2. **Release** ([#1257](https://github.com/scikit-hep/iminuit/issues/1257)). [#1308](https://github.com/scikit-hep/iminuit/pull/1308) has the changelog and is a draft. It already includes [#1216](https://github.com/scikit-hep/iminuit/pull/1216), [#1331](https://github.com/scikit-hep/iminuit/pull/1331), [#1340](https://github.com/scikit-hep/iminuit/pull/1340), [#1345](https://github.com/scikit-hep/iminuit/pull/1345), [#1346](https://github.com/scikit-hep/iminuit/pull/1346) and [#1347](https://github.com/scikit-hep/iminuit/pull/1347). If one of them is not merged, remove its entry. It has no entries yet for [#1348](https://github.com/scikit-hep/iminuit/pull/1348), [#1349](https://github.com/scikit-hep/iminuit/pull/1349) and [#1350](https://github.com/scikit-hep/iminuit/pull/1350). Then set version and date.
3. **After the release:** [#1261](https://github.com/scikit-hep/iminuit/pull/1261) (Python 3.11 or newer), then [#1328](https://github.com/scikit-hep/iminuit/pull/1328). Two CI jobs of [#1261](https://github.com/scikit-hep/iminuit/pull/1261) have to run again: no macOS machine was available for one, and a notebook kernel did not start within 60 s in the other. Neither looks like a problem of the code.
4. **Start CI of [ROOT #24775](https://github.com/root-project/root/pull/24775), [ROOT #24784](https://github.com/root-project/root/pull/24784), [ROOT #24789](https://github.com/root-project/root/pull/24789) and [ROOT #24791](https://github.com/root-project/root/pull/24791).** They wait for the approval of a ROOT maintainer.
5. **After [ROOT #24707](https://github.com/root-project/root/pull/24707) is merged:** send the held-back [EDM fix](patches/root/edm/README.md#status-held-back).
6. **Import sorting** (66 findings, all fixed automatically) after [#1216](https://github.com/scikit-hep/iminuit/pull/1216), because both change the imports.

## Minuit2 pull requests in ROOT

State of 2026-12-22, 12:15 CET. Nine are open and none is approved yet. The full ROOT test suite was not run locally for any of them.

CI: [ROOT #24773](https://github.com/root-project/root/pull/24773) is green. [ROOT #24707](https://github.com/root-project/root/pull/24707), [ROOT #24774](https://github.com/root-project/root/pull/24774), [ROOT #24778](https://github.com/root-project/root/pull/24778) and [ROOT #24780](https://github.com/root-project/root/pull/24780) have two failed checks each. In the morning these were the four graphics tests on macOS 26 ARM that also fail in an unrelated ROOT pull request; I have not looked at them again. CI of [ROOT #24775](https://github.com/root-project/root/pull/24775), [ROOT #24784](https://github.com/root-project/root/pull/24784), [ROOT #24789](https://github.com/root-project/root/pull/24789) and [ROOT #24791](https://github.com/root-project/root/pull/24791) has not started, it waits for the approval of a ROOT maintainer.

| PR | What it fixes | Patch and notes here |
|---|---|---|
| [ROOT #24707](https://github.com/root-project/root/pull/24707) | Small distances to two-sided limits get lost ([#1106](https://github.com/scikit-hep/iminuit/issues/1106)) | [two-sided](patches/root/two-sided/). Reworked after the first CI run, review requested on 2026-12-21. The current version is `0d1afb1c02`; the local branch `preserve-two-sided-limit-distances` is an older one, use `two-sided-rounding`. |
| [ROOT #24773](https://github.com/root-project/root/pull/24773) | Setting new limits moves the start value | [state](patches/root/state/) |
| [ROOT #24774](https://github.com/root-project/root/pull/24774) | The precision set by the user is lost after a fit | none, found through a workaround in iminuit |
| [ROOT #24775](https://github.com/root-project/root/pull/24775) | HESSE reads out of bounds without free parameters | none, found through a workaround in iminuit. The first CI run failed with `-Werror=dangling-else` in the new test, fixed with `a4f7502cf7`. Apple Clang did not show it, so compile new ROOT tests with GCC too |
| [ROOT #24778](https://github.com/root-project/root/pull/24778) | `testCovariance` passes with a wrong covariance (test only) | [covariance](patches/root/covariance/) |
| [ROOT #24780](https://github.com/root-project/root/pull/24780) | MIGRAD reports too few calls | [boundary](patches/root/boundary/) |
| [ROOT #24784](https://github.com/root-project/root/pull/24784) | `Minuit2Minimizer::Hesse` ignores the current error definition. After a contour at another level, the errors are scaled by that level | [review](minuit2-review/report.md#4-new-defects), finding R1. iminuit does not use this class, RooFit does |
| [ROOT #24789](https://github.com/root-project/root/pull/24789) | MINOS fails with RooFit's multi-process gradient (`Parallelize`): status 30 and a missing error for a plain Gaussian. Gradients in internal coordinates now get one entry per parameter. Only RooFit uses them, iminuit does not | [review](minuit2-review/report.md#10-second-pass-validation-and-the-three-fixes), finding M13. Tested in RooFit built from ROOT `master` on macOS arm64 and Linux x86-64 |
| [ROOT #24791](https://github.com/root-project/root/pull/24791) | `MnHesse` turns a minimum that did not converge into a valid one: a fit stopped at the call limit or above the maximum EDM counts as valid after HESSE. It now keeps the status. iminuit has its own version of this step; `Minuit2Minimizer` and RooFit use the one in Minuit2 | [review](minuit2-review/report.md#10-second-pass-validation-and-the-three-fixes), finding M1. All tests of a minimal ROOT build with RooFit give the same result with and without it, on macOS arm64 and Linux x86-64 |

- **Checked together.** With all nine open ones and the three additions merged, the standalone unit tests and CTests pass on macOS arm64. Earlier, with the nine that were open on 2026-12-21, RooFit's `testLikelihoodGradientJob` passed 100 of 100 tests on Linux x86-64.
- **Held back:** the wrong EDM of a fit that returns its starting point. It breaks one RooFit test on master, but not together with #24707, so it waits for that merge. [Status and measurements](patches/root/edm/README.md#status-held-back).
- **Not ready:** [contours](patches/root/contours/) (some clipped contours need more calls for nothing), [MIGRAD search](patches/root/boundary/strategy.md) and [HESSE steps](patches/root/hesse/) (both also lose good fits).
- **Developed, held back:** three additions to the Minuit2 interface from the [review](minuit2-review/report.md#5-proposals-for-minuit2): a constructor that restores a `MnUserParameterState`, a `FunctionMinimum` built from a user state, and equality operators. [Patches and test results](patches/root/interface/). They wait for the bug fixes to be reviewed and for feedback in [#1351](https://github.com/scikit-hep/iminuit/issues/1351).
- **Merged:** [ROOT #24612](https://github.com/root-project/root/pull/24612), [ROOT #24613](https://github.com/root-project/root/pull/24613), [ROOT #24614](https://github.com/root-project/root/pull/24614), [ROOT #24753](https://github.com/root-project/root/pull/24753) (MINOS at limits and in small units), [ROOT #24754](https://github.com/root-project/root/pull/24754) (HESSE step limits), [ROOT #24776](https://github.com/root-project/root/pull/24776) (state constructors with a covariance), [ROOT #24779](https://github.com/root-project/root/pull/24779) (initial covariance with a fixed parameter) and [ROOT #24781](https://github.com/root-project/root/pull/24781) (HESSE with a gradient but no Hessian).
- None of them is in a ROOT release yet. They reach iminuit with the next update of the bundled Minuit2, which is from ROOT 6.42.00. Then the workarounds for #24773, #24774 and #24775 can go. [#1351](https://github.com/scikit-hep/iminuit/issues/1351) tracks this.

## Review of the Minuit2 interface and of state handling

[The report](minuit2-review/report.md) of 2026-12-22 answers three questions: which constructors Minuit2 still lacks for iminuit, whether our findings are mostly state-handling bugs (partly: 13 of 34), and what can be improved without a redesign. It lists new defects in Minuit2, in ROOT's `Minuit2Minimizer` and in iminuit, with reproducers, and compares the design with FORTRAN MINUIT, minuit2-rs, ganesh, basin and others. The [notes](minuit2-review/notes/) hold the details, the [probes](minuit2-review/probes/) the test programs.

## iminuit pull requests: 15 open

CI of [#1331](https://github.com/scikit-hep/iminuit/pull/1331), [#1345](https://github.com/scikit-hep/iminuit/pull/1345), [#1346](https://github.com/scikit-hep/iminuit/pull/1346) and [#1347](https://github.com/scikit-hep/iminuit/pull/1347) was still running, without a failure so far. CI of [#1348](https://github.com/scikit-hep/iminuit/pull/1348), [#1349](https://github.com/scikit-hep/iminuit/pull/1349) and [#1350](https://github.com/scikit-hep/iminuit/pull/1350) had just started at 11:00 CET. At 11:50 CET [#1349](https://github.com/scikit-hep/iminuit/pull/1349) and [#1350](https://github.com/scikit-hep/iminuit/pull/1350) are green. In [#1348](https://github.com/scikit-hep/iminuit/pull/1348) one macOS job never got a runner; it has to be started again. Numbers of tests are from local runs.

`develop` is at [`9a23630`](https://github.com/scikit-hep/iminuit/commit/9a23630). Merged since the evening of 2026-12-21: [#1333](https://github.com/scikit-hep/iminuit/pull/1333) (removed the last old names in `iminuit.cost`), [#1342](https://github.com/scikit-hep/iminuit/pull/1342) and [#1343](https://github.com/scikit-hep/iminuit/pull/1343) (gradient of `Template` with masks and empty bins), [#1344](https://github.com/scikit-hep/iminuit/pull/1344) (types of `ExtendedUnbinnedNLL`), [#1332](https://github.com/scikit-hep/iminuit/pull/1332) (bindings for pybind11 3), [#1339](https://github.com/scikit-hep/iminuit/pull/1339) (compiler warnings are errors only in CI) and the clean-ups [#1334](https://github.com/scikit-hep/iminuit/pull/1334), [#1335](https://github.com/scikit-hep/iminuit/pull/1335), [#1336](https://github.com/scikit-hep/iminuit/pull/1336) and [#1338](https://github.com/scikit-hep/iminuit/pull/1338).

| PR | What it does | State | Next step |
|---|---|---|---|
| [#1337](https://github.com/scikit-hep/iminuit/pull/1337) | Simplifies four small code paths (item 82) | Approved, CI green | Its author decides about optional suggestions |
| [#1331](https://github.com/scikit-hep/iminuit/pull/1331) | Type information for the C++ module | Updated after [#1332](https://github.com/scikit-hep/iminuit/pull/1332). 972 tests pass | Needs an approval. The sentence about `std::vector<double>` in its text is outdated, that part came with [#1332](https://github.com/scikit-hep/iminuit/pull/1332) |
| [#1340](https://github.com/scikit-hep/iminuit/pull/1340) | Unpickles five of six classes with public constructors. `MnUserParameterState` keeps its memory trick | Updated after [#1332](https://github.com/scikit-hep/iminuit/pull/1332), CI green. 976 tests pass. It reads pickles of `develop` and the other way round | Needs an approval |
| [#1345](https://github.com/scikit-hep/iminuit/pull/1345) | Clear errors for a model with `*args`, for a wrong number of names with annotated limits, and for 2D data in `chi2` with numba (items 33 and 40) | New. 971 tests pass, 5 skipped | Needs an approval |
| [#1346](https://github.com/scikit-hep/iminuit/pull/1346) | `MErrors` is a `dict[str, MError]` (item 86) | New. 967 tests pass, 5 skipped. Old and new versions read each other's pickles | Needs an approval, conflicts with [#1337](https://github.com/scikit-hep/iminuit/pull/1337) |
| [#1347](https://github.com/scikit-hep/iminuit/pull/1347) | Return types for 34 public Python functions and properties, and ruff rules that keep them | New. 970 tests pass, 5 skipped. Pyright counts 72 % of the public API as fully typed, 66 % before | Needs an approval |
| [#1350](https://github.com/scikit-hep/iminuit/pull/1350) | `minos()` and `mncontour()` run `hesse()` first if there is no covariance. Right after `simplex()` or `scan()` they evaluated the cost function at NaN and returned invalid errors, although the minimum was valid | New. 974 tests pass, 3 skipped | Needs an approval |
| [#1349](https://github.com/scikit-hep/iminuit/pull/1349) | A rejected limit, for example `(3, 1)`, no longer deletes the old limits | New. 973 tests pass, 3 skipped | Needs an approval |
| [#1348](https://github.com/scikit-hep/iminuit/pull/1348) | Changing `errordef` clears the MINOS errors, which cannot be rescaled. The case that [#1202](https://github.com/scikit-hep/iminuit/pull/1202) left open | New. 971 tests pass, 3 skipped | Needs an approval |
| [#1216](https://github.com/scikit-hep/iminuit/pull/1216) (draft) | Lazy imports with Python 3.15 | Approved, no conflict | Its author runs the hook again after the other merges |
| [#1308](https://github.com/scikit-hep/iminuit/pull/1308) (draft) | Changelog of the next release | Rewritten on 2026-12-22, see [next steps](#next-steps) | Merge last before the release |
| [#1261](https://github.com/scikit-hep/iminuit/pull/1261) | Python 3.11 or newer | Up to date with `develop` | After the release |
| [#1328](https://github.com/scikit-hep/iminuit/pull/1328) (draft) | Benchmarks: iminuit and RooFit on the same data | No conflict | After the release |
| [#1260](https://github.com/scikit-hep/iminuit/pull/1260) | Warns when a start value is moved away from a limit | On hold until [ROOT #24707](https://github.com/root-project/root/pull/24707) is decided. It warns in `migrad` and `simplex` only, not in `hesse` and `scipy`, where the wrong results of [#1106](https://github.com/scikit-hep/iminuit/issues/1106) come from. It also warns for a harmless start at a limit, in 7 of iminuit's own tests | Suggested: close it, the fix belongs in Minuit2 |
| [#1272](https://github.com/scikit-hep/iminuit/pull/1272) | Keyword-only cost functions ([#981](https://github.com/scikit-hep/iminuit/issues/981)) | On hold, conflicts with `develop` | After the release |

[#1348](https://github.com/scikit-hep/iminuit/pull/1348), [#1349](https://github.com/scikit-hep/iminuit/pull/1349) and [#1350](https://github.com/scikit-hep/iminuit/pull/1350) come from a review of how Minuit2 and iminuit handle state. The three together pass 978 tests. The report is not published yet.

## Open items of the review in [#1192](https://github.com/scikit-hep/iminuit/issues/1192)

Compared on 2026-12-22 with the author's own list of what is left. No open item is a serious bug.

| Items | State |
|---|---|
| 65, 67, 81, 83, 84, 90, 91 | Merged: [#1339](https://github.com/scikit-hep/iminuit/pull/1339), [#1334](https://github.com/scikit-hep/iminuit/pull/1334), [#1333](https://github.com/scikit-hep/iminuit/pull/1333), [#1336](https://github.com/scikit-hep/iminuit/pull/1336), [#1338](https://github.com/scikit-hep/iminuit/pull/1338), [#1332](https://github.com/scikit-hep/iminuit/pull/1332), [#1335](https://github.com/scikit-hep/iminuit/pull/1335) |
| 82 | [#1337](https://github.com/scikit-hep/iminuit/pull/1337) |
| 33 and the rest of 40 | [#1345](https://github.com/scikit-hep/iminuit/pull/1345). The `KeyError` also hit valid code: a function of one array with annotated limits, `def f(x: Annotated[np.ndarray, Gt(0)])`. With one element the limit is applied now, with several there is a clear error |
| 86 | `MErrors` in [#1346](https://github.com/scikit-hep/iminuit/pull/1346). The rest is style |
| 74 | Real. The loop of `mnprofile` is in iminuit, not in ROOT. A contributor has offered to do it |
| 87 | Only import sorting is left, see [next steps](#next-steps). `TRY004` stays off, because it would change exception types |
| 39 | `print_level` is per thread. A sentence in the docs is enough |
| 75, 79, 80 | Small clean-ups, after the release |
| 77 | Careful: the two key functions raise different exceptions, so merging them changes behaviour |
| 71, 72, 73 | Measured, not worth it: 1.6 of 17.5 µs per call without numba, 0.2 µs per call, 10 µs per fit with 10 parameters |
| 48 | Left as it is on purpose |
| 89 | `cmake-format` still works, optional |

Typing: after [#1331](https://github.com/scikit-hep/iminuit/pull/1331) and [#1347](https://github.com/scikit-hep/iminuit/pull/1347), the largest gap in the public API are 67 parameters without a type. Asserts: [22 are left and can stay](ideas.md#3-no-assert-in-library-code).

## iminuit issues: 9 open

[#1351](https://github.com/scikit-hep/iminuit/issues/1351) is new: a reminder to update the bundled Minuit2 when the upstream fixes are in a ROOT release, with the places in iminuit that can then be simplified, and the place for feedback on the Minuit2 interface. [#1296](https://github.com/scikit-hep/iminuit/issues/1296) (licence header), [#1257](https://github.com/scikit-hep/iminuit/issues/1257) (release), [#1192](https://github.com/scikit-hep/iminuit/issues/1192) (review), [#1115](https://github.com/scikit-hep/iminuit/issues/1115) (custom integrator), [#1106](https://github.com/scikit-hep/iminuit/issues/1106) (huge limits), [#981](https://github.com/scikit-hep/iminuit/issues/981) (keyword-only), [#695](https://github.com/scikit-hep/iminuit/issues/695) (MCMC tutorial) and [#309](https://github.com/scikit-hep/iminuit/issues/309) (JOSS paper). Closed since 2026-12-20: [#1311](https://github.com/scikit-hep/iminuit/issues/1311), [#1297](https://github.com/scikit-hep/iminuit/issues/1297), [#1243](https://github.com/scikit-hep/iminuit/issues/1243), [#982](https://github.com/scikit-hep/iminuit/issues/982), [#718](https://github.com/scikit-hep/iminuit/issues/718), [#661](https://github.com/scikit-hep/iminuit/issues/661) and [#660](https://github.com/scikit-hep/iminuit/issues/660). The assessments are in the [older table](#issues-14-open).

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
