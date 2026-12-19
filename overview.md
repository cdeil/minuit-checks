# Open pull requests and issues

State of 2026-12-20, 02:30 CET, against `develop` at [`29e8c2f`](https://github.com/scikit-hep/iminuit/commit/29e8c2f).

How this was checked: `develop` was built and passes 915 tests (macOS, Python 3.14). Every open pull request was merged into a scratch copy of it and tested
there, alone and all together (956 passing tests with all of them, including the eight branches of the night to 2026-12-20). New reviews and comments were read, and the suggestions in them were tried out.

## Pull requests: 15 open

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

Prepared and pushed to the fork, form not submitted yet (2026-12-20, 02:30 CET):

| Branch | Lines | What it does | Checked |
|---|---|---|---|
| `remove-deprecated-api` | +11 −306 | Removes `util.propagate` (deprecated since v2.11.1, March 2022), `util.make_func_code` and the keyword `nbins` of `UnbinnedCost.visualize` (both since v2.22.0, June 2023), and with them the helper module `_deprecated.py`. Settles item 28 by deletion | 906 tests pass. Merges cleanly with every open pull request of this review; 933 tests pass with all of them together |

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

**The tests of ROOT fail with it (2026-12-18).** The full test suite had not been run before the pull request. Two RooFit
tests fail on all platforms: one expects a parameter to come back bit for bit after a fit on empty data and gets
2.0000000000000004 for 2, the other compares two ways of minimizing to 10⁻¹⁰ and now sees 10⁻⁹. Both come from the new
formulas, which round differently in the outer half of the range, not only next to the limits. One of the new tests also
fails on Intel macOS for very large internal values. The fix has to keep the old formulas bit for bit everywhere except
in the narrow band next to a limit. The evaluation, with a prototype of that narrow fix, is in [minuit2-limits.md](minuit2-limits.md).

**State on 2026-12-19:** the pull request is a draft since 2026-12-18, and a ROOT developer will review it once the tests are green. Nothing was changed there since. The narrow fix passes the Minuit2 tests on macOS; a run on Linux and with RooFit is still missing.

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

Checked again on `develop`. The last 19 items were checked on 2026-12-18.

**Where the 91 items stand on 2026-12-20, 01:45 CET:** 39 are marked as done in the issue. Since then merged: 8 before 2026-12-18, 13 on
2026-12-19 (19, 23, 25, 26, 29, 30, 32, 34, 35, 46, 53, 55, 59, and the first half of 45), then 31 ([#1293](https://github.com/scikit-hep/iminuit/pull/1293)), 27 ([#1286](https://github.com/scikit-hep/iminuit/pull/1286)) and 78 ([#1288](https://github.com/scikit-hep/iminuit/pull/1288)).
In open pull requests: 54 ([#1292](https://github.com/scikit-hep/iminuit/pull/1292)), 88 ([#1261](https://github.com/scikit-hep/iminuit/pull/1261)), 37 ([#1299](https://github.com/scikit-hep/iminuit/pull/1299)) and 40 ([#1300](https://github.com/scikit-hep/iminuit/pull/1300), [#1301](https://github.com/scikit-hep/iminuit/pull/1301), [#1302](https://github.com/scikit-hep/iminuit/pull/1302)).
Also in open pull requests: the rest of 45, 47 and 48 ([#1303](https://github.com/scikit-hep/iminuit/pull/1303), [#1304](https://github.com/scikit-hep/iminuit/pull/1304)). Prepared, not submitted: 28, by removing the helper it is about (see [above](#from-this-review)).
Left: 81 (old names) and the optional ones (71–77, 79, 82–84, 90, 91); 7 are partly done.

The table below is the state of 2026-12-18; 28, 37, 40, 47, 48 and the rest of 45 have fixes now.

The 19 that are not started:

| Kind | Items | Note |
|---|---|---|
| Wrong behaviour, small | 28, 37, 40 | A deprecated keyword silently wins over the new one; `minimize(jac="2-point")` and `minos()` with all parameters fixed end in a bare `AssertionError`. Checked again on `205f032` |
| Wrong behaviour, widgets | 47, 48, second half of 45 | Same lines as the draft [#1198](https://github.com/scikit-hep/iminuit/pull/1198) |
| A decision | 81 | Remove the API deprecated in 2020–2023 |
| Performance | 71–74 | No wrong result; 74 would change results |
| Cleanup | 75–77, 79, 82–84, 90, 91 | No wrong result. A few lines each for 83, 84 and 91 |

So every item with wrong behaviour is merged or in an open pull request, except three small ones and the widget items.

- **Done:** 14 ([#1231](https://github.com/scikit-hep/iminuit/issues/1231)), 36 ([#1223](https://github.com/scikit-hep/iminuit/issues/1223)), 49–51 ([#1247](https://github.com/scikit-hep/iminuit/issues/1247)), 52 ([#1254](https://github.com/scikit-hep/iminuit/issues/1254)), 69 ([#1175](https://github.com/scikit-hep/iminuit/issues/1175)). Partly: 39 (static methods), 66 and 89 ([#1264](https://github.com/scikit-hep/iminuit/issues/1264)), 80 ([#1266](https://github.com/scikit-hep/iminuit/issues/1266)), 85 and 87 ([#1263](https://github.com/scikit-hep/iminuit/issues/1263), [#1264](https://github.com/scikit-hep/iminuit/issues/1264)), 86 (`super` and `yield from`).
- **Merged on 2026-12-19:** 19 ([#1289](https://github.com/scikit-hep/iminuit/pull/1289)), 23 ([#1291](https://github.com/scikit-hep/iminuit/pull/1291)), 25 ([#1284](https://github.com/scikit-hep/iminuit/pull/1284)), 26 ([#1285](https://github.com/scikit-hep/iminuit/pull/1285)), 29 and 32 ([#1273](https://github.com/scikit-hep/iminuit/pull/1273)), 30 and 34 ([#1274](https://github.com/scikit-hep/iminuit/pull/1274)), 35 ([#1287](https://github.com/scikit-hep/iminuit/pull/1287)), 45 first half ([#1290](https://github.com/scikit-hep/iminuit/pull/1290)), 46 ([#1275](https://github.com/scikit-hep/iminuit/pull/1275)), 53 ([#1281](https://github.com/scikit-hep/iminuit/pull/1281)), 55 ([#1278](https://github.com/scikit-hep/iminuit/pull/1278)), 59 ([#1294](https://github.com/scikit-hep/iminuit/pull/1294)).
- **Covered by open pull requests:** 27 ([#1286](https://github.com/scikit-hep/iminuit/pull/1286)), 54 ([#1292](https://github.com/scikit-hep/iminuit/pull/1292)), 78 ([#1288](https://github.com/scikit-hep/iminuit/pull/1288)), 88 ([#1261](https://github.com/scikit-hep/iminuit/pull/1261)). 31 was merged with [#1293](https://github.com/scikit-hep/iminuit/pull/1293).
- **No longer happen:** 33, and from 40 the name mismatch and the short mask.
- **Performance, duplication or tidiness, no wrong result:** 71–76, 79, 82–84, 86, 89–91. Worth a pull request only where it is a few lines: unused names in the tests (83), the typo "covage" in the noxfile (84), four dict comprehensions (86), `minversion` of pytest and the stale `.gitignore` (91).
- **Still happen:**

| Item | Problem | Size |
|---|---|---|
| 27 | The docstring parser returns `**kwargs` as a parameter | open pull request [#1286](https://github.com/scikit-hep/iminuit/pull/1286) |
| 28 | A deprecated keyword silently overrides the new one | goes away with the [deprecated API](ideas.md#1-remove-old-api) |
| 37, 40 | Assertion errors that users can trigger, see [ideas](ideas.md#3-no-assert-in-library-code) | medium |
| 39 | `print_level` is per thread: set in the main thread, a worker thread reads 0 and prints nothing | docstring, or a design decision |
| 45 | The step of the interactive widgets ignores the value | The step is merged ([#1290](https://github.com/scikit-hep/iminuit/pull/1290)). The rounded min/max boxes of the notebook widget are left for after [#1198](https://github.com/scikit-hep/iminuit/pull/1198) |
| 47 | Qt widget never closes its figure (5 widgets leave 5 figures). The notebook widget never clears the axes on backends other than inline | small. Overlaps [#1198](https://github.com/scikit-hep/iminuit/pull/1198) |
| 48 | Warnings during a redraw escape and repeat on every redraw | small. Overlaps [#1198](https://github.com/scikit-hep/iminuit/pull/1198) |
| 54 | `test_without_numba.py` right before `test_LeastSquares_pickle` breaks the second test | open pull request [#1292](https://github.com/scikit-hep/iminuit/pull/1292) |
| 78 | Cost functions have a `__dict__` although they define `__slots__` | open pull request [#1288](https://github.com/scikit-hep/iminuit/pull/1288) |
