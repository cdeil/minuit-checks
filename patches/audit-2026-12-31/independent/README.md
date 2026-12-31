# Cross-checks of three ROOT changes

Evidence for [#24878](https://github.com/root-project/root/pull/24878), [#24880](https://github.com/root-project/root/pull/24880) and [#24881](https://github.com/root-project/root/pull/24881). Each check counts the calls inside the function, or compares with a known minimum. macOS arm64 and Linux x86-64 agree.

| Change | Before | After |
|---|---|---|
| [#24878](https://github.com/root-project/root/pull/24878) fixed value outside its limits | the function gets the value outside | it gets the reported value |
| [#24880](https://github.com/root-project/root/pull/24880) contour with limits | 206 calls made, 186 reported | all reported |
| [#24880](https://github.com/root-project/root/pull/24880) MIGRAD that ends with an undefined EDM | calls missing | all reported |
| [#24881](https://github.com/root-project/root/pull/24881) MINOS after SIMPLEX | 40 calls with NaN | none, and a warning |

In 252,000 fits these changes alter only reported counts (27 records on macOS, 18 on Linux), no fitted value.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/independent) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
