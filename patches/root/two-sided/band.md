# Two-sided limits: where to switch the formula

Decided and merged in [#24707](https://github.com/root-project/root/pull/24707). Close to a limit, 1 + sin(u) loses digits, and another formula keeps them. The question was where to switch.

| Use the exact formula within | RooFit tests on Linux |
|---|---:|
| 25 % of the range at each end (first draft) | 139 of 141 |
| 1 % | 141 of 141 |
| the old guard only, 0.0000015 % | 141 of 141 |

At 1 % the plain formula loses two digits at most, and all fits further inside keep their numbers. [Compare the formulas](https://christophdeil.com/minuit-checks/transforms/precision.html). The [programs](../../../checks/root/README.md) are still here.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/two-sided/band.md) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
