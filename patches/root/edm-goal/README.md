# EDM goal in `FunctionMinimum`

## Comparison on ROOT `5a24534344`, 2026-12-31

**Expose the goal. Keep the existing status after HESSE.** The [field-only change](edm-goal-info.patch) records the effective MIGRAD goal even on early returns. `EdmGoal()` gives zero if the goal is unknown. A change to `Up` rescales the stored goal. This is the numerical target. The usual final MIGRAD test accepts up to ten times that distance. The separate [status experiment](hesse-goal.patch) updates validity from an explicit HESSE and guards against negative or nonfinite estimates. Both patches are cumulative alternatives against the same reference.

The new `MigradEdmGoal` test cannot compile on the original headers, which lack the interface. It checks convergence, a NaN seed, exhaustion before starting, an unknown goal and changes of error definition including ratios outside the normal range. A separate [1,500-fit check](../../audit-2026-12-31/independent/state.cxx) verifies the initial and rescaled goals to a maximum relative difference of 2.22 × 10⁻¹⁶ on each platform.

### Which classifications would change?

- A chain of [180 fits](../validation-1231/hesse-grid.cxx) isolates the reported 38 rejections. With one million calls available all 180 are valid on the reference and 142 with the status experiment. Each rejection has a true objective excess of at least 0.002 `Up`. With the default HESSE budget there are already 90 failures on macOS and 88 on Linux because the earlier MIGRAD calls count against HESSE. The additional 38 rejections remain. At three calls all fail. The [HESSE budget change](../../audit-2026-12-31/budgets/hesse-call-budget.patch) addresses the independent counting problem.
- The [curved-valley check](../../audit-2026-12-31/independent/README.md#a-computed-hesse-edm-can-be-less-trustworthy-than-the-prior-status) supplies exact local derivatives. Of 36 new rejections, five have positive local curvature and exact EDM below threshold. Two of three newly accepted points have indefinite Hessians. This occurs on both architectures.
- On the 252,000-run [follow-up grid](../validation-1231/README.md) the field-only version leaves every recorded prior quantity unchanged. The status version loses 232 post-HESSE validities on macOS and 250 on Linux. No previously invalid result becomes valid in that sample.

[The older measurement](fits.cxx) compares HESSE with ample calls after 31,500 MIGRAD runs on each machine. The known objective excess relative to the minimum is an independent measure of fit quality. It can differ from the EDM of the local quadratic approximation.

| Status experiment | macOS arm64 | Linux x86-64 |
|---|---:|---:|
| Valid to invalid | 1,681 / 29,997 | 1,755 / 30,043 |
| Of those, still within the objective threshold | 430 | 456 |
| Above maximum EDM to valid | 558 / 1,224 | 584 / 1,204 |
| Of those, beyond the objective threshold | 52 | 46 |
| Additional 6,300 runs with tighter call limits, rejected / promoted | 189 / 52 | 184 / 61 |

The getter-only version changes no classifications in either sample. In both builds the path with an unknown goal agrees with the reference for all 37,800 comparisons on each machine. The field-only version passes 31 standalone tests and the experiment passes 33, both in Release and Debug with assertions and AddressSanitizer, plus 14 CTests. For the new field, the integrated result is identical by test name to the reference on each machine, with 720/721 and 724/725 passing. Only `testHistFactory` fails. The Linux standalone test retains the baseline leak. The [storage fix](../../audit-2026-12-31/matrix-move-storage.patch) was also tested as a separate control with leak detection enabled.

Build `base`, `edm-goal-info` and `hesse-goal` with [these instructions](../validation-1231/README.md). From that scratch directory, run the following command using the same `scripts` variable.

```sh
bash "$scripts/../edm-goal/compare.sh"
```

The [runner](compare.sh) rebuilds the two probes and saves their per-fit tables and summaries in `edm-comparison/`.

---

## Historical combined change, December 24

The older results below combine the field and the status decision. The version above separates them.

**State of 2026-12-24.** [ROOT #24791](https://github.com/root-project/root/pull/24791) is merged, and the change is now one commit on ROOT `master` at `11a9e1b`. [edm-goal.patch](edm-goal.patch) is the diff against `master`. It only adds lines: 19 in headers and sources, 84 for the test and one release note.

Checked again after the rebase, on macOS arm64:

| Check | Result |
|---|---|
| Standalone Minuit2, unit tests and CTests | 31 and 14 pass |
| Unit tests with assertions and the address sanitizer | 31 pass |
| Mutations, [mutations.py](mutations.py) | 18 of 18 caught |
| 31,500 fits, HESSE on a minimum without a goal | the same as `master` in all 31,500 |
| 31,500 fits, HESSE on a minimum with the goal | the same numbers as [below](#measurement), before the rebase |
| ROOT with RooFit, 719 tests | 718 pass, as with `master`. `testHistFactory` fails on both. No test changes its result |

## The change

Since the revision of #24791, `MnHesse` on a `FunctionMinimum` keeps the status that the minimizer has set. It cannot do better, because it does not know the EDM goal of the fit: a minimum above the maximum EDM stays invalid if the EDM after HESSE is within the maximum, and a valid minimum stays valid if it is above.

- `FunctionMinimum` stores the goal: `EdmGoal()` and `SetEdmGoal()`, one private member, 0 if the goal is not known. No constructor changes.
- `VariableMetricBuilder` sets it in two lines, so that every minimum that it returns has it, also one that reached the call limit or never iterated.
- `MnHesse` on a minimum with a goal applies the rule that MIGRAD uses after its own HESSE: an EDM of more than 10 times the goal is above the maximum EDM.
- A call limit that the minimizer reached stays. A HESSE that fails has no new EDM, so the status stays. A minimum without a goal behaves as with #24791.
- In `MnHesse` the new block returns before the line of #24791 that keeps the status. That line and its comment are untouched, and the patch does not call `FunctionMinimum::AddKeepingStatus`.

| Builder | Stores a goal | Reason |
|---|---|---|
| Variable metric (MIGRAD) | `0.002 × tolerance × Up` | The rule in HESSE is its own rule |
| Combined (`MnMinimize`) | Through MIGRAD. Not if it returns the Simplex minimum | |
| Simplex | No | Another estimate of the EDM, compared with the tolerance without the factor 10 |
| Fumili | No | Accepts a minimum if HESSE brings no improvement, whatever the EDM is |
| Scan | No | No convergence criterion |

## What a minimum says after HESSE

[status.cxx](status.cxx) puts a minimum at a point where the EDM after HESSE is known. "iminuit" is the step that iminuit uses instead of this overload (`update_fmin` in its bindings), with the same goal. Bold marks where it differs from the overload with the goal.

| Sequence | Without the goal | With the goal | iminuit |
|---|---|---|---|
| MIGRAD valid, EDM after HESSE within the maximum | valid | valid | valid |
| MIGRAD valid, EDM after HESSE above the maximum | valid | invalid, above max EDM | invalid, above max EDM |
| MIGRAD above the maximum EDM, EDM after HESSE within | invalid, above max EDM | valid | valid |
| MIGRAD above the maximum EDM, EDM after HESSE above | invalid, above max EDM | invalid, above max EDM | invalid, above max EDM |
| MIGRAD at the call limit, EDM after HESSE within | invalid, call limit | invalid, call limit | **valid** |
| MIGRAD at the call limit, EDM after HESSE above | invalid, call limit | invalid, call limit | **invalid, above max EDM** |
| MIGRAD valid, HESSE runs out of calls | invalid | invalid | **invalid, call limit** |
| then HESSE works, EDM within | valid | valid | valid |
| MIGRAD above the maximum EDM, HESSE runs out of calls | invalid, above max EDM | invalid, above max EDM | **invalid, call limit** |
| then HESSE works, EDM within | invalid, above max EDM | valid | valid |
| MIGRAD above the maximum EDM, HESSE gets an EDM of NaN | invalid, above max EDM | invalid, above max EDM | invalid, above max EDM |
| then HESSE works, EDM within | invalid, above max EDM | valid | valid |

## If `AddKeepingStatus` is dropped

**Not needed any more:** #24791 was merged with the method on 2026-12-24. The comparison stays for reference.

The revision of #24791 adds `FunctionMinimum::AddKeepingStatus`. Its review may replace the method by six lines in `MnHesse` that read the status through `HasReachedCallLimit()` and `IsAboveMaxEdm()`. [without-method.patch](without-method.patch) turns the commit into that form. [sequences.cxx](sequences.cxx) prints what a minimum says in both forms:

| Sequence | No goal, with the method | No goal, without the method | With the goal, both forms |
|---|---|---|---|
| MIGRAD at the call limit, HESSE | invalid, call limit | invalid, call limit | invalid, call limit |
| then HESSE again | invalid, call limit | invalid, call limit | invalid, call limit |
| MIGRAD converges, HESSE | valid | valid | valid |
| MIGRAD above the maximum EDM, HESSE | invalid, above max EDM | invalid, above max EDM | valid |
| MIGRAD converges, HESSE runs out of calls | invalid | invalid | invalid |
| then HESSE succeeds | valid | valid | valid |
| MIGRAD converges, HESSE gets an EDM of NaN | invalid, EDM is NaN | invalid, EDM is NaN | invalid, EDM is NaN |
| then HESSE succeeds | valid | **invalid, above max EDM** | valid |
| MIGRAD above the maximum EDM, HESSE gets an EDM of NaN | invalid, EDM is NaN | invalid, EDM is NaN | invalid, EDM is NaN |
| then HESSE succeeds | invalid, above max EDM | invalid, above max EDM | valid |
| MIGRAD ends with an EDM of NaN, HESSE | valid | **invalid, above max EDM** | valid |
| MIGRAD at the call limit, HESSE runs out of calls | invalid, call limit | invalid, call limit | invalid, call limit |
| then HESSE succeeds | invalid, call limit | invalid, call limit | invalid, call limit |
| MIGRAD above the maximum EDM, HESSE runs out of calls | invalid, above max EDM | invalid, above max EDM | invalid, above max EDM |
| then HESSE succeeds | invalid, above max EDM | invalid, above max EDM | valid |

- **With a goal nothing changes.** A HESSE that succeeds judges its EDM anew, so an earlier EDM of NaN leaves no trace. The 15 states are the same in both forms.
- **Without a goal** the two forms differ in the two states that the method was made for: an EDM of NaN stays as "above the maximum EDM". That is the known difference between the two forms of #24791, and this change does not add to it.
- **The patch itself stays as it is.** A rebase of the commit onto #24791 without the method is clean if the comment above the call is kept, and gives exactly the form that is tested here. If that comment is rewritten too, there is one conflict of neighbouring lines in `MnHesse.cxx`, solved by keeping both sides.
- **Tests on the form without the method:** the new test passes unchanged. Of the other 22, one fails, in the part of the test of #24791 that expects a valid minimum after an EDM of NaN. The 63,000 fits of the measurement below give the same output in both forms; no EDM of NaN occurs in them.

## Checks

State of 2026-12-23, on the revision of #24791 before it was merged. The checks after the rebase are in the table at the top. On macOS arm64, standalone Minuit2 built from the commit:

| Check | Result |
|---|---|
| Unit tests, release build | 23 pass, 22 of the revision of #24791 and the new one |
| Unit tests with assertions and the address sanitizer | 23 pass |
| CTests | 14 of 14, also with assertions and the address sanitizer |
| [Mutations](mutations.py) of the new lines that the tests catch | 18 of 18 |
| Trial merge with each of the 23 local branches that merge with the revision of #24791 | 22 clean, among them the candidate for the machine accuracy limit. The one conflict is with a branch that is already in `master` |
| `clang-format` with the style of ROOT on the changed lines | no change |
| Warnings of GCC 16 and Apple Clang in the changed files | none |
| ROOT tests with RooFit | not run then; run on 2026-12-24, see the top |

With the sanitizer, the CTest `ExampleCMakeBuild` links only if the sanitizer flags are in `CXXFLAGS` and `LDFLAGS` of the environment, because it builds a project of its own.

## Measurement

[fits.cxx](fits.cxx) runs 31,500 fits with a known minimum: 1500 random problems of each of seven kinds with 1 to 5 parameters, each with strategy 0, 1 and 2, tolerance 0.1, followed by HESSE with the same strategy. [fits.py](fits.py) makes the tables.

- **Smooth:** a quadratic form with scales that differ by up to a factor 100 between directions, a quartic, Rosenbrock, and a Gaussian likelihood with a lower limit on the width in half of the fits.
- **Noise:** the quadratic with random noise of 10⁻⁹ to 10⁻⁵, and the quadratic plus an offset, rounded to single precision.
- **Kink:** the quadratic plus the absolute value of one parameter, with the kink at the minimum.

HESSE without the goal gives the same result as a build of the revision of #24791 in all 31,500 fits. With the goal:

| Strategy | Valid without the goal | Invalid with the goal | Above the maximum EDM without the goal | Valid with the goal |
|---|---|---|---|---|
| 0 | 10,327 | 1440 (13.9 %) | 160 | 96 (60 %) |
| 1 | 9943 | 149 (1.5 %) | 451 | 238 (53 %) |
| 2 | 9727 | 92 (0.9 %) | 613 | 224 (37 %) |
| all | 29,997 | 1681 (5.6 %) | 1224 | 558 (46 %) |

The review of #24791 reported 3.4 % and 12 % for another mix of functions, and 6.7 % with strategy 0.

**How far the changed minima are from the true minimum.** The distance is the function value at the point minus the value at the true minimum, in units of `Up`. The EDM estimates this number, and the maximum EDM is 0.002 `Up` here. Minima that are valid with and without the goal have a median distance of 1.9·10⁻⁶, and 2.9 % of them are beyond the maximum.

| Functions | Change | Minima | Median distance | Beyond the maximum EDM |
|---|---|---|---|---|
| Smooth | valid to invalid | 1031 of 17,728 | 0.096 | 1008 (98 %) |
| Noise | valid to invalid | 307 of 7782 | 2.9·10⁻⁴ | 141 (46 %) |
| Kink | valid to invalid | 343 of 4487 | 3.0·10⁻⁵ | 102 (30 %) |
| Noise | invalid to valid | 558 of 1202 | 8.9·10⁻⁶ | 52 (9 %) |

No minimum of a smooth function (0 of 9) or of one with a kink (0 of 13) changed from invalid to valid.

Valid to invalid, by strategy:

| Functions | Strategy | Valid without the goal | Invalid with the goal | Of these beyond the maximum EDM |
|---|---|---|---|---|
| Smooth | 0 | 5987 | 1006 (16.8 %) | 995 |
| Smooth | 1 | 5899 | 17 (0.3 %) | 13 |
| Smooth | 2 | 5842 | 8 (0.1 %) | 0 |
| Noise | 0 | 2840 | 186 (6.5 %) | 99 |
| Noise | 1 | 2552 | 54 (2.1 %) | 30 |
| Noise | 2 | 2390 | 67 (2.8 %) | 12 |
| Kink | 0 | 1500 | 248 (16.5 %) | 102 |
| Kink | 1 | 1492 | 78 (5.2 %) | 0 |
| Kink | 2 | 1495 | 17 (1.1 %) | 0 |

What this shows:

- **Strategy 0 on smooth functions is the main effect.** MIGRAD runs no HESSE there. One valid minimum in six is above the maximum EDM once HESSE has computed it, and 99 % of these are really not at the minimum. None of the 1500 Gaussian likelihood fits is among them; the quartic has the most (646 of 1489).
- **Strategies 1 and 2 on smooth functions:** almost nothing changes.
- **Noise and kinks:** the EDM of HESSE is not reliable there. With strategies 1 and 2 most minima that become invalid are in fact at the minimum. In the other direction the goal helps: 91 % of the minima that become valid are within the maximum.
- **A second HESSE at the same point.** In 176 of the 1681 cases MIGRAD had ended with an accurate HESSE of its own, and the next HESSE got an EDM above the maximum, with a median of 8 times the maximum. Only 25 of these minima are beyond the maximum EDM. Where the two calls disagree that much, the function is not smooth.
- Over all 2239 changed minima, the status with the goal agrees with the true distance in 1757 (78 %).

**MIGRAD at the call limit.** 279 fits ended there. In 181 of them HESSE works and its EDM is within the maximum, and 170 of these are truly within it. They stay invalid with this change, and are valid in iminuit. A second run with call limits of 20 to 200 gives 2528 of 13,059, of which 2392 are truly within.

## Comparison with iminuit

`update_fmin` decides by the EDM with the same rule, `edm > 10 * goal`. In the 31,221 fits where MIGRAD did not reach the call limit, it gives the same validity and the same two flags as the overload with the goal, if HESSE gets its own budget of calls. What still differs:

1. **Call limit of MIGRAD.** The overload keeps it. iminuit decides anew: valid if HESSE works and the EDM is within the maximum, otherwise above the maximum EDM. All 279 fits at the call limit differ in a flag, 181 in validity.
2. **Call limit of HESSE.** iminuit sets the flag of the minimum, the overload leaves it in the last state (`Error().HasReachedCallLimit()`). The minimum is invalid in both.
3. **Call count.** The overload continues the count of the minimizer, so `NFcn()` of the new state includes the calls of MIGRAD, and so does the limit: with the default argument 0, the limit `200 + 100 n + 5 n²` is compared with the calls of MIGRAD plus HESSE. In 72 of the 31,221 fits HESSE ran out of calls for that reason. iminuit starts at zero.
4. **A HESSE that fails.** iminuit judges the old EDM, the overload keeps the status. The minimum is invalid in both. This did not occur in the fits.
5. **Which goal.** iminuit computes the goal at each call from the current tolerance and `errordef`. It also has one for Simplex and Scan minima (10 times the tolerance, without the factor 0.002) and for minima that it builds itself. The stored goal is the one of the minimization. `SetEdmGoal()` lets iminuit set its own before the call.

So iminuit could call the overload after this change: set the goal, pass the limit as the calls so far plus its own budget. Its results would then change in points 1 and 2 and in the call count of the state. To keep them, it needs its own step as now, or Minuit2 would have to drop the call limit of the minimizer like iminuit does.

## Open design points

1. **Goal or maximum.** The minimum stores the goal, and `MnHesse` has the factor 10 a second time. Storing the maximum EDM instead would leave the factor in the builder. The goal is the number that iminuit shows and that the review named.
2. **Who stores a goal.** Only MIGRAD. Simplex could store its tolerance, but then the rule of HESSE (factor 10) is not the rule of Simplex (factor 1).
3. **Second HESSE on a minimum that MIGRAD has checked.** Keeping the status if the last state already has an accurate covariance would avoid 218 of the 2239 changes, of which 152 are wrong by the true distance. It is no longer the plain rule of MIGRAD, and differs from iminuit.
4. **Call limit of MIGRAD.** Kept, as in the revision of #24791. 170 of the 279 minima at the call limit are in fact within the maximum EDM of the true minimum.
5. **A goal that changes.** The stored goal does not follow `SetErrorDef()` or a new tolerance in `Minuit2Minimizer` between `Minimize()` and `Hesse()`.
6. **The rule exists twice.** If MIGRAD's check after the loop changes, `MnHesse` has to follow. The local candidate for the [machine accuracy limit](../revisions/README.md#what-the-probes-show) (state of 2026-12-23) changes when MIGRAD continues after its HESSE and leaves that check as it is; a trial merge of the two is clean.
7. **Default call limit of the overload.** It counts the calls of the minimizer (point 3 above). Not part of this change.

## Reproduce

The scripts are in [revisions](../revisions/). They expect a ROOT checkout in `~/code/oss/root` with the branch `edm-goal`, which is the patch on top of [24791.patch](../revisions/24791.patch).

```bash
../revisions/standalone.sh edm-goal edm-goal
```

builds standalone Minuit2 and runs the unit tests; `BUILD_TYPE=Debug SAN=1` and `CTEST=1` as described there.

```bash
python3 mutate.py ~/data/root/tasks/revisions/edm-goal-Release 'Minuit2.Hesse*' mutations.py
```

runs the mutations, with the copy of `mutate.py` next to the builds.

```bash
B=~/data/root/tasks/revisions/edm-goal-Release
c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes -I$B/src/math/minuit2/inc -I$B/src/math/mathcore/inc -I$B/src/core/foundation/inc fits.cxx $B/build/lib/libMinuit2.a $B/build/lib/libMinuit2Math.a -o fits
```

builds the measurement, and [status.cxx](status.cxx) and [sequences.cxx](sequences.cxx) in the same way. `./fits 1500 0 > fits.txt` takes two seconds, `python3 fits.py fits.txt` prints the tables. A second argument of 1 gives MIGRAD a call limit of 20 to 200. With `-DNO_GOAL` the program builds against a Minuit2 without the goal; `fits.py` takes that output as second argument and compares.
