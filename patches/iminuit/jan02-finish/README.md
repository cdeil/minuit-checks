# Templates, contours and large counts in iminuit

Evidence for [#1399](https://github.com/scikit-hep/iminuit/pull/1399), [#1400](https://github.com/scikit-hep/iminuit/pull/1400) and [#1402](https://github.com/scikit-hep/iminuit/pull/1402). The changes that are [not filed](../../../contributions/iminuit-prepared.md) come from the same study.

**[#1400](https://github.com/scikit-hep/iminuit/pull/1400), templates with `method="asy"`.** Largest error of the cost against 120 digits, over 300 random points per row:

| Region | Before | After |
|---|---:|---:|
| 1 to 1e4 counts, 1 to 1e6 template entries | 2e-9 | 2e-11 |
| 1 to 1e6 counts, 1e6 to 1e12 entries | 5e-3 | 3e-9 |
| 1 to 1e6 counts, 1e12 to 1e40 entries | 5e5 | 3e-9 |
| 1e6 to 1e12 counts | 2e12 | 5e-3 |

**[#1399](https://github.com/scikit-hep/iminuit/pull/1399), template fits that start with all yields at 0.** Fits of 100 that reach the right minimum:

| Templates | Method | Before | After |
|---|---|---:|---:|
| 1 | `da`, `jsc`, `asy` | 0 | 100 |
| 2 | `da`, `asy` | 0 | 0 |
| 2 | `jsc` | 0 | 7 |

**[#1402](https://github.com/scikit-hep/iminuit/pull/1402), partial contours.** Of 300 fits with a lower limit of 0 for two parameters, 94 on macOS and 112 on Linux return fewer points than requested. They now warn. 77 and 91 of these enclose an area within 10 % of the right one, so they are still drawn.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/jan02-finish) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
