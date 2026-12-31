# Review of changes to the cost functions

Evidence for [#1391](https://github.com/scikit-hep/iminuit/pull/1391), [#1393](https://github.com/scikit-hep/iminuit/pull/1393), [#1394](https://github.com/scikit-hep/iminuit/pull/1394) and [#1396](https://github.com/scikit-hep/iminuit/pull/1396).

| Input | Before | After |
|---|---|---|
| Unbinned fit of 1,000 values and one outlier at 50, with a gradient | invalid after 8,073 calls | valid after 28 calls |
| Histogram with big-endian counts, as in FITS files, with Numba | `TypingError` | works |
| Mask array edited after it was assigned | error from Numba | mask unchanged |
| Masked `BinnedNLL`, model 28 standard deviations away | gradient wrong by a factor of 19, NaN from 29 | agrees with finite differences |

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/jan01-review) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
