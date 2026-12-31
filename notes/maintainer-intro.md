# iminuit in five minutes, for maintainers

Checked against `develop` at [`3535e3e`](https://github.com/scikit-hep/iminuit/tree/3535e3e1273c7f00b92d8748f7a7923c01253a64) on 2026-12-17.
Where pull request [#1215](https://github.com/scikit-hep/iminuit/pull/1215) (approved, not merged yet) changes something, this page says so.

## The big picture

```text
user code:   m = Minuit(cost, a=1, b=2); m.migrad(); m.hesse(); m.minos()
                 │
Python       src/iminuit/minuit.py     class Minuit: the public API, about 2900 lines
             src/iminuit/cost.py       ready-made cost functions (LeastSquares, UnbinnedNLL, Template, …)
             src/iminuit/util.py       describe(), views (m.values, m.limits), result objects (FMin, Param, Matrix)
                 │
binding      iminuit._core             compiled module, built from src/*.cpp with pybind11
                 │
C++          Minuit2                   MIGRAD, HESSE, MINOS; comes from a git submodule in extern/
```

Everything a user imports starts in [`src/iminuit/__init__.py`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/__init__.py):
`Minuit`, `minimize` (a SciPy-like wrapper) and `describe`.

## What happens in a fit

1. `Minuit(cost, a=1, b=2)` asks `describe(cost)` for the parameter names. `describe` tries several sources:
   an explicit `_parameters` attribute, the signature, and as a last resort the docstring.
2. The constructor wraps the Python function in a C++ object, `FCN`
   ([`minuit.py:735`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L735),
   [`src/fcn.cpp`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/fcn.cpp)).
   `FCN` implements Minuit2's interface `FCNBase`, so Minuit2 can call back into Python.
   It also checks for NaN and wrong sizes, and counts calls.
   A numba `cfunc` is called directly through its address, without Python in between.
3. `m.migrad()` creates `MnMigrad(fcn, state, strategy)` and calls it. If the fit does not converge,
   Python repeats it, with a Simplex step in between
   ([`minuit.py:2905`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/src/iminuit/minuit.py#L2905)).
4. The result is a C++ `FunctionMinimum`. Python wraps it in `FMin`, `Params` and `Matrix`, which also
   produce the tables for terminals and notebooks (`_repr_text.py`, `_repr_html.py`).

`m._last_state` (an `MnUserParameterState`) holds the current values, errors, limits and fixed flags.
`m.values`, `m.errors`, `m.limits` and `m.fixed` are views on it.

## The files

| Path | What it is |
|---|---|
| `src/iminuit/minuit.py` | `Minuit`: algorithms, profiles, contours, plots |
| `src/iminuit/cost.py` | Cost functions. The inner loops are compiled with numba if it is installed |
| `src/iminuit/util.py` | `describe`, views, result classes, helpers |
| `src/iminuit/ipywidget.py`, `qtwidget.py` | `m.interactive()` for notebooks and for Qt |
| `src/iminuit/pdg_format.py`, `_repr_*.py` | Rounding and tables |
| `src/*.cpp`, `src/*.hpp` | The bindings, about 1300 lines, one file per Minuit2 class. `main.cpp` calls all `bind_*` functions |
| `src/pybind11.hpp` | Must be included instead of the pybind11 headers. It makes `std::vector<double>` a NumPy array instead of a list |
| `src/functionminimum_extra.cpp` | Builds a `FunctionMinimum` from outside Minuit2, for `m.scipy()` and for external results |
| `tests/` | pytest. Tests of optional packages skip themselves when the package is missing |
| `doc/` | Sphinx pages, changelog, tutorial notebooks, release instructions |
| `bench/`, `doc/plots/bench.py` | Benchmarks, not run by CI; see [benchmarks.md](benchmarks.md) |
| `.ci/release_check.py`, `version.py`, `python_releases.py` | Small helpers for the release workflow and nox |

## How `_core` is built

Nothing is compiled by hand. `pip install .` or `uv sync` does this:

1. `pyproject.toml` names the build backend [scikit-build-core](https://scikit-build-core.readthedocs.io).
   pip or uv creates a temporary environment and downloads scikit-build-core and pybind11 from PyPI into it.
   So pybind11 is neither in the repository nor needed by users; it only has header files, which are compiled into `_core`.
2. scikit-build-core writes `iminuit/_version.py` from the version in `pyproject.toml` and runs CMake.
3. [`CMakeLists.txt`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/CMakeLists.txt) finds pybind11 and calls
   `pybind11_add_module(_core …)` with `src/*.cpp` and the Minuit2 sources. Minuit2 is linked statically,
   so the result is one file, for example `_core.cpython-314-darwin.so`.
4. The file goes into the wheel next to the Python files, as `iminuit/_core….so`. Object files stay in
   `build/<wheel tag>/` so that the next build is faster.

Minuit2 comes from a git submodule. Today that is all of ROOT (`extern/root`, 1.7 GB on disk), and `CMakeLists.txt` lists 44 source files by hand.
[#1215](https://github.com/scikit-hep/iminuit/pull/1215) replaces it by `extern/Minuit2`, the standalone copy of
Minuit2 6.42 with its own CMake file. That removes the list, and the download shrinks to 2 MB.

## Getting started

You need [uv](https://docs.astral.sh/uv/) and a C++ compiler. In an existing clone, fetch the submodule first. Without it, the build stops with "Cannot find source file".

```bash
git submodule update --init --depth 1
```

Then this creates `.venv`, builds iminuit and runs all tests (half a minute on a current Mac):

```bash
uv run pytest -n auto
```

| Task | Command |
|---|---|
| Rebuild after a change in C++ | `uv sync --reinstall-package iminuit` |
| ruff, mypy, clang-format, … | `uvx prek run -a` or `uvx pre-commit run -a` |
| Build the documentation | `uvx nox -s doc` |
| Tests with the oldest supported versions | `uvx nox -s mintest` |

nox does not have to be installed, and it is not needed for daily work ([details](https://github.com/cdeil/minuit-checks/blob/8275e11/ideas.md#is-nox-needed)).

## What CI does

| Workflow | When | What |
|---|---|---|
| `test.yml` | pull requests that touch code | Five combinations of system, Python and NumPy |
| `coverage.yml` | pull requests; pushes to `develop` | All tests with all optional packages, result on Coveralls |
| `docs.yml` | every pull request; pushes to `main` | Builds the pages and runs the notebooks. Only `main` publishes them |
| `release.yml` | pushes to `main`; pull requests that touch it or `pyproject.toml` | All wheels, see below |
| pre-commit.ci | every pull request | Linters and formatters; commits fixes itself |

Pull requests from first-time contributors need a click on "Approve and run" before anything starts.

`release.yml` also builds for the browser (Pyodide, for teaching) and for iOS (for iPhone apps written in Python).
Both were added in September 2026. More on [iOS](https://github.com/cdeil/minuit-checks/blob/8275e11/ideas.md#why-is-there-an-ios-build), [uv and Python](https://github.com/cdeil/minuit-checks/blob/8275e11/ideas.md#why-does-testyml-install-both-uv-and-python)
and [mold](https://github.com/cdeil/minuit-checks/blob/8275e11/ideas.md#is-mold-still-useful).

## How a release works

It is automatic. The trigger is a push to `main`, not a tag and not a button.
The steps are documented in [`doc/release.md`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/doc/release.md).

**What a maintainer does:**

1. On `develop`, in a pull request: raise `version` in `pyproject.toml` and run `python doc/update_changelog.py`,
   which fills `doc/changelog.rst` from the git log. Edit the text by hand where needed.
2. Merge that pull request.
3. Move `main` forward to `develop`. `main` only accepts a linear history, so this is a fast-forward:

   ```bash
   git fetch origin
   ```

   ```bash
   git push origin origin/develop:main
   ```

**What GitHub does then** ([`release.yml`](https://github.com/scikit-hep/iminuit/blob/3535e3e1273c7f00b92d8748f7a7923c01253a64/.github/workflows/release.yml)):

1. `release_check` stops the run unless the version is new, i.e. it has a changelog entry, no git tag and no PyPI release.
2. `wheels`, `pyodide`, `ios` and `sdist` build and test all packages. The last release had 88 files.
3. `upload` publishes them to PyPI. It uses trusted publishing, so no password or token is stored.
4. `release` creates the tag `v<version>` and the GitHub release with generated notes.
5. `docs.yml` publishes the documentation. conda-forge notices the new PyPI version by itself.

The 2.33.0 run took 28 minutes, from the push to the GitHub release.
If a wheel fails, nothing is uploaded: fix it on `develop` and push `main` again.

**Good to know**

- Do not merge `develop` into `main` with a pull request on GitHub. The repository only allows squash merges,
  so `main` and `develop` would no longer share their history.
- "Run workflow" on the Actions page works too, but only publishes when it runs on `main`.
- To test all wheels before a release, open the version pull request. It touches `pyproject.toml`, so every wheel is built
  without being published.
- The `pypi` environment has no required reviewer. Anyone who can push to `main` can publish.

**Could be better** (details in [ideas.md](https://github.com/cdeil/minuit-checks/blob/8275e11/ideas.md#release-and-ci))

- A real button: start a workflow by hand on `develop` that checks the version and moves `main` itself.
- The contributor guide links to `doc/README.md`, which does not exist. It means `doc/release.md`.
