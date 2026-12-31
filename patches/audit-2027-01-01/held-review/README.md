# Review of small ROOT changes

Evidence for [#24883](https://github.com/root-project/root/pull/24883), [#24884](https://github.com/root-project/root/pull/24884) and [#24886](https://github.com/root-project/root/pull/24886).

| Change | Before | After |
|---|---|---|
| [#24883](https://github.com/root-project/root/pull/24883) failed HESSE | `Status()` is 300 | 100, as documented |
| [#24884](https://github.com/root-project/root/pull/24884) MINOS that returns early | status of an earlier call, or "new minimum" | 0 |
| [#24886](https://github.com/root-project/root/pull/24886) repeated MINOS in RooFit | the first errors stay | the last errors are stored |

MINOS on an exactly linear function is [prepared](../../../contributions/root-queue.md#minos-linear-profile). All of them passed the [full ROOT tests](../../../patches/root/validation-0101/README.md).

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2027-01-01/held-review) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
