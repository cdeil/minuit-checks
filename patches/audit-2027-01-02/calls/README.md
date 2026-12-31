# Do Minuit2 and iminuit report all function calls?

Now in [notes/function-calls](../../../notes/function-calls/README.md). In short:

- iminuit counts every call that Minuit2 makes. Only `Minuit.scipy` has a gap.
- ROOT Minuit2 is wrong in 10,494 of 71,975 cases. [#24880](https://github.com/root-project/root/pull/24880) and a [prepared change](../../../contributions/root-queue.md#call-counts-limits) fix all of them.
- MIGRAD can run forever with an analytical Hessian and a NaN gradient: [#24888](https://github.com/root-project/root/pull/24888).
- `ncall` limits each step of `minos()`, not the sum: [#1405](https://github.com/scikit-hep/iminuit/pull/1405).

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2027-01-02/calls) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
