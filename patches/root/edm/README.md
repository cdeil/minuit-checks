# A minimum returned from its seed

Evidence for [#24877](https://github.com/root-project/root/pull/24877). MIGRAD returns its start directly if no parameter is free or if the start cannot be used. The function value was then reported as the distance to the minimum (EDM).

| Case | EDM before | After |
|---|---|---|
| all parameters fixed, function value 125 | 125, valid | 0, valid |
| function value NaN or infinite | invalid | invalid |

No ROOT test changes its outcome on macOS arm64 or Linux x86-64. In 252,000 fits no minimum, MINOS error, contour or HESSE result changes.

A start with a negative EDM is a separate change: [negative-seed-edm](../../../contributions/root-queue.md#negative-seed-edm).

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/edm) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
