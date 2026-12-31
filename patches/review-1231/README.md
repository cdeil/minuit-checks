# Second review of the first six contributions · 31 December 2026

An independent pass over the first three ROOT and the first three iminuit changes in [the filing order](../../ready.md). References: ROOT `5a24534344`, iminuit `27c13b6c` (2.34.0 plus 16 commits). Machines: macOS arm64 (Apple clang) and Linux x86-64 (GCC 16.2). Both were shared with other jobs, so timings are noisy.

## What users see today

[examples.py](examples.py) runs with iminuit 2.34.0 and shows the three Minuit2 defects from Python.

| Defect | Input | Reported |
|---|---|---|
| EDM of a returned seed | all parameters fixed, function value 125 | `fval = 125`, `edm = 125`, valid |
| Fixed value outside its limits | `a` fixed, limits (−1, 1), then `values["a"] = 2`; cost `(b − a)²` | `values["a"] = 1`, the function is called with `a = 2`, fit result `b = 2` |
| Matrix move assignment | SIMPLEX, 200 parameters, 200,000 calls | the process grows by about 350 MB per run |

## Standalone Minuit2 tests

All nine ROOT branches of the first group were rebuilt from the branch commits with [check.sh](../root/validation-1231/check.sh) on both machines. Each new test fails with the headers and library of the reference. With the change, Release and Debug with assertions and AddressSanitizer pass 31 of 31 unit tests (32 of 32 for the matrix change), and the 14 standalone CTests pass. On Linux the sanitizer ran without the leak check for these builds. With the leak check, the reference reports 1,424 bytes in 100 allocations and `matrix-move-storage` reports nothing. This repeats the [earlier record](../root/validation-1231/tests.tsv).

## SIMPLEX memory

[simplex-leak.cxx](simplex-leak.cxx) minimizes a 200-parameter quadratic three times with a limit of 200,000 calls and prints the growth of the peak resident memory.

| Build | After run 1 | After run 2 | After run 3 |
|---|---:|---:|---:|
| Reference, macOS arm64 | 350.8 MB | 700.5 MB | 1,049.9 MB |
| With `matrix-move-storage`, macOS arm64 | 1.8 MB | 2.1 MB | 2.7 MB |
| Reference, Linux x86-64 | 302.1 MB | 603.5 MB | 904.7 MB |
| With `matrix-move-storage`, Linux x86-64 | 0.9 MB | 1.1 MB | 1.1 MB |

Each replaced vertex loses one vector of 200 doubles. 200,000 × 1,600 bytes is 320 MB.

## Contour rounding in iminuit

[contour_probe.py](contour_probe.py) fits 3,000 new correlated quadratics with random centers, scales and limits (seed 7) and requests an interpolated contour.

| iminuit | Contours returned | `RuntimeError` at rounding level | `RuntimeError` for a point clearly outside |
|---|---:|---:|---:|
| develop | 2,961 | 26 | 1 |
| `contour-rounding` | 2,987 | 0 | 1 |

The largest violation among the 26 was 1.2 × 10⁻¹⁶ of the coordinate scale. All returned points are inside the limits. In 12 further fits Minuit2 returned no contour points, which is a separate topic.

## Poisson deviance in iminuit

[poisson_probe.py](poisson_probe.py) compares `poisson_chi2` with a 60-digit reference, and fits one bin with expectation `n + √n · q`, whose HESSE error is exactly 1.

| Count in the bin | develop: q, error, valid | With the change: error |
|---:|---|---:|
| 10⁶ | 0.0000, 0.999871, yes | 1 |
| 10⁸ | 0.0000, 0.998786, yes | 1 |
| 10¹⁰ | −0.0026, 0.99658, yes | 1 |
| 10¹¹ | 0.0106, 2.8 × 10⁻⁷, **yes** | 0.999999 |
| 10¹² | 3.2 (the start), 2.5 × 10⁻⁵, **yes** | 1 |
| 10¹³ | 3.2, 8.1 × 10⁻⁶, no | 1 |
| 10¹⁴ | 3.2, 1.8 × 10⁻⁶, no | 1 |

Relative error of the deviance of one bin against the reference, worst of 200 draws per cell, for counts between 1 and 10¹⁶:

| \|μ − n\| / n | develop | With the change |
|---|---:|---:|
| 10⁻⁶ | 0.2 % to 3.5 % | 2.8 × 10⁻¹⁶ |
| 10⁻⁴ | 2 × 10⁻⁷ to 5 × 10⁻⁶ | 2.6 × 10⁻¹⁶ |
| 10⁻³ (where the series starts) | 1 × 10⁻⁹ to 3 × 10⁻⁸ | 6 × 10⁻¹⁰ to 1 × 10⁻⁸ |
| 10⁻² | 2 × 10⁻¹¹ to 4 × 10⁻¹⁰ | same |

The first version of the branch (`1fa3f258`) had a defect that the second review found: with counts in single precision and without Numba, the two logarithms had different precision, and the cost jumped where the series starts (17.95 in place of 24.22 in the new test `test_poisson_chi2_float32_counts`). Commit `8a5ccb24` converts the counts to the common floating-point type first. It also computes the gradient factor as `(μ − n) / μ` everywhere, which needs no mask.

[poisson_timing.py](poisson_timing.py), best of nine interleaved repetitions, microseconds per call:

| Bins | Value with Numba: develop → change | Value without Numba | Gradient |
|---:|---|---|---|
| 20 | 1.0 → 0.7 | 6.7 → 13.4 | 4.0 → 3.4 |
| 1,000 | 10.9 → 6.0 | 16.7 → 25.4 | 6.2 → 6.2 |
| 100,000 | 1,017 → 546 | 924 → 1,110 | 164 → 173 |

On develop, `poisson_chi2` with two-dimensional arrays fails inside Numba with an `AssertionError`. With the change such input uses the NumPy implementation.

## Tests of the iminuit branches

Python-only branches, tested with the compiled module of the reference on macOS arm64, Python 3.14.

| Branch | New tests on develop | Full suite |
|---|---|---|
| `contour-rounding` `82ae89f4` | 1 fails (`RuntimeError`) | 1,043 passed, 4 skipped |
| `minos-float32-test` `34853982` | passes, as intended; fails with the build against ROOT master (the interval of the mean is invalid) | 1,043 passed, 4 skipped |
| `poisson-deviance-fit` `8a5ccb24` | 5 fail | 1,048 passed, 4 skipped; `tests/test_cost.py` without Numba 332 passed |

## Second group

The five call-count changes (`all-fixed-calls`, `parameter-scan-calls`, `hesse-analytical-calls`, `nan-edm-calls`, `contour-border-calls`) add their tests at the same place, so as separate pull requests the second one conflicts. The branch `call-counts` stacks them as five commits. It passes 35 of 35 unit tests in Release and in Debug with AddressSanitizer and the 14 CTests on both machines.

| Branch | What the reference does in the new test |
|---|---|
| `contour-border-calls` | 68 calls made for an 8-point contour at a limit, 48 reported |
| `minos-covariance` | MINOS after SIMPLEX makes 40 calls with NaN parameters and reports 10 |

iminuit, new tests on develop and full suite with the change (macOS arm64):

| Branch | New tests on develop | Full suite |
|---|---|---|
| `contour-sigma` `0b175727` | 3 fail. At 9 sigma `mncontour` ends in an `AxisError`; at 8 sigma the level is 68.68 for an exact 68.64 | 1,045 passed, 4 skipped |
| `copy-minuit` `3fd4e8c3` | 4 fail. Changing a value in the copy changes the original | 1,046 passed, 4 skipped |
| `citation-doi` `d4efd136` | The current DOI is the Zenodo record of v2.21.0 (March 2023) | no code |

All eleven branches of both groups merge without conflicts. Together: iminuit 1,057 passed and 4 skipped; standalone Minuit2 40 of 40 unit tests in Release and in Debug with AddressSanitizer, 14 CTests.

`unbinned-log-warning` is not in this group. Without Numba, iminuit 2.31.1, 2.33.0 and develop all emit the NumPy warning, so its title ("restore") needs checking first.
