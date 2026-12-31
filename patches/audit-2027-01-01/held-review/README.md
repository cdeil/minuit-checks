# Second review of the held ROOT patches

Reference is ROOT `5a24534344`. Four of the eight patches in the [previous audit](../../audit-2026-12-31/README.md) get a revised version here.

| Revised patch | Replaces | Reason |
|---|---|---|
| [minos-linear-profile](minos-linear-profile.patch) | [bracket-limit-hit](../../audit-2026-12-31/parabola/bracket-limit-hit.patch) | Smaller, no additional fits, recovers more crossings |
| [minos-status-failed-calls](minos-status-failed-calls.patch) | [minos-last-status](../../audit-2026-12-31/diagnostics/minos-last-status.patch) | Same change, tests for a failed fit and a failed refit |
| [roofit-invalid-status-wall](roofit-invalid-status-wall.patch) | [roofit-invalid-status](../../audit-2026-12-31/diagnostics/roofit-invalid-status.patch) | The earlier version rejects good fits without the error wall |
| [roofit-minos-errors-rerun](roofit-minos-errors-rerun.patch) | [roofit-minos-refresh](../../audit-2026-12-31/diagnostics/roofit-minos-refresh.patch) | Same change, test for a new minimum |

## MINOS on a linear profile

If the last three points of the profile are on a line, `MnFunctionCross` divides by the zero quadratic coefficient. The FCN is called with NaN and the side is invalid. [crossings.cxx](crossings.cxx) shows this for a Huber loss, with exact numbers at x = 1, 2, 3, 4 and 4.0625, and for MIGRAD and MINOS on 389 widths of the loss.

| | Reference | Bracket check | Crossing of the line |
|---|---:|---:|---:|
| Huber widths, valid sides of 778 | 597 | 746 | 768 |
| Huber widths, fits that call the FCN with NaN | 118 | 16 | 0 |
| [Calibration](../../audit-2026-12-31/parabola/nuisance/README.md), correct sides of 16,200 | 13,430 | 15,269 | 16,118 |
| [Bounds](../../audit-2026-12-31/parabola/range/README.md), correct sides of 12,012 | 8,455 | 11,678 | 11,986 |
| [Follow-up grid](../../root/validation-1231/README.md), changed records of 252,000, macOS / Linux | | 25 / 17 | 26 / 18 |

All the above is on macOS arm64 except for the last row. No side that was correct is lost. In the follow-up grid all changes are new sides or new complete contours, and all pass the [independent profile check](../../root/validation-1231/profile_levels.py). The largest level error is 0.08% of `Up` for a side and 0.34% for a contour vertex. The Linux number for the last column is from the earlier [linear-crossing](../../audit-2026-12-31/parabola/linear-crossing.patch), which gives the same changes on macOS.

**Limit.** With a large constant in the FCN the values are rounded, and a line through rounded values can be off. In the [Huber crossings](../../audit-2026-12-31/parabola/probe.cxx) no new side is wrong for constants up to 2^40. At 2^44, 139 of 23,663 new sides miss the level by more than 2% of `Up`. At 2^48 it is 5,376 of 23,032. There the reference is also wrong in 15,557 of its 51,344 valid sides. The bracket check adds no wrong side, and also no correct one at 2^48.

## Call budget of HESSE

[minimizer-budget.cxx](minimizer-budget.cxx) runs `Minuit2Minimizer::Minimize` at strategy 0 with `SetValidError(true)` on a Rosenbrock function of four parameters. MIGRAD converges after 123 calls, HESSE takes 15.

| `MaxFunctionCalls` | Reference | [HESSE with its own budget](../../audit-2026-12-31/budgets/hesse-call-budget.patch) |
|---|---|---|
| 120 | status 4 | status 4 |
| 125, 130 | failed, status 5 | valid, status 0, 138 calls |
| 135 and above | valid, status 0, 138 calls | same |

`Minimize` can therefore use up to twice `MaxFunctionCalls`. If MIGRAD stops at the limit, a following `Hesse()` now gives a covariance, and status 4 remains.

## RooFit

[roofit-status.cxx](roofit-status.cxx), on Linux x86-64.

| Case | Reference | Revised |
|---|---|---|
| MINOS finds a new minimum, error of the parameter before it (correct value 1.284) | 3.423 | 1.284 |
| MINOS at error level 4 after error level 1 on x² | 1 | 2 |
| MINOS after a failed fit with 6 parameters, error lines | 21 | 6 |
| The same, false messages about a new minimum | 5 | 0 |
| All values NaN, MIGRAD at strategy 0 | status 0 | status −1 |
| Finite values with logged errors, `setEvalErrorWall(false)` | status 0 | status 0, but −1 with the earlier patch |

## Tests

Each new test fails on the reference and passes with its patch. The Minuit2 patches pass 31 unit tests in Release and in Debug with the address and undefined behavior sanitizers, and 14 CTests, on macOS and Linux. UBSan reports zero-length copies from null in `MnMatrix.h` on Linux, also without the new test. The leak detection was off. The RooFit patches pass the five tests of `testRooMinimizer.cxx` on Linux, with the changed source linked into the test. A full ROOT build with these four versions has not been run.
