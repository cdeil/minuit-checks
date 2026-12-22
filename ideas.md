# Ideas to validate

Nothing here is decided or submitted. Line numbers refer to `develop` at [`3535e3e`](https://github.com/scikit-hep/iminuit/tree/3535e3e1273c7f00b92d8748f7a7923c01253a64), 2026-12-17.

**Tested** means: tried in a scratch copy with all ready pull requests, Minuit2 6.42 and the newest versions
(Python 3.14, NumPy 2.5.5, SciPy 1.18.1, numba 0.68.1, pybind11 3.1.0), and the test suite passed.

- [The plan: small pull requests](#the-plan-small-pull-requests)
- [Problems found in this review](#problems-found-in-this-review)
- [Marked places in the code](#marked-places-in-the-code): is this workaround still needed?
- [Clean-up](#clean-up), and [file by file](#file-by-file)
- [C++ and pybind11](#c-and-pybind11)
- [Developer setup](#developer-setup): submodule, nox, VS Code, prek
- [Tests](#tests)
- [Type checking](#type-checking)
- [Release and CI](#release-and-ci): uv and Python, mold, iOS
- [Reports for Minuit2](#reports-for-minuit2)

## What is left, checked on 2026-12-22

Compared with `develop` at `58e0555`. The tables below are older, many of their rows are done.

**Bugs that users can hit**

- Contours with `cl=8` or more: 8 sigma gives the level 68.678 instead of 68.641, 9 sigma gives infinity.
- With `from __future__ import annotations`, limits from an own alias such as `Positive = Annotated[float, Gt(0)]` get lost without a warning.
- `precision` is ignored in the seed of `hesse()` and `scan()` without a fit. For `minos()` and `mncontour()` it waits for ROOT #24774.
- `copy.copy(m)` shares its views with the original. Needs a decision: a real copy or an error.

**Clean-up**

- Import sorting: 70 findings, all fixed automatically. Run the `flake8-lazy` hook afterwards.
- 16 times `zip(..., strict=False)`, 2 times `constrained_layout=True`, two context manager classes in `minuit.py`, no include guard in `fcn.hpp`, unused bindings `MnScan` and `set_print_level`, `experimental.expanded` with `eval`.
- One method in `Minuit` that installs a result, see the [review](minuit2-review/report.md#6-proposals-for-iminuit-alone).

**Typing**

- mypy, ty and Pyrefly pass. Missing types of public parameters are the largest gap.
- With `scipy-stubs`, Pyrefly reports 12 errors, ty 10 and mypy 6, in `Minuit.scipy` and `iminuit.minimize`.

**Tests:** see [missing tests](#missing-tests-most-important-first).

## The plan: small pull requests

The current state of all pull requests is in the [overview](overview.md).
Sizes are estimates of added plus removed lines, with tests. Inside a block the order does not matter.

| # | Pull request | Lines | Tested | Closes |
|---|---|---:|---|---|
| | **Fixes** | | | |
| 1 | `hesse()` uses `precision`: merged as [#1271](https://github.com/scikit-hep/iminuit/issues/1271) | 19 | yes | |
| 2 | Contour levels from the standard library, correct beyond 8 sigma | 50 | formula | |
| 3 | Limits from annotations given as strings | 30 | no | |
| 4 | Later: clear errors for the 6 asserts that users can hit | 90 | no | [#1192](https://github.com/scikit-hep/iminuit/issues/1192): 37, 40 |
| 5 | `hesse()` warns when it makes a valid minimum invalid (branch `warn-hesse-invalid-minimum`) | 82 | yes | [#746](https://github.com/scikit-hep/iminuit/issues/746) |
| 6 | Keyword-only cost functions | 60 | no | [#981](https://github.com/scikit-hep/iminuit/issues/981) |
| 7 | Small fixes in `util.py` | 80 | no | [#1192](https://github.com/scikit-hep/iminuit/issues/1192): 25, 26, 27, 34 |
| 8 | Small fixes in the tables. Item 30 is ready (branch `pdg-latex-preserve-sign`, 9 lines, tested) | 50 | partly | [#1192](https://github.com/scikit-hep/iminuit/issues/1192): 30, 35 |
| 9 | Small fixes in `cost.py` and `hesse()`. Item 32 is ready (branch `transactional-cost-mask`, 30 lines, tested) | 60 | partly | [#1192](https://github.com/scikit-hep/iminuit/issues/1192): 19, 32, 78 |
| | **Developer setup** | | | |
| 10 | Contributor guide: submodule, uv first, nox without installation | 80 | commands | |
| 11 | VS Code and clangd find all headers: open as [#1267](https://github.com/scikit-hep/iminuit/issues/1267), a simpler variant is prepared | 25 | yes | |
| 12 | Coverage settings move to `pyproject.toml` | 20 | no | |
| 13 | No `setup-python` and no mold in all workflows: merged as [#1268](https://github.com/scikit-hep/iminuit/issues/1268) | 38 | on macOS | |
| 14 | iOS: drop the Intel job and the settings without effect | 15 | no | |
| | **Clean-up** | | | |
| 15 | Delete `RConfigure.h` and `doc/root_version.py`: merged as [#1269](https://github.com/scikit-hep/iminuit/issues/1269) | 30 | yes | |
| 16 | Drop code for old versions of matplotlib, SciPy and ipywidgets | 70 | partly | |
| 17 | Pickling without memory tricks, in two parts | 2 × 95 | yes | |
| 18 | Remove the old API, in three parts | 3 × 90 | no | [#1192](https://github.com/scikit-hep/iminuit/issues/1192): 28, 29, 81 |
| 19 | One decorator for the five numba wrappers | 90 | no | |
| 20 | Later: the other 19 asserts, ruff rule `S101` | 70 | no | |
| | **Tests** | | | |
| 21 | Gradients, `g2` and `hessian`: wrong size, NaN, wrong type | 90 | no | |
| 22 | Fits in several threads | 30 | yes | |
| 23 | Gaps from the [test check](#tests) | 2 × 80 | no | |
| 24 | Test release wheels with SciPy on one system | 10 | no | |
| | **Types** | | | |
| 25 | Register C++ classes before they are used | 40 | yes | |
| 26 | Type information for `_core` (generated file, longer) | 500 | partly | |
| 27 | Pyrefly or ty instead of mypy | 60 | partly | [#1192](https://github.com/scikit-hep/iminuit/issues/1192): 66 |
| | **Docs** | | | |
| 28 | Local and global minima (branch `docs-migrad-local-retries`) | 18 | docs only | [#639](https://github.com/scikit-hep/iminuit/issues/639) |
| 29 | Repair `bench.py`, add the script for the plots | 100 | partly | |
| 30 | New numbers on the benchmark page, note on threads | 60 | | [#718](https://github.com/scikit-hep/iminuit/issues/718) |

## Problems found in this review

[checks/problems.py](checks/problems.py) shows the second, third and fourth.

| Problem | Details | Fix |
|---|---|---|
| **`UnbinnedNLL` is 5–6 times slower than in 2022** for large samples | [Benchmarks](benchmarks.md#unbinned-fits-became-slower) | [#1175](https://github.com/scikit-hep/iminuit/pull/1175) |
| **`Minuit.precision` is ignored by `hesse()` without a fit before** | With a cost function in single precision, `hesse()` alone gives wrong errors, marked as valid, and setting `precision` changes nothing. In 300 random line fits the errors were off by 44 % in the median. After `migrad()` they are right. MINOS and contours do not use `precision` either, but were accurate in this test | Branch `hesse-precision`: errors right to 0.01 % |
| **Contours with `cl=8` or more are wrong** | [`minuit.py:2844`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2844) turns `cl` into a probability first. That rounds to 1 for large values. 8 sigma gives 68.678 instead of 68.641, 9 sigma gives infinity, and no contour | Pull request 2 |
| **Limits in string annotations get lost** | With `from __future__ import annotations`, a parameter declared with an own alias such as `Positive = Annotated[float, Gt(0)]` has no limits, without a warning ([`util.py:1449`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/util.py#L1449)) | `inspect.signature(..., eval_str=True)`, and the current way if that fails |
| **Published wheels are tested only with NumPy** | All tests with SciPy, matplotlib and numba are skipped. iOS wheels are not tested at all | [Release and CI](#release-and-ci) |

## Marked places in the code

Every comment that says "workaround", "bug" or "TODO", and other places that raise the question.

### Still needed

| Place | Why |
|---|---|
| [`minuit.py:1521`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L1521) crash in `MnHesse` when all parameters are fixed | Minuit2 6.42 still crashes. [Report it](#reports-for-minuit2) |
| [`util.py:235`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/util.py#L235) "bug in Minuit2: must set parameter value … again" | Still true. Only setting the **error** again is superfluous (tested) |
| [`minuit.py:2922`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2922) set the precision again after each call | Still true: Minuit2 loses it when it creates the new state. The reason for the precision problem above |
| [`usercovariance.cpp:20`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/usercovariance.cpp#L20), [`userparameterstate.cpp:30`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/userparameterstate.cpp#L30) size checks | Minuit2 only has C++ asserts, which are off in releases |
| [`pybind11.hpp:63`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/pybind11.hpp#L63) own conversion of `std::vector<double>` | Still worth it: the standard one makes calls 2 to 5 times slower |
| [`minuit.py:1325`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L1325) differences between SciPy methods | Option names still differ. One part can go, see below |
| `as_double` and the conversion in `log_or_zero` in `cost.py` | NumPy 2.5 still computes `log` of `uint8` in half precision |
| [`ipywidget.py:97`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/ipywidget.py#L97) slider workaround | Subject of [#1198](https://github.com/scikit-hep/iminuit/pull/1198) |
| Licence text in `pdg_format.py` | The BSD-2 licence requires it. `license` in `pyproject.toml` does not mention BSD-2-Clause yet |

### No longer needed

| Place | What to do |
|---|---|
| `src/RConfigure.h` | Delete after [#1215](https://github.com/scikit-hep/iminuit/issues/1215) (tested) |
| [`functionminimum_pickle.cpp:41`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/functionminimum_pickle.cpp#L41), [`minimumstate.cpp:28`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/minimumstate.cpp#L28) and four more files, "evil workaround" | These copy the private memory layout of Minuit2 classes. Minuit2 now has public constructors for all but one: 6 files, +51 −137 lines, 288 states survive pickling unchanged (tested). Only [`userparameterstate.cpp:143`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/userparameterstate.cpp#L143) still needs it |
| [`functionminimum.cpp:25`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/functionminimum.cpp#L25) `hesse_failed_workaround` | Can use the public status functions of `MinimumError` |
| [`functionminimum_extra.cpp:74`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/functionminimum_extra.cpp#L74) TODO | Removed by [#1265](https://github.com/scikit-hep/iminuit/pull/1265) |
| [`fcn.cpp:121`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/fcn.cpp#L121) TODO, 2D arrays for the Hessian | Already works, `flatten_hessian` does it. Delete the comment |
| [`minuit.py:1347`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L1347) `constraints = ()` | All methods accept `None`, also in SciPy 1.9 (tested) |
| [`minuit.py:2267`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2267) matplotlib before 3.5 | Version 3.5 is from November 2021, before Python 3.11 |
| [`ipywidget.py:9`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/ipywidget.py#L9) hiding warnings on import | No warnings with ipywidgets 7.7 and 8.1 (tested) |
| [`ipywidget.py:14`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/ipywidget.py#L14) internal function of ipywidgets | Use the public `interactive_output` |
| `JUPYTER_PLATFORM_DIRS` in `noxfile.py` and three workflows | Jupyter no longer warns |
| [`minuit.py:984`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L984) long comment in `scan` | Shorten it. The code can use `itertools.product` instead of recursion |
| [`cost.py:210`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/cost.py#L210) assert in `chi2` | Remove it: the result for 2D data is right without it |

## Clean-up

### 1. Remove old API

These names have been deprecated since 2020–2023. Removing them also removes `_deprecated.py` and most of `_parse_version.py`.

- `iminuit.util`: `propagate`, `make_func_code`, and reading `func_code` (numba works without it, tested)
- `iminuit.cost`: `BarlowBeestonLite`, `barlow_beeston_lite_chi2_*`, `multinominal_chi2`, `Template(method="hpd")`, `visualize(bins=)`
- `iminuit.minimize`: option `maxfev`

Needs a decision, because other projects may still use them. A minor release (2.x) with a changelog entry is enough.

### 2. Simplify repeated code

- `cost.py`: five wrappers choose between numba and NumPy in the same way ([`cost.py:435`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/cost.py#L435)). One decorator can do it.
- `cost.py`: `Template` and `BinnedCostWithModel` share code; `_replace_none` exists twice.
- `cost.py`: `use_pdf="numerical"` calls SciPy's `quad` once per bin ([`cost.py:1617`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/cost.py#L1617)). One call for all bins (`quad_vec`, or a fixed rule) should be faster. Not measured; check the accuracy too.
- `minuit.py`: `_TemporaryErrordef` and `_TemporaryFigure` ([`minuit.py:2817`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2817)) become functions with `@contextmanager`.
- `minuit.py`: eight small wrapper classes inside `Minuit.scipy`.

### 3. No assert in library code

**State of 2026-12-22: done as far as it helps users.** None of the six cases in the table ends in an `assert` any more ([#1299](https://github.com/scikit-hep/iminuit/pull/1299), [#1302](https://github.com/scikit-hep/iminuit/pull/1302), [#1322](https://github.com/scikit-hep/iminuit/pull/1322)). 22 asserts are left in `develop`. They check internal assumptions or help the type checkers, and many kinds of wrong input did not trigger any of them. Better leave them. The text below is from 2026-12-17.

`assert` disappears with `python -O` and gives users no helpful message. 25 are in the library: 11 cannot fail, 14 are listed here.

Users can hit these six:

| Place | Trigger | Better |
|---|---|---|
| [`cost.py:210`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/cost.py#L210) | 2D data in `chi2` | Remove, the result is right |
| [`minimize.py:96`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minimize.py#L96) | `jac="2-point"`, which SciPy accepts | `ValueError`: only a function is supported |
| [`minuit.py:782`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L782) (two) | A generator as value in `fixto` | Convert to a list first |
| [`minuit.py:1638`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L1638) | `minos()` without a fit, all parameters fixed | Same warning as `hesse()` |
| [`minuit.py:2684`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2684) | `mncontour(experimental=True)` after `simplex()` | Run `hesse()` first or raise |

The other eight check internal assumptions: [`_optional_dependencies.py:13`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/_optional_dependencies.py#L13), [`cost.py:1423`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/cost.py#L1423), [`minuit.py:1401`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L1401), [`minuit.py:1553`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L1553), [`minuit.py:2220`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2220), [`pdg_format.py:165`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/pdg_format.py#L165), [`pdg_format.py:228`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/pdg_format.py#L228) (two).
Raise a proper error there, then let ruff's rule `S101` keep new ones out.

### File by file

Only what is not mentioned above.

| File | Idea |
|---|---|
| `minuit.py` | 2900 lines. Plots and the SciPy wrapper could move to their own files, but that makes `git blame` harder. Better leave it |
| `minuit.py` | `constrained_layout=True` is now `layout="constrained"` ([`minuit.py:2371`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2371), [`minuit.py:2835`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2835)) |
| `util.py` | `MErrors` does not need `OrderedDict`, submitted as [#1346](https://github.com/scikit-hep/iminuit/pull/1346) ([`util.py:952`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/util.py#L952)); `ImportError` covers `ModuleNotFoundError` ([`util.py:1850`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/util.py#L1850)) |
| `cost.py` | After [#1175](https://github.com/scikit-hep/iminuit/issues/1175), `_unbinned_nll` needs no numba version |
| `experimental.py` | `expanded` is not documented and uses `eval`. Remove it or document it |
| `_hide_modules.py` | Only the tests use it, but users get it too. Move it to `tests/` |
| `ipywidget.py` | `_round` keeps one significant digit; the name hides that ([`ipywidget.py:295`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/ipywidget.py#L295)) |
| `typing.py` | `type` statements once Python 3.12 is the minimum |
| all files | 18 × `zip(..., strict=False)`. Most should be `strict=True` or use equal lengths by construction |
| `fcn.hpp` | Has no include guard |
| `migrad.cpp`, `simplex.cpp`, `scan.cpp` | `set_print_level` and `MnScan` are not used from Python |
| `doc/root_version.py` | Not used, and breaks with [#1215](https://github.com/scikit-hep/iminuit/issues/1215). Delete |
| `.coveragerc` | 9 lines that fit into `pyproject.toml` as `[tool.coverage.run]` and `[tool.coverage.report]` |
| `doc/plots/bench.py` | [Does not run any more](benchmarks.md#problems-in-the-benchmark-code) |

## C++ and pybind11

**How pybind11 gets into the build:** it is not part of the repository.
`pyproject.toml` lists `pybind11>=3.0` under `build-system.requires`, so pip or uv downloads it from PyPI into a temporary environment for each build.
scikit-build-core tells CMake about that folder, and `find_package(pybind11 CONFIG REQUIRED)` finds it there.
pybind11 only has header files. They are compiled into `_core`, so users do not need it.

**Version:** 3.1.0 of 2026-08-06 is the newest, and CI builds use it. This setup is the one that pybind11 recommends. Nothing to change here.

**The code can be more modern**, all small:

- `py::module_` instead of `py::module`, `const_name` instead of `_()` in [`pybind11.hpp:63`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/pybind11.hpp#L63).
- Names for arguments (`py::arg`), so that error messages and generated types are readable.
- **Register classes before functions that use them.** `main.cpp` sorts by name today, so error messages contain C++ names such as `ROOT::Minuit2::MnStrategy`. With another order all of them become Python names (tested, 18 lines).
- Already modern: `py::mod_gil_not_used()` for free-threaded Python. Not useful here: `native_enum`, `smart_holder`.

**Is pybind11 still the right choice?** Yes. nanobind builds smaller files and calls faster, but a switch means rewriting 1300 lines for calls that take 0.25 µs today.

## Developer setup

### Getting started

What happens to a new developer today:

1. `git pull` or a plain `git clone` does not fetch the submodule. The build then fails with "Cannot find source file: extern/root/…", without a hint.
2. The contributor guide recommends `nox -s test` but does not say how to install nox.
3. `uv run nox` does not help either: uv builds iminuit first, and that fails for the first reason.

What works (tested in a new clone):

```bash
git submodule update --init --depth 1
```

```bash
uv run pytest -n auto
```

Fetching the submodule takes 69 s and 1.7 GB on disk today. With [#1215](https://github.com/scikit-hep/iminuit/issues/1215) it takes 1 s and 2 MB.
The first `uv run pytest -n auto` takes 28 s for environment, build and tests, later runs 11 s (Mac with M5 Pro).

After [#1215](https://github.com/scikit-hep/iminuit/issues/1215) is merged, existing clones need `git submodule update --init` once more, and the old folder `extern/root` can be deleted.
A missing submodule then fails even earlier, with a message about `extern/Minuit2/LICENSE`. CMake cannot print a better one, so the guide has to explain it.

### Is nox needed?

Not for daily work. `uv run pytest` does the same as `nox -s test`.
nox is useful for things that need their own environment: the oldest and newest Python (`mintest`, `maxtest`), PyPy, coverage and the docs. CI uses it for coverage and docs, so keep it.

**Best way to run it:** `uvx nox -s doc`. uv downloads nox into its own cache, so there is nothing to install.
`uv run nox` works too, but builds iminuit first, although nox creates its own environments anyway.
Then `nox` can leave the `test` dependency group.

### Proposal for the contributor guide

Replace "Development setup" and "Development workflow" by:

> Install [uv](https://docs.astral.sh/uv/) and a C++ compiler (Xcode command line tools, GCC or Visual Studio). Then:
>
> ```bash
> git clone --recurse-submodules https://github.com/scikit-hep/iminuit.git
> cd iminuit
> uv run pytest -n auto
> ```
>
> This builds iminuit and runs the tests. If the build cannot find files in `extern/`, run `git submodule update --init`.
>
> - After a change in Python code, run the tests again.
> - After a change in C++ code, run `uv sync --reinstall-package iminuit` first (a few seconds).
> - Check style and types with `uvx prek run -a`.
> - `uvx nox -l` lists tasks with their own environment, for example `uvx nox -s doc` for the documentation and `uvx nox -s mintest` for the oldest supported Python.

Also fix in the same page:

- The release section links to `doc/README.md`, which does not exist. It means `doc/release.md`.
- The text about `python -m build --no-isolation` is outdated; `uv sync --reinstall-package iminuit` replaces it.
- The path of the coverage report misses an "l": `build/htmlcov/index.html`.

### VS Code does not find `pybind11/numpy.h`

The editor reads include paths from `compile_commands.json`. pybind11 lives in the temporary build environment, which is deleted after the build, so the path in that file leads nowhere.

**Fix: keep a copy of the headers** (branch [`editor-headers`](https://github.com/cdeil/iminuit/tree/editor-headers)). Editable builds (`uv sync`, `pip install -e .`) copy the pybind11 headers into the build folder and write `build/compile_commands.json`. clangd finds this file by itself. For VS Code, the branch adds `.vscode/settings.json`, so that it works for every contributor.

Tested on macOS with VS Code and clangd. `uv pip install .`, `uv build` and `pip install -e .` still work.

**Correction:** this page first suggested `no-build-isolation-package = ["iminuit"]` for uv. Don't use it: `uv pip install .` in a new environment and `uv build` then fail, because scikit-build-core is missing. Both are used in CI.

There is no better way to declare the headers: `find_package(pybind11)` and `target_link_libraries(… Minuit2::Minuit2)` from [#1215](https://github.com/scikit-hep/iminuit/issues/1215) are the current CMake style.

### prek instead of pre-commit

[prek](https://github.com/j178/prek) reads the existing `.pre-commit-config.yaml` without changes. All hooks pass with prek 0.6.1 (tested).
The first installation takes 4 s instead of 31 s; later runs take about as long as before.

- **On your own computer:** use `uvx prek run -a` today. Only the guide needs a line.
- **In CI:** [pre-commit.ci](https://pre-commit.ci) runs the hooks, commits fixes to pull requests and updates the versions every month. prek has a GitHub Action but not these two services. Better keep pre-commit.ci.

## Tests

**Short answer:** the numerical core is tested well. Plots, widgets, threads and the published wheels are not.

Coverage: 99 % of the Python lines and 94.5 % of the C++ lines run in the tests.
Coverage only shows that a line runs, not that a test would notice a mistake. So this review also put in mistakes on purpose, one at a time, and ran all tests:

| Part | Mistakes | Noticed |
|---|---:|---:|
| `minuit.py` | 135 | 78 % |
| `cost.py` | 140 | 80 % |
| `util.py` | 71 | 89 % |
| Tables and rounding (`_repr_*.py`, `pdg_format.py`) | 87 | 90 % |
| `minimize.py` | 7 | 5 of 7 |
| Notebook widget | 16 | 7 of 16 |
| Qt widget | 44 | 61 % |
| **Python together** | **500** | **79 %** |
| **C++ bindings** | **117** | **85 %** |

The 103 unnoticed Python mistakes: 33 in plots, 26 in widgets, 4 in table layout, 17 without any effect, and 23 that are real gaps.

### Missing tests, most important first

**Python**

1. **Fits in several threads.** `_core` promises to work without the global lock, and wheels for free-threaded Python are published, but no test runs two fits at the same time. [checks/threads.py](checks/threads.py) does, and everything is correct. It can become a test.
2. **`Minuit.scipy`:** which method is chosen with limits, the call limit for L-BFGS-B, and that the Hessian returned by methods such as `trust-exact` is used.
3. **`precision`** in `hesse`, see [the problem above](#problems-found-in-this-review).
4. **`Minuit(hessian=…)` and `Minuit(g2=…)`** with `True`, `False` or an object of the wrong type ([`minuit.py:710`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L710) and the lines below).
5. **Copying a `Minuit` object before the first fit**, and pickling states with covariance and `g2`.
6. **`ExtendedUnbinnedNLL(log=True).pdf`:** dividing instead of multiplying by the norm goes unnoticed.
7. **Cost functions:** a model gradient that returns a list, negative differences of a CDF (they must become 0), data in single precision.
8. **Contours** with 8 sigma or more.
9. **`fmin.nfcn` after `minos()`**, and the warning for a parameter close to its lower limit.
10. **Plots:** the tests only check that nothing crashes. A few checks of the drawn values are enough, for example bin centers and the scale of the curve in `UnbinnedNLL.visualize`, and the axis ranges in `draw_mnmatrix`.

**C++**

1. A gradient, `g2` or Hessian of the wrong size must give a clear error ([`fcn.cpp:164`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/fcn.cpp#L164)).
2. A gradient with NaN must give a warning or an error ([`fcn.cpp:168`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/fcn.cpp#L168)).
3. `g2` for functions that take one array ([`fcn.cpp:103`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/fcn.cpp#L103)).
4. `hesse` reaching its call limit.
5. Pickling must keep every field. The call counters, `throw_nan`, the precision and three settings of `MnStrategy` can get lost without a failing test ([`fcn.cpp:220`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/fcn.cpp#L220), [`strategy.cpp:69`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/strategy.cpp#L69), [`usertransformation.cpp:90`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/usertransformation.cpp#L90)).

A separate C++ test suite is not needed. All C++ code is reached from Python, and Minuit2 has its own tests upstream.

**Wheels:** see [Release and CI](#release-and-ci).

## Type checking

**Recommendation:** merge [#1264](https://github.com/scikit-hep/iminuit/pull/1264) first. Then generate types for `_core`. Then switch from mypy to Pyrefly.

| | mypy (now) | [Pyrefly](https://pyrefly.org) | [ty](https://docs.astral.sh/ty/) |
|---|---|---|---|
| Version | 2.4.1 | 1.5.3 | 1.5.0 |
| State | Established | Stable, passes all tests of the typing specification | Stable since 2026-12-01 |
| Messages for iminuit, all ready pull requests merged | 0 | 4, and 87 hidden by existing `type: ignore` comments | 66 |
| Array shapes | No | Experimental | Nothing announced |
| Editor | Through extensions | Own extension, also works with Pylance | Own extension |

Why Pyrefly: iminuit passes arrays everywhere, and it is the only one that works on array shapes. It also has the fewest messages to clean up.
ty fits well if the project uses more tools from Astral, but needs more changes first.

Latest posts:

- Pyrefly: [passing all conformance tests](https://pyrefly.org/blog/typing-conformance-passing/) (2026-11-20), [version 1.5](https://pyrefly.org/blog/v1.5/) (2026-11-19), [with Pylance in VS Code](https://pyrefly.org/blog/pyrefly-pylance/) (2026-10-21).
  On arrays: [version 1.3](https://pyrefly.org/blog/v1.3/) (2026-09-10), [version 1.2](https://pyrefly.org/blog/v1.2/) (2026-08-05) and the [documentation of shapes](https://pyrefly.org/en/docs/tensor-shapes/), which calls the feature experimental
- ty: [version 1.0](https://astral.sh/blog/ty-1.0) (2026-12-01), [in uv](https://astral.sh/blog/uv-ty-integration) (2026-10-13), [first announcement](https://astral.sh/blog/ty) (2025-12-16)

**First steps with Pyrefly:** `uvx pyrefly init` converts the mypy settings. The hook is [pyrefly-pre-commit](https://github.com/pyrefly-org/pyrefly-pre-commit).
Array shapes need Python 3.12 and separate type files for NumPy (beta), so try them in a branch only.

### Types for the C++ module

Submitted as [#1331](https://github.com/scikit-hep/iminuit/pull/1331). The return types of the Python API are separate, in [#1347](https://github.com/scikit-hep/iminuit/pull/1347). The text below is from 2026-12-17.

No checker looks inside `_core`. For them everything that comes from C++ is unknown, unless there is a file `_core.pyi`. Two tools can write it:

| Tool | Result for `_core` |
|---|---|
| [pybind11-stubgen](https://github.com/pybind/pybind11-stubgen) 3.0, now an official pybind project | With today's order in `main.cpp` it stops with 20 errors. With the new order: none, 495 lines, argument types included |
| mypy's `stubgen --inspect-mode` | 245 lines, without private names and argument types |

With the first file, mypy reports 17 problems: 12 times the same harmless one in the generated file (`__eq__`),
four because our own array conversion calls itself `List` ([`pybind11.hpp:63`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/pybind11.hpp#L63); a better name fixes that), and one real one: `fixto` passes a possible list to `set_value` ([`minuit.py:791`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L791)).

**Suggestion:** change the order in `main.cpp`, commit the generated file, and let CI compare it with `stubtest` from mypy so that it cannot get out of date.

## Release and CI

### Why does `test.yml` install both uv and Python?

Two steps with two jobs: `setup-python` supplies the Python version, `setup-uv` the fast installer (0.3 s instead of 33 s with pip when it was introduced in [#996](https://github.com/scikit-hep/iminuit/pull/996)).

uv can do both, so `setup-python` can go:

```yaml
- uses: astral-sh/setup-uv@v10.4.0
  with:
    python-version: ${{ matrix.python-version }}
    activate-environment: true
- run: uv pip install . pytest pytest-xdist ${{ matrix.installs }}
```

On Linux and Windows this saves nothing, because GitHub has Python installed already. On macOS `setup-python` takes 18–26 s.
One difference: uv installs its own Python builds, not the official ones from python.org. For the tests that is fine.

### Is mold still useful?

No. mold is a fast linker, used on Linux in `test.yml` and `coverage.yml` since [#996](https://github.com/scikit-hep/iminuit/pull/996), where it saved about 6 seconds.
Measured on Ubuntu 26.04 with 4 cores (median):

| | GNU ld 2.46 | mold 2.40 |
|---|---:|---:|
| Link step (10 runs) | 3.87 s | 3.77 s |
| Full build (3 runs) | 22.7 s | 22.6 s |

Almost all of the link step is the compiler optimizing across files, so a faster linker cannot gain much.
Remove both lines. Keep the compiler cache (ccache), which does help.

### Why is there an iOS build?

[#1172](https://github.com/scikit-hep/iminuit/pull/1172) added it in September 2026, so that somebody can write an iPhone app with Python that uses iminuit. It follows boost-histogram, another Scikit-HEP package. The review already mentioned the extra maintenance.
It is separate from the Pyodide build ([#1171](https://github.com/scikit-hep/iminuit/pull/1171)), which runs iminuit in the browser and is useful for teaching.

**Is the configuration modern?** Mostly. It uses the iOS support of cibuildwheel 4.3 as documented. Three things can be better:

- **The wheels are never tested.** `test-skip = ["*-ios_*"]` switches the tests off, so `test-sources` and `test-command` for iOS have no effect. cibuildwheel can run tests in the simulator. Try that or delete the two settings.
- **One of the two jobs only builds for the simulator on Intel Macs.** Apple no longer sells these. Dropping it saves a 7-minute job and 3 of 9 files per release.
- The extra package index for NumPy can go when NumPy 2.6 is out: 2.6.0rc1 (2026-12-08) is the first version with iOS files on PyPI.

Dropping iOS completely is also reasonable if nobody uses it. The download numbers on PyPI can help to decide.

### Release

How it works today is in the [maintainer intro](maintainer-intro.md#how-a-release-works). Ideas:

- **A button.** Today the trigger is `git push origin origin/develop:main`. A workflow with "Run workflow" on `develop` could check the version, move `main` forward and start the release.
- **A second pair of eyes.** The `pypi` environment has no rules. With a required reviewer, GitHub asks for a click before the upload.
- **Better tests of the wheels.** Add `scipy` and `matplotlib` to `test-requires` for one Linux and one macOS build.
- **Protect `develop`.** It has no branch protection, so a wrong push goes through.

### Documentation

- "global minimum" does not appear anywhere in the docs ([#639](https://github.com/scikit-hep/iminuit/issues/639)).
- Minor: `docs.yml` builds with Python 3.11 because of the Cython notebook. Check if that is still needed.

## Reports for Minuit2

Found with Minuit2 6.42. Each would remove a workaround here. State of 2026-12-22; the first three are open pull requests, see the [overview](overview.md#minuit2-pull-requests-in-root).

1. `MnHesse` crashes when all parameters are fixed. Submitted as [ROOT #24775](https://github.com/root-project/root/pull/24775).
2. `MnUserParameterState::SetLimits` converts a value that is already converted. Submitted as [ROOT #24773](https://github.com/root-project/root/pull/24773).
3. The precision gets lost when a `MnUserParameterState` is created from a `MinimumState`. Submitted as [ROOT #24774](https://github.com/root-project/root/pull/24774).
4. Constructors should raise an error for wrong sizes; today they only have asserts. Not started. Related: [ROOT #24776](https://github.com/root-project/root/pull/24776) fixes a crash with correct sizes.
5. A public constructor for `MnUserParameterState` with a covariance status would remove the last memory trick in the pickling code. Not written. [#1340](https://github.com/scikit-hep/iminuit/pull/1340) removes the other five without any change in Minuit2.
6. A public way to build a `FunctionMinimum` from a user state, without a `MinimumSeed`. `Minuit.scan()` runs its grid in Python and then needs a `FunctionMinimum` for the result. Today the only way is through `MnSeedGenerator` ([`functionminimum_extra.cpp`](https://github.com/scikit-hep/iminuit/blob/1b4dabc/src/functionminimum_extra.cpp)), which computes the gradient and G2 at the best point (the implementation note in `Minuit.scan`, from 2021). Still true in 6.42: `FunctionMinimum` only has constructors that take a `MinimumSeed`. Related: `MnScan` scans one parameter after the other with a fixed 41 steps, so it cannot replace the grid scan in iminuit. Little to gain: `scan` needs the derivatives for the EDM anyway, and [#1341](https://github.com/scikit-hep/iminuit/pull/1341) simplified the code and its comment.
