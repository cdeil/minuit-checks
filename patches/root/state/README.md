# Limits, parameter order and gradients in Minuit2

Three fixes, all merged.

## Look up limits on the right parameter

[#24754](https://github.com/root-project/root/pull/24754). HESSE looked up the limits of a parameter with the wrong index if a fixed parameter came before it. Moving a fixed parameter with limits to the front changed an error from 100,000 to 0.

## Reapply limits in physical units

[#24773](https://github.com/root-project/root/pull/24773). Setting the limits [0, 4] twice moved a start value from 1.5 to 0.01.

## A gradient without second derivatives

[#24781](https://github.com/root-project/root/pull/24781). HESSE returned an error of 0 for 4x² with a gradient. The right one is 0.5.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/state) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
