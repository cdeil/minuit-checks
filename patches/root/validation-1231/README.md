# Test a change to Minuit2

Now in [validation](../../../validation/README.md). `check.sh`, `prepare.sh`, `prepare-full.sh` and `probe.sh` here call the scripts there.

Evidence for [#24879](https://github.com/root-project/root/pull/24879): on Linux the reference loses 1,424 bytes in 100 allocations in its unit tests. With the change it loses none, and 32 of 32 tests pass with the leak check.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/validation-1231) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
