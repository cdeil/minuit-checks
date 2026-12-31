# Weighted one-dimensional data

Evidence for [#24885](https://github.com/root-project/root/pull/24885), merged. `ROOT::Fit::UnBinData data(2, 1, true);` stopped in programs compiled with assertions, because four constructors counted the weight as a coordinate. Ten input forms were checked, and 1,200 fits per system are unchanged.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/weighted-input) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
