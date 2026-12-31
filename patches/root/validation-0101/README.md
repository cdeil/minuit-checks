# Full ROOT tests of nine changes

Evidence for [#24883](https://github.com/root-project/root/pull/24883), [#24884](https://github.com/root-project/root/pull/24884), [#24885](https://github.com/root-project/root/pull/24885) and [#24886](https://github.com/root-project/root/pull/24886). ROOT with RooFit was built for each change and for all together, on macOS arm64 and Linux x86-64.

| Change | New test fails on the reference | Unit tests, Release / AddressSanitizer / CTest | ROOT, macOS | ROOT, Linux |
|---|---|---|---|---|
| reference | | 30 / 30 / 14 | 720 of 721 | 724 of 725 |
| [#24880](https://github.com/root-project/root/pull/24880) call counts | all five | 35 / 35 / 14 | 720 of 721 | 724 of 725 |
| [#24883](https://github.com/root-project/root/pull/24883) HESSE status | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 |
| [#24884](https://github.com/root-project/root/pull/24884) MINOS status | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 |
| [#24885](https://github.com/root-project/root/pull/24885) weighted data | only with assertions | | 720 of 721 | 724 of 725 |
| [#24886](https://github.com/root-project/root/pull/24886) RooFit MINOS errors | both | | 720 of 721 | 724 of 725 |
| all, with four more | 17 of 19 | 44 / 44 / 14 | 720 of 721 | 724 of 725 |

No existing test changes its outcome. `testHistFactory` fails on the reference too. [How to repeat it](../../../validation/README.md).

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/validation-0101) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
