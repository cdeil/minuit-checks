# Function calls after a SciPy fit

[#1313](https://github.com/scikit-hep/iminuit/pull/1313), merged. SciPy returns no gradient for some methods, and iminuit then estimated one with extra calls. These calls could leave the limits of a parameter and were not counted. For acos(x)² on [0, 1] the result was a `ValueError`. Now the steps stay inside the limits, and the calls are counted.

What was tried for HESSE after SciPy is in [the list of experiments](../../../notes/experiments.md#scipy).

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/scipy/probes.md) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
