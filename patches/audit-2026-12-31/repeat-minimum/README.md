# A second lower minimum during MINOS

Two alternative patches against ROOT `5a24534344`, each with a unit test. Use one of them.

- [minos-retry-refit.patch](minos-retry-refit.patch) refits from the second discovery. **Preferred.**
- [minos-retry-state.patch](minos-retry-state.patch) returns to the fit before the second discovery.

Neither changed the outcome of any ROOT or RooFit test on macOS arm64 or Linux x86-64. This check is separate from the catalog.

## The defect

When MINOS finds a lower minimum, `Minuit2Minimizer::GetMinosError` releases the scanned parameter, refits and runs MINOS once more. If that retry finds yet another lower minimum, the request fails and the minimizer keeps the profile point with the scanned parameter fixed. `X()` still holds the previous fit.

The [one-variable polynomial](repeat-minimum.cxx) has successive minima near 0, 1 and 2. A fit from 0 with an error definition of 0.2 gives, after one MINOS request:

| Build | `X()[0]` | `MinValue()` | Function at `X()` | Free parameters | Second MINOS request |
| --- | ---: | ---: | ---: | ---: | --- |
| Reference | 0.9988 | −0.0982 | −0.0760 | 0 | refused without an evaluation |
| `minos-retry-state` | 0.9988 | −0.0760 | −0.0760 | 1 | valid, moves to 2 |
| `minos-retry-refit` | 2.0000 | −0.1000 | −0.1000 | 1 | valid at 2 |

[The same function in ROOT and RooFit](consumers.C) shows the effect on callers. The `Fitter` example has an extra independent parameter.

- On the reference, `ROOT::Fit::Fitter::CalculateMinosErrors` cannot update its result because the number of free parameters differs. The result stays at x = 0 with status 0 and is marked valid, although MINOS has found two lower minima. With either patch the result follows the minimizer, to 1 or to 2.
- On the reference, `RooMinimizer::minos` saves a likelihood value that does not belong to the saved parameters, and a parameter error of 0. With either patch the value matches and the error is positive.

## Which state to return

A new minimum found the first time leads to a refit. `minos-retry-refit` does the same the second time, without a third MINOS run. `minos-retry-state` discards the location of the lower point, which the reference still holds. After the failed request, releasing the parameter and minimizing reaches the lower minimum on the reference. With `minos-retry-state` it stays at the higher one.

The [random chains of wells](wells.cxx) are independent of the polynomial. There are 10,000 fits with 1, 2, 3, 5 or 10 parameters, three to five wells, correlated and badly scaled parameters, some limits and fixed parameters. A second discovery occurred in 2,025 fits on macOS and 2,015 on Linux. No other fit changed. At the first such request, the MINOS status and both reported errors were unchanged by either patch.

| Action right after the failed request | Outcome | Reference | `state` | `refit` |
| --- | --- | ---: | ---: | ---: |
| `Minimize` | valid with all parameters free | 0 | 2,025 | 2,025 |
| `Minimize` | reaches the discovered level | 2,025 | 0 | 2,025 |
| `ReleaseVariable`, `Minimize` | reaches the discovered level | 2,025 | 0 | 2,025 |
| `GetMinosError` | valid interval | 0 | 1,293 | 1,853 |

These are the macOS counts. All 2,015 Linux cases have the same pattern, with 1,275 and 1,838 valid intervals in the last row. The full tables are [macOS state](wells-state-macos.tsv), [macOS refit](wells-refit-macos.tsv), [Linux state](wells-state-linux.tsv) and [Linux refit](wells-refit-linux.tsv).

The tables also follow two MINOS passes over all parameters. After every request `MinValue()` matched the function at `X()` and no parameter stayed fixed with either patch. The reference failed this check after 3,670 requests in the first pass on macOS and 3,632 on Linux.

| Intervals against the reference | macOS gained | macOS lost | Linux gained | Linux lost |
| --- | ---: | ---: | ---: | ---: |
| `state`, first pass | 0 | 0 | 0 | 0 |
| `state`, second pass | 1,072 | 2 | 1,047 | 1 |
| `refit`, first pass | 27 | 2 | 27 | 1 |
| `refit`, second pass | 1,540 | 2 | 1,519 | 3 |

The two builds follow different paths from the first failed request on. In each lost case the patched build started the request from a different fit or used it to move to a lower minimum.

`refit` has one disadvantage. If the function [falls without a lower bound](runaway.cxx) beyond the second discovery, the refit fails and the previously valid fit becomes invalid. `state` keeps the valid fit until the next MINOS request. The existing refit after a first discovery already has this effect. No refit failed in the 10,000 chains.

## The 216 cases without a repair

The [targeted grid](grid.cxx) has 1,620 polynomial fits per platform. `state` repaired 1,404 of them (432, 540 and 432 in the three settings). The remaining 216 are the fits without limits on the scanned parameter and with an error definition of 0.28. Their retry succeeded with a valid interval, so there was nothing to repair. They are identical with and without the patch. For the other 1,404 the first request kept its status, errors, coordinates, callback count and evaluation trace. A second request made no evaluations on the reference. With the patch all of them succeeded and reached the last minimum within 0.01 after reflection. The [comparison](compare.py) checks each of these statements.

## Tests

| | macOS arm64 | Linux x86-64 |
| --- | ---: | ---: |
| New unit test against the reference, either patch | fails | fails |
| Unit tests, Release, either patch | 31 of 31 | 31 of 31 |
| Unit tests, Debug with AddressSanitizer, either patch | 31 of 31 | 31 of 31 |
| Standalone CTests, either patch | 14 of 14 | 14 of 14 |
| ROOT with RooFit, reference | 720 of 721 | 724 of 725 |
| ROOT with RooFit, `minos-retry-state` | 720 of 721 | 724 of 725 |
| ROOT with RooFit, `minos-retry-refit` | 720 of 721 | 724 of 725 |
| Tests with a different outcome, either patch | 0 | 0 |

The one failure is `gtest-roofit-histfactory-testHistFactory` in every build. The reference was rebuilt in the same tree as the patches and agrees by name with the earlier reference build. On Linux the reference and both patches leak 1,424 bytes in 100 allocations in the unit tests. With the separate matrix assignment repair the leak check passes for all three. The broader 252,000-run comparison on each machine showed no changed record for either patch. It does not exercise this failure.

## Repeating it

Follow the [standalone instructions](../../root/validation-1231/README.md) through the reference build. Run the following in the scratch directory, with `scripts` set as there. Use the same Linux leak-check settings as for the reference.

```sh
study="$scripts/../../audit-2026-12-31/repeat-minimum"
cp "$study"/minos-retry-{state,refit}.patch patches/
bash "$scripts/check.sh" minos-retry-state
bash "$scripts/check.sh" minos-retry-refit
bash "$study/run.sh"
bash "$study/wells.sh"
```

`run.sh` covers `minos-retry-state` only. `wells.sh` compares both and writes one table per patch. After the full ROOT build, run `build/bin/root.exe -b -q -l "$study/consumers.C"` for each variant.
