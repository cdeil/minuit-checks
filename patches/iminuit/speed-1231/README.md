# Speed of the open iminuit changes

Is each change a free win? [bench.py](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/speed-1231/bench.py) times one call of the code that a change touches, with the merge base and with the branch, in the same environment and with the same compiled core. Minimum of two runs of seven repeats each, macOS arm64, Python 3.14, in µs.

| Pull request | What is timed | Before | After | |
|---|---|---:|---:|---|
| [#1389](https://github.com/scikit-hep/iminuit/pull/1389) Poisson deviance | `ExtendedBinnedNLL`, 1000 bins, Numba | 12.4 | 9.1 | faster |
| | the same without Numba | 16.6 | 20.9 | **1.27 times slower** |
| | `ExtendedBinnedNLL`, 20 bins, without Numba | 6.4 | 7.2 | 1.13 times slower |
| | `BinnedNLL`, with and without Numba | | | no change |
| [#1391](https://github.com/scikit-hep/iminuit/pull/1391) unbinned gradient | `UnbinnedNLL` gradient, 1000 points | 12.4 | 12.5 | no change |
| [#1393](https://github.com/scikit-hep/iminuit/pull/1393) big-endian counts | construction of `BinnedNLL` | 5.9 | 6.3 | once per cost function |
| [#1398](https://github.com/scikit-hep/iminuit/pull/1398) `pdg_format` | one value with one error | 2.1 | 2.7 | 1.26 times slower |
| | one value with two errors | 2.6 | 3.8 | 1.47 times slower |
| [#1399](https://github.com/scikit-hep/iminuit/pull/1399) template with zero yield | `Template` value, both methods | | | 0 to 8 % slower |
| | `Template` gradient | | | no change |
| [#1400](https://github.com/scikit-hep/iminuit/pull/1400) asy template cost | `Template(method="asy")` value, 20 bins | 7.7 | 16.3 | **2.1 times slower** |
| | the same, 1000 bins | 38.8 | 60.7 | **1.6 times slower** |
| | gradient, 20 and 1000 bins | | | 1.3 to 1.4 times slower |
| | `Template(method="da")`, the default | | | no change |
| `constraint-scale-small` | `NormalConstraint` value | 1.12 | 1.13 | no change |
| | gradient | 0.68 | 0.81 | 1.19 times slower |
| `scipy-call-counts` | whole `Minuit.scipy` fit, 94 calls of a trivial function | 353 | 371 | 0.2 µs per call |
| `string-annotations-namespace` | `describe` with string annotations | 14.3 | 15.3 | once per cost function |

Without Numba the numbers of #1399 and #1400 are the same within a few percent.

Not timed here: changes that only run once per fit or only in a failure path (contour level, contour warning, `Minuit.scipy` without free parameters) and documentation.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/speed-1231) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
