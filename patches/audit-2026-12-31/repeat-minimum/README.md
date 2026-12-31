# A second lower minimum during MINOS

**Hold for the integrated ROOT and RooFit comparison.** [Patch and unit test](minos-retry-state.patch) against ROOT `5a24534344`. This check is separate from the catalog.

The [one-variable polynomial](repeat-minimum.cxx) has successive minima near 0, 1 and 2. MINOS finds a lower point, the wrapper refits and the retry finds another lower point. The interval fails with status 10. On the reference, `X()[0]` is 0.99876792061633113, `MinValue()` is −0.098247012159043, but evaluating at the returned coordinate gives −0.076041334366915764. The scanned variable is left fixed. Restoring the last unrestricted state keeps the failed interval and returns a matching value with one free parameter.

On macOS arm64 and Linux x86-64, the [targeted grid](grid.cxx) restored 1,404 states per platform (432, 540 and 432 in the three settings) and left 216 unchanged. The first call kept the same status, errors, coordinates, callback count and evaluation trace fingerprint. For those 1,404 cases a second request previously made no evaluations. With the patch all 1,404 succeeded and reached the last minimum within 0.01 after reflection. The [comparison](compare.py) also checks the consistency of the returned value.

On both platforms the regression failed against the reference. The patch passed 31 Release and 31 Debug address-sanitized unit tests, plus 14 standalone CTests. The Linux leak check used the separate matrix control. The broader 252,000-run comparison on each machine showed no changed records. It did not exercise this failure.

Follow the [standalone instructions](../../root/validation-1231/README.md) through the reference build. Run the following in the scratch directory, with `scripts` set as there. Use the same Linux leak-check settings as for the reference.

```sh
study="$scripts/../../audit-2026-12-31/repeat-minimum"
cp "$study/minos-retry-state.patch" patches/
bash "$scripts/check.sh" minos-retry-state
bash "$study/run.sh"
```
