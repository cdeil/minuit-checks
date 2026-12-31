# Why do the tests hide modules?

Background: item 54 of [#1192](https://github.com/scikit-hep/iminuit/issues/1192) is a bug in `hide_modules`.
Before fixing it, the question was what this helper is for and whether it can go. Checked on 2026-12-18 against
`develop` at [`205f032`](https://github.com/scikit-hep/iminuit/commit/205f032).

## In short

- **What it is:** [`src/iminuit/_hide_modules.py`](https://github.com/scikit-hep/iminuit/blob/205f032/src/iminuit/_hide_modules.py),
  52 lines. Inside `with hide_modules("numba", reload="iminuit.cost"):` the import of numba fails as if numba were
  not installed, and `iminuit.cost` is imported again so that it takes its path without numba.
- **Who uses it:** only the tests, 29 calls in 8 test files. No library code uses it. It is still installed with
  every wheel, because it lives in the package.
- **Why it exists:** iminuit has seven optional packages and code for the case that each is missing. The coverage job
  installs all of them, so that code only runs when a package is hidden. Coveralls fails a pull request when the
  coverage drops, and it is at 99.6 %.
- **Can it be deleted?** Not without a replacement: the messages "Please install …" and the comparison of the numba
  and NumPy versions would go untested.
- **Is there a better way?** Yes. A helper of 22 lines built on pytest's `MonkeyPatch`, placed in `tests/`, passes
  876 of the 877 tests. The one failure is a test of an internal detail of the old helper. It restores everything by
  construction, which removes the bug of item 54, and it is no longer installed.

## What it does

1. It takes the named modules and their submodules out of `sys.modules` and remembers them.
2. It puts a finder at the front of `sys.meta_path` that raises `ModuleNotFoundError` for these names.
3. It forgets the modules listed in `reload`, so the next import runs their code again.
4. At the end it forgets the reloaded modules once more, removes the finder and puts the hidden modules back.

It was added in 2023 ([#873](https://github.com/scikit-hep/iminuit/pull/873)), made to restore its state in August 2026
([#1151](https://github.com/scikit-hep/iminuit/pull/1151)) and made safe against exceptions in September 2026
([#1167](https://github.com/scikit-hep/iminuit/pull/1167)). Item 54 is the third repair.

## Where it is used

| Test file | Hidden | What the test checks |
|---|---|---|
| `test_without_numba.py` | numba, with a fresh `iminuit.cost` | Six functions give the same result with and without numba |
| `test_without_scipy.py` | SciPy | `mncontour` and `minos` work for the usual confidence levels and raise for others; an interpolated contour warns |
| `test_without_matplotlib.py` | matplotlib | The HTML of a fit result has no plot |
| `test_without_ipywidgets.py` | ipywidgets | `interactive()` raises "Please install ipywidgets" |
| `test_without_pyside6.py` | PySide6, IPython, all Qt bindings | `interactive()` raises "Please install PySide6" |
| `test_repr.py` | unicodeitplus | Names in `$...$` without the package |
| `test_util.py` | ipykernel, json | The progress bar without a notebook; two tests of the helper itself |
| `test_hide_modules.py` | numba | Three tests of the helper itself |

## Does continuous integration not cover this anyway?

Partly. The test workflow has five jobs, and three of them run without numba, matplotlib, ipywidgets and PySide6
(Windows with NumPy only, PyPy with nothing extra, Python 3.15 with NumPy and SciPy). There the NumPy versions of the
cost functions run for real. But the `test_without_*` files are skipped in those jobs, because they compare against
the installed package, and no job checks the "Please install …" messages without the helper.

The coverage job is a single job with everything installed. Without hiding, the lines for a missing package never run
there, and the coverage check fails.

## The bug of item 54

After a block with `reload=`, the reloaded module stays forgotten. The next import creates a second copy of, say,
`iminuit.cost` with new classes. Test files that imported `LeastSquares` at collection time still hold the old class,
and pickling one of its objects fails, because `iminuit.cost.LeastSquares` now is another object.

Reproduced: `tests/test_without_numba.py` followed by `tests/test_cost.py::test_LeastSquares_pickle` in one process
fails on `develop` with a `PicklingError`. The suite passes today only because of the order in which the files are
collected, and the `--ff` option of pytest can change that order.

## Options

| Option | Change | For | Against |
|---|---|---|---|
| 1. Fix the helper | Branch `hide-modules-restore`, +29 lines: the original modules are put back | Smallest change | Still a hand-made helper, still installed |
| 2. Replace it by a helper on pytest's `MonkeyPatch`, in `tests/` | 22 lines instead of 52; eight test files change one import; two tests of old internals go | Restores everything by construction, not installed any more | Touches nine files |
| 3. Avoid the fresh import where possible | Compare `_chi2_np` and `_chi2_nb` directly, which `cost.py` already keeps side by side. Then "the import fails" is one line: `monkeypatch.setitem(sys.modules, "scipy", None)` | Least machinery | All 29 uses need a look; the widget modules decide at import time and still need a fresh import |
| 4. No hiding, coverage from several jobs | Measure coverage in jobs with different packages and combine | Nothing is simulated | Larger change of the workflows, slower, and the comparison of numba with NumPy needs option 3 anyway |
| 5. Exclude the fallbacks from coverage and delete the tests | `# pragma: no cover` | Least code | The fallbacks are untested |

The prototype for option 2, as tried here:

```python
@contextlib.contextmanager
def hide_modules(*modules, reload=None):
    reload = () if reload is None else (reload,) if isinstance(reload, str) else reload
    with pytest.MonkeyPatch.context() as mp:
        for name in tuple(sys.modules):
            if any(name == m or name.startswith(m + ".") for m in modules):
                mp.setitem(sys.modules, name, None)  # import raises ModuleNotFoundError
        for m in modules:
            mp.setitem(sys.modules, m, None)
        for name in reload:
            mp.delitem(sys.modules, name, raising=False)
            parent, _, child = name.rpartition(".")
            if parent in sys.modules:
                mp.delattr(sys.modules[parent], child, raising=False)
        yield
```

With it, 876 of 877 tests pass, and the order that fails on `develop` passes. The failing test asserts that a hidden
module is absent from `sys.modules`; with this approach it is present with the value `None`, which is how Python
itself marks a blocked import. The old helper also hides every module whose name starts with the given text, so
hiding `json` would hide `jsonschema` too; the prototype matches whole names.

## Suggestion

Option 2. It is submitted as [#1292](https://github.com/scikit-hep/iminuit/pull/1292) (+108 −125 in 10 files): 877 tests pass in the default
order, with the `test_without_*` files first, in reverse file order and with three workers, and the same 14 lines are
missed by coverage as on `develop`. It keeps the tests, removes the helper from the installed package, makes the bug of item 54 impossible and
is less code than today. Option 1 is the fallback if the change should stay as small as possible before the release.
