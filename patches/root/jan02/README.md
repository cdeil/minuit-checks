# Six changes to Minuit2 and RooFit

Now in the [ROOT queue](../../../contributions/root-queue.md), with numbers and open decisions:

- [Right errors for a function with a large constant](../../../contributions/root-queue.md#derivative-steps-large-fcn)
- [MIGRAD steps back from NaN](../../../contributions/root-queue.md#migrad-nan-guard), and why this belongs in Minuit2 and not in a wrapper
- [Accurate flag after a second fit](../../../contributions/root-queue.md#covariance-accuracy)
- [HESSE has its own call limit](../../../contributions/root-queue.md#hesse-own-budget)
- [EDM goal](../../../contributions/root-queue.md#search-status)

## Callers

[Code in ROOT that uses the RooFit status](../../../contributions/root-queue.md#callers).

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/jan02) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
