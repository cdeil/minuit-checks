# Second review of the first changes

Evidence for [#1385](https://github.com/scikit-hep/iminuit/pull/1385), [#1389](https://github.com/scikit-hep/iminuit/pull/1389), [#24877](https://github.com/root-project/root/pull/24877), [#24878](https://github.com/root-project/root/pull/24878), [#24879](https://github.com/root-project/root/pull/24879), [#24880](https://github.com/root-project/root/pull/24880) and [#24881](https://github.com/root-project/root/pull/24881).

**What users of iminuit 2.34.0 see**

| Defect | Input | Result |
|---|---|---|
| [#24877](https://github.com/root-project/root/pull/24877) | all parameters fixed, function value 125 | `edm = 125`, valid |
| [#24878](https://github.com/root-project/root/pull/24878) | `a` fixed, limits (−1, 1), then `values["a"] = 2` | shows `a = 1`, the function gets `a = 2` |
| [#24879](https://github.com/root-project/root/pull/24879) | SIMPLEX, 200 parameters, 200,000 calls | memory grows by 350 MB per run, with the change by about 2 MB |

**[#1385](https://github.com/scikit-hep/iminuit/pull/1385), contours that touch a limit.** Of 3,000 fits, 26 raised an error because of rounding, now none. One contour that is really outside still raises.

**[#1389](https://github.com/scikit-hep/iminuit/pull/1389), Poisson deviance.** One bin, exact error 1:

| Count | Before: position, error, valid | After: error |
|---:|---|---:|
| 10⁶ | 0.0000, 0.99987, yes | 1 |
| 10¹⁰ | −0.0026, 0.99658, yes | 1 |
| 10¹¹ | 0.0106, 2.8 × 10⁻⁷, **yes** | 0.999999 |
| 10¹² | 3.2 (the start), 2.5 × 10⁻⁵, **yes** | 1 |
| 10¹⁴ | 3.2, 1.8 × 10⁻⁶, no | 1 |

Time per call: [speed of the open changes](../../patches/iminuit/speed-1231/README.md).

**Tests.** Every new test fails on the reference. With the changes, all unit tests pass in Release and with AddressSanitizer on macOS arm64 and Linux x86-64.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/review-1231) are in the Git history. All changes: [contribution log](../../contributions/README.md).
