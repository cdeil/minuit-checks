# Questions from reading the code

Seventeen notes that came up while reading the source by hand, each with an answer and what could be done.
Checked on 2026-12-18 against `develop` at [`205f032`](https://github.com/scikit-hep/iminuit/commit/205f032).

## In short

- **Already settled (4):** the editor error, the dummy `RConfigure.h`, the sort before the sum and the module hiding
  are merged or in an open pull request.
- **Small and ready to do (2):** move the coverage settings into `pyproject.toml`, and turn one `assert` into an error.
- **Stays as it is, with a reason (5):** `_version.pyi`, the own annotation classes, the comment about `MnScan`, and
  the size check and the index check in the bindings.
- **Not ours to decide (3):** the licence header of `pdg_format.py`, the fate of `experimental.py`, and removing the
  deprecated API, which would also remove `_deprecated.py`.
- **Needs a closer look (3):** the layout copy in `usertransformation.cpp`, the internal ipywidgets function, and
  `_round`. The last two touch the same lines as a draft pull request.

## The notes

| Where | Note | Answer | What could be done |
|---|---|---|---|
| `src/minuitparameter.cpp:2` | Error in VS Code | The editor does not find the pybind11 headers, because they only exist inside the isolated build | Open: [#1267](https://github.com/scikit-hep/iminuit/pull/1267) |
| `src/RConfigure.h` | Dummy file still needed? | No. Nothing in the standalone Minuit2 includes it | Done: deleted in [#1269](https://github.com/scikit-hep/iminuit/pull/1269) |
| `src/usercovariance.cpp:20` | Is this still true? A bug in Minuit2? | Still true. `MnUserCovariance` only has an `assert` on the length of the data, and release builds drop asserts, so a wrong length reads past the end | Keep the check. Upstream it is a design choice: Minuit2 states its preconditions as asserts throughout |
| `src/userparameterstate.cpp:30` | Still true? Something to improve in Minuit2? | Still true, same reason: the index is only asserted | Keep the check |
| `src/usertransformation.cpp:11` | Still true? Can simplify? | The file copies the private layout of `MnUserTransformation` to pickle it, because the class has no way to set these members. The comment about MSVC cannot be checked without that compiler | Needs a look: the object may be rebuildable from its public parameters, which would remove the copy. Otherwise a constructor upstream |
| `src/iminuit/_deprecated.py:11` | Use an external package? | The standard library has `warnings.deprecated` since Python 3.13, but it cannot switch from `FutureWarning` to `DeprecationWarning` by version. On `develop` only one use is left, `deprecated_parameter` in `cost.py` | Goes away with the [old API](https://github.com/cdeil/minuit-checks/blob/8275e11/ideas.md#1-remove-old-api). No new dependency needed |
| `src/iminuit/_hide_modules.py:6` | What does this do? Needed? | A test helper that makes a package look uninstalled. Needed for the tests, not in the package | Open: [#1292](https://github.com/scikit-hep/iminuit/pull/1292), see [module-hiding.md](module-hiding.md) |
| `src/iminuit/_version.pyi:1` | Still needed in modern Python? | Yes, and it is not about the Python version. `_version.py` is written at build time, so a fresh checkout has none, and the stub tells type checkers what is in it | Keep. The alternative is `importlib.metadata.version("iminuit")`, which removes both files and costs a few milliseconds at import |
| `src/iminuit/cost.py:163` | Sorting is slow. A faster stable sum? | `np.sum` already sums pairwise and is within one unit in the last place | Done: [#1175](https://github.com/scikit-hep/iminuit/pull/1175), see [summation.md](summation.md) |
| `src/iminuit/cost.py:210` | Can this assert go? Does `np.atleast_1d` not guarantee it? | No. `np.atleast_1d` guarantees at least one dimension, the assert asks for exactly one. A 2D input passes the first and fails the second | Replace by a `ValueError`. Part of [asserts](https://github.com/cdeil/minuit-checks/blob/8275e11/ideas.md#3-no-assert-in-library-code) |
| `src/iminuit/experimental.py:13` | Not touched in five years. Stable, remove, keep? | One function, `expanded`, last changed in 2021. It builds functions with `eval`, has one test file and is mentioned in the basic tutorial | A decision for the maintainers: move it to `iminuit.util`, or remove it with a deprecation |
| `src/iminuit/ipywidget.py:10` | Can we use public APIs? | `show_inline_matplotlib_plots` is importable from ipywidgets but not exported there, and the import hides the resulting warnings | Needs a look together with [#1198](https://github.com/scikit-hep/iminuit/pull/1198), which changes the same lines. The public way is to show the figure inside an `Output` widget |
| `src/iminuit/ipywidget.py:295` | Is `_round` needed? Does `round` do the same? | Not the same. `_round` keeps one significant digit, `round` keeps decimal places. The real problem is its use: the minimum and maximum boxes can show another number than the slider uses | Second half of item 45, after #1198 |
| `src/iminuit/minuit.py:984` | Can the scan be simplified or improved upstream? | The comment still holds: `MnScan` scans one parameter after the other with a fixed 41 steps, not the full grid | Keep the Python scan. A full grid scan upstream would be a new feature there |
| `src/iminuit/pdg_format.py:1` | Remove the copyright notice? | The file and its test file carry a BSD 2-Clause text, added by the then maintainer in June 2020 ([#414](https://github.com/scikit-hep/iminuit/pull/414)). No other file in the repository has a licence header; the rest falls under the MIT licence of the repository, and `pyproject.toml` declares `MIT AND LGPL-2.1-or-later` only | Only the copyright holder can change it. Asked in [#1296](https://github.com/scikit-hep/iminuit/issues/1296) |
| `src/iminuit/typing.py:2` | A more modern way to do the typing? | `Gt`, `Ge`, `Lt`, `Le` and `Interval` copy the classes of the `annotated-types` package and are compatible with it; the tests use that package | Keep, unless a dependency on `annotated-types` is wanted. The protocols are current |
| `.coveragerc` | Move to `pyproject.toml`? | Yes, 9 lines become `[tool.coverage.run]` and `[tool.coverage.report]` | Open: [#1295](https://github.com/scikit-hep/iminuit/pull/1295); the coverage report is identical |
