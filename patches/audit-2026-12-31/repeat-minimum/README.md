# MINOS finds a second lower minimum

Evidence for [#24882](https://github.com/root-project/root/pull/24882). A function of one parameter has minima near 0, 1 and 2, each lower than the one before. MINOS from 0 finds the one near 1, fits again, and MINOS then finds the one near 2. Before the change `X()` holds the previous fit, `MinValue()` the new point, and the parameter stays fixed. After it, the minimizer has the fit at the last minimum.

In 10,000 random functions with several minima this happened in 2,025 fits. Before the change none of them could be continued without releasing the parameter by hand. After it all of them can. No ROOT or RooFit test changes its outcome on either system.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/repeat-minimum) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
