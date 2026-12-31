# MINOS at a limit and in small units

Evidence for [#24753](https://github.com/root-project/root/pull/24753), merged. [Try the photon example](https://christophdeil.com/minuit-checks/scaling/photons.html). The [programs](../../../checks/root/README.md) are still here.

- **Minimum exactly on a limit.** For x² + y² with x ≥ 1 the interval is [1, √2]. MINOS shortened its step to zero and lost the direction. Now it reports the limit at once.
- **Small units.** The distance to a limit was compared with a fixed number. For a parameter of size 10⁻¹² an interval of [1.4, 1.6] became the full range [0, 4], and was valid. Now the distance is compared in units of the step.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/minos) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
