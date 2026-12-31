# Validation of the local iminuit branches

Each source tree below was extracted from the corresponding commit. Its full macOS arm64 test suite passed with Python 3.14.10, NumPy 2.5.5 and SciPy 1.18.1. All configured hooks passed. The baseline was 1,055 passed and two skipped. The DOI-only change also passed the CFF schema check.

The SciPy HESSE branch is held because the independent quadratic grid found regressions outside the pytest suite. Its source-archive results are recorded below. [Independent evidence](../independent/results.md#scipy-hesse-candidate)

| Branch | Local commit | Passed | Skipped |
|---|---|---:|---:|
| `asy-poisson-limit` | `27f02e68` | 1061 | 2 |
| `binned-empty-mask` | `abbe88c1` | 1059 | 2 |
| `binned-mask-gradient` | `b3569810` | 1056 | 2 |
| `binned-parameterless-gradient` | `f10cf563` | 1059 | 2 |
| `citation-doi` | `d4efd136` | 1055 | 2 |
| `constraint-dense-scale` | `983b2854` | 1070 | 2 |
| `constraint-scale` | `b57cde4b` | 1065 | 2 |
| `contour-incomplete` | `8b400ce0` | 1064 | 2 |
| `contour-rounding` | `82ae89f4` | 1056 | 2 |
| `contour-sigma` | `0b175727` | 1058 | 2 |
| `copy-minuit` | `3fd4e8c3` | 1059 | 2 |
| `cost-mixed-dtypes` | `60dcc90d` | 1062 | 2 |
| `empty-cost-sum` | `8bc077c4` | 1058 | 2 |
| `hesse-wide-limit-test` | `ee789ff5` | 1056 | 2 |
| `mask-input-copy` | `5da51719` | 1056 | 2 |
| `minos-float32-test` | `34853982` | 1056 | 2 |
| `multinomial-deviance-scale` | `bd1b6b7b` | 1060 | 2 |
| `poisson-deviance-scale` | `af30f4e9` | 1058 | 2 |
| `scipy-hesse-step` (held) | `4bb4a81a` | 1057 | 2 |
| `soft-l1-gradient-scale` | `cb78486d` | 1060 | 2 |
| `string-annotations` | `4c3d9c4d` | 1065 | 2 |
| `template-input-shape` | `07afa2f2` | 1057 | 2 |
| `template-weight-scale` | `971aaa08` | 1062 | 2 |
| `template-zero-expectation` | `f70c7112` | 1058 | 2 |
| `unbinned-log-warning` | `fe4d739f` | 1057 | 2 |
| `unbinned-pdf-gradient` | `ed52b979` | 1057 | 2 |

The reviewed develop-based batch excludes the held SciPy patch and includes the local change from #1380. It passed 1,144 tests with two skips and 100% Python statement coverage on macOS. On Linux x86-64 with GCC 16.2.1 and offscreen Qt, 1,145 passed with one skip. The minimal Python 3.11 run used NumPy 1.26.4 and SciPy 1.12.0. It passed 966 tests with 124 skips.

The ROOT master trial is kept separate from this batch. The table shows the focused regression results for both platforms.

| Test | Bundled Minuit2 6.42.00 | ROOT master trial |
|---|---|---|
| MINOS for a float32 objective with precision `1e-7` | Pass | Fail |
| HESSE starting near a wide two-sided limit | Fail | Pass |
