# The ROOT queue: eleven pull requests, checked together

Three studies prepared changes to Minuit2 and RooFit independently: [function calls](../../audit-2027-01-02/calls/), [messages and status](../../audit-2027-01-02/messages/), and [six fixes](../jan02/). This is one consistent set from all of them, plus five older branches. Reference is [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6).

ROOT allows ten open pull requests per contributor, so small related fixes share one, with one commit each. All eleven merge without conflicts with the ten that are open ([#24877](https://github.com/root-project/root/pull/24877) to [#24886](https://github.com/root-project/root/pull/24886)). Forty random orders give the same tree.

| # | Patch | What it does | Impact | After |
|---|---|---|---|---|
| 1 | [migrad-derivative-safety](patches/migrad-derivative-safety.patch) | Endless loop in MIGRAD and out-of-bounds access in SIMPLEX with analytical second derivatives | medium, rare but serious | |
| 2 | [derivative-steps-large-fcn](../jan02/patches/derivative-steps-large-fcn.patch) | Right errors if the function has a large constant | high | |
| 3 | [covariance-accuracy](patches/covariance-accuracy.patch) | No "accurate" covariance after a shift of the diagonal, or in a second fit from an approximate one | medium | 2 |
| 4 | [negative-seed-edm](patches/negative-seed-edm.patch) | A fit that never started because of a negative EDM is not a valid minimum | medium, rare | #24877 |
| 5 | [migrad-nan-guard](../jan02/patches/migrad-nan-guard.patch) | MIGRAD steps back if the function is NaN | high | |
| 6 | [minos-linear-profile](../validation-0101/patches/minos-linear-profile.patch) | MINOS on a linear profile | low | |
| 7 | [hesse-own-budget](../jan02/patches/hesse-own-budget.patch) | HESSE after MIGRAD has its own call limit | medium | 2 |
| 8 | [call-counts-limits](patches/call-counts-limits.patch) | The remaining wrong call counts, the limit of the combined minimizer, OpenMP, documentation | low | 7 |
| 9 | [roofit-fit-status](patches/roofit-fit-status.patch) | The RooFit status tells why a fit failed | medium | |
| 10 | [message-output](patches/message-output.patch) | A fit does not hide or break messages of other threads | medium with threads | |
| 11 | [search-status](patches/search-status.patch) | Why MIGRAD, MINOS or a contour stopped, as data | medium for front ends | |

"After" is a hard dependency for #24877 only. The others give the better result in this order. The patch of 4 applies on top of #24877. [queue-merged](patches/queue-merged.patch) is everything together, the open pull requests included.

## Overlaps

The studies looked at related symptoms. Where two patches touch the same thing:

| Patches | Finding | Result |
|---|---|---|
| `covariance-accuracy-flag` and [edm-reseed](../edm/edm-reseed.patch) | **Do not work together.** The second one read "uncertainty is 0" as "the covariance is used". With the first one the uncertainty is 1 for an approximate covariance, so a second fit at strategy 2 dropped it and ran HESSE first. All unit tests passed | New patch 4 with an explicit flag |
| `migrad-endless-loop` and `edm-goal-getter` | **Do not work together,** although they merge. The loop fix makes a new minimum at the call limit, and the goal was lost. All unit tests passed | Patch 11 sets the goal where MIGRAD returns |
| `migrad-endless-loop`, `migrad-nan-guard`, NaN part of [#24880](https://github.com/root-project/root/pull/24880) | Three different places: the gradient is NaN and no limit is checked, the function is NaN in the line search, the count after a NaN | All three |
| `hesse-own-budget` and `combined-call-limit` | Different limits: HESSE after the fit, SIMPLEX inside the fit | Both |
| `hesse-own-budget` and `fit-call-counts` | With right counts HESSE reached the shared limit earlier. With its own limit it does not | Both, budget first |
| `hesse-own-budget` and `derivative-steps-large-fcn` | Alone, the budget makes one fit valid with wrong errors. After the shorter steps it changes no fit | Both, steps first |
| `roofit-invalid-fit-status` and `roofit-failed-fit-status` | Same function. The first sets −1 if the status is 0, the second keeps a status that is not 0 | Combined in 9 |
| [seed-edm](https://github.com/root-project/root/pull/24877) and `edm-reseed` | The second contained the first and rejects a negative EDM. This needs the first, otherwise a negative function value would count as EDM | 4 on top of #24877 |
| `covariance-accuracy-flag` and `shift-status` | The second reports "made positive definite" more often, and the first then does not trust that matrix. This is intended | One pull request, 3 |
| `minimizer-print-level`, `print-whole-lines`, `hesse-gradient-debug` | Different places | One pull request, 10 |
| `cross-status` and `minos-linear-profile` | Neighboring lines. The nine outcomes of the first were more than a caller can use | Six outcomes, no conflict, in 11 |
| `migrad-status`, `edm-goal-getter`, #24880, `fit-call-counts` | Same return statements. Two enums and two flags for one question | One enum, set apart from these lines, in 11 |

[combined.cxx](combined.cxx) shows the first two:

| Two fits of the same function, strategy 0 then 2 | 2 parameters | 5 | 10 |
|---|---:|---:|---:|
| Calls of the second fit, reference and this set | 24 | 63 | 158 |
| Calls with both old patches | 34 | 94 | 234 |

The EDM goal after the stop at the call limit was 0 with the old pair and is 0.0002 now.

Conflicts that were only about the place of a test or an include: `fixed-limit-value`, `openmp-call-counts` and `minimizer-print-level` with `contour-status`, `openmp-call-counts` with `minimizer-print-level`, `call-counts` with `hesse-gradient-debug`, `edm-goal-getter` with `minimizer-print-level`, `migrad-endless-loop` with `print-whole-lines`, `combined-call-limit` with `edm-reseed`. In each case the test or include of the patch that is not open yet was moved.

## New in this round

- **Fits that never started** (4). The reference calls `5 − x²` from 1 valid at x = 3.57 with an EDM of −7.7, at strategies 0 and 1. For `x² + y²` from (1, −1), with variances of 1 and a covariance of 2, it returns the start point as valid with an accurate covariance. Now the first is not valid and the second ends at (0, 0). [examples.cxx](examples.cxx)
- **SIMPLEX without free parameters** (in 8). The function is called in one argument of a constructor and the number of calls read in another one. GCC on x86-64 reads first and reports one call too few, in 540 of 1,152 cells of the [call matrix](../../audit-2027-01-02/calls/) on Linux. The macOS result was right.
- **Reasons as data** (11). `MnCross::GetStatus()`, `ContoursError::GetStatus()`, `FunctionMinimum::GetStopReason()` and `EdmGoal()`.

## Tests

macOS arm64 and Linux x86-64. No test of ROOT changes its outcome with any patch. `testHistFactory` fails on the reference and always.

| Patch | New tests on the reference | Release / ASan / CTest | ROOT, macOS | ROOT, Linux |
|---|---|---|---|---|
| reference | | 30 / 30 / 14 | 720 of 721 | 724 of 725 |
| 1 migrad-derivative-safety | 2 of 2 fail | 32 / 32 / 14 | 720 of 721 | 724 of 725 |
| 2 derivative-steps-large-fcn | fails | 31 / 31 / 14 | [before](../jan02/README.md#tests) | before |
| 3 covariance-accuracy | 2 of 2 fail | 32 / 32 / 14 | 720 of 721 | 724 of 725 |
| 4 negative-seed-edm, with #24877 | 3 of 3 fail | 33 / 33 / 14 | 720 of 721 | 724 of 725 |
| 5 migrad-nan-guard | fails | 31 / 31 / 14 | [before](../jan02/README.md#tests) | before |
| 6 minos-linear-profile | fails | 31 / 31 / 14 | [before](../validation-0101/README.md) | before |
| 7 hesse-own-budget | fails | 31 / 31 / 14 | [before](../validation-0101/README.md) | before |
| 8 call-counts-limits | 4 of 5 fail, 5 of 5 with GCC. One more with OpenMP | 35 / 35 / 14 | 720 of 721 | 724 of 725 |
| 9 roofit-fit-status | 3 of 4 fail, one protects behavior | | 720 of 721 | 724 of 725 |
| 10 message-output | 4 of 4 fail | 33 / 33 / 14 | 720 of 721 | 724 of 725 |
| 11 search-status | do not compile | 34 / 34 / 14 | 720 of 721 | 724 of 725 |
| all, with the ten open pull requests | | **65 / 65 / 14** | **720 of 721** | **724 of 725** |

- The unit tests of the sanitizer build have assertions. On Linux they ran without the leak check, because the reference leaks 1,424 bytes. The merged tree has no leak with the check enabled.
- Every commit of a stack was also tested alone in the same way, except the RooFit ones and `EdmGoal()`, which is built on the stop reason: [macOS](tests-macos.tsv), [Linux](tests-linux.tsv).
- With OpenMP, 66 of 66 unit tests of the merged tree pass on both systems.
- After most of these runs the code was formatted with the settings of ROOT. The affected patches and the merged tree were built and tested again.

## 252,000 fits

The [generated fits](../validation-1231/README.md) with a second MIGRAD, MINOS, contours and HESSE. [attribute.py](attribute.py) adds one pull request after the other and counts the records that differ from the step before.

| Step | Changed, macOS / Linux | What changes |
|---|---:|---|
| ten open pull requests | 34 / 21 | reported counts, no result |
| 2 derivative-steps-large-fcn | 112,205 / 111,853 | everything below |
| 3 covariance-accuracy | 84,160 / 84,145 | second fits, mostly the flag, and the steps of MINOS. Sides: 1 / 0 lost. Contours: 7 / 9 new, 4 / 5 lost |
| 4 negative-seed-edm | 0 / 2 | two contours, same points |
| 6 minos-linear-profile | 39 / 33 | 32 / 25 sides and 35 / 28 contours new, none lost |
| 1, 5, 7, 8, 10, 11 | 0 / 0 | |
| **all** | **159,521 / 159,235** | |

| | Reference, macOS / Linux | All together |
|---|---:|---:|
| Valid minima | 249,614 / 249,639 | 251,932 / 251,908 |
| HESSE errors called accurate, off by more than 10 % | 19,842 / 20,003 | 1,771 / 1,772 |
| the same, off by a factor of 2 | 9,860 / 9,920 | 3 / 1 |
| Second MIGRAD called accurate, error off by more than 10 % | 20,702 / 20,971 | 860 / 867 |
| Valid MINOS sides, of 504,000 | 487,537 / 487,623 | 503,371 / 503,320 |
| Complete contours | 238,117 / 238,253 | 249,404 / 249,402 |

HESSE here is the one on the minimum. 35 / 62 minima are no longer valid and 2,353 / 2,331 are new, all from patch 2.

[Independent check](../validation-1231/profile_levels.py) against minimized profiles, for fits that are valid before and after:

| | New | New and wrong | Lost |
|---|---:|---:|---:|
| MINOS sides | 11,290 / 11,230 | 0 / 0 | 67 / 81 |
| Contours | 9,334 / 9,263 | 26 / 24 | 170 / 208 |

Patch 2 alone lost 93 / 99 sides and 182 / 221 contours, so the set is a little better than its largest part.

Patch 4 alone, on top of #24877, changes 19 / 14 records. Seven second fits started with a negative EDM and returned the start as valid, up to 30 `Up` above the minimum. Now all end within 0.02 `Up` of it, and two of them are not valid. 15 / 11 contours take up to 25 more calls or move by at most 0.002, none is lost. [seedmax.py](seedmax.py)

The functions with undefined points of [nan_costs.cxx](../jan02/nan_costs.cxx) have the same result as with patch 5 alone, apart from the number of calls. The [call matrix](../../audit-2027-01-02/calls/) has no wrong count in the merged tree, except for `Minimizer::NCalls` after MINOS, contours and scans, which leaves them out by design and is documented in patch 8.

## Repeat it

Prepare a scratch directory with [these instructions](../validation-1231/README.md), copy the patches into it and build with `check.sh`. With `validation-1231` and `jan02` in `PYTHONPATH`

```sh
python attribute.py base STEP1 STEP2   # builds of cumulative patches
python ../jan02/quality.py queue-merged
bash ../validation-1231/probe.sh queue-merged combined.cxx combined -DGOAL && ./combined
python collect.py FULL_RUN NAME...
```
