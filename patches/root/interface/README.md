# Three additions to the Minuit2 interface

Developed for [iminuit #1351](https://github.com/scikit-hep/iminuit/issues/1351) and not filed.

| Addition | What iminuit could remove |
|---|---|
| Restore a parameter state from everything its getters return | the last copy of a private memory layout |
| Build a `FunctionMinimum` from values, errors and a covariance | the seeds made by hand for `scan`, `hesse` and SciPy results |
| `==` and `!=` for 15 classes | `equal.hpp` |

A second review found that the first is sound (288 states came back exactly), that the second fails for a minimum exactly at a limit, a fixed parameter in a full covariance and an indefinite covariance, and that the third ignores a Hessian from the user.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/interface) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
