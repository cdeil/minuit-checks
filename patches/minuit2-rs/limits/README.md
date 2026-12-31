# Covariance after a change of units in minuit2-rs

## Review the covariance fix on its own

[minuit2-rs #70](https://github.com/machine-made/minuit2-rs/pull/70), merged. A parameter in the middle of its limits [0, 4s] with a variance of s²: for s = 1 the internal variance is 0.25, for s = 10⁻¹² it was 0. The code compared a slope with a fixed number, so an ordinary parameter in small units looked as if it was at a limit.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/minuit2-rs/limits) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
