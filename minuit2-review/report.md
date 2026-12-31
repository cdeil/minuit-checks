# Minuit2 and iminuit: review of the API and of state handling

Review of 2026-12-22. Six fixes came out of it so far: three for iminuit ([#1348](https://github.com/scikit-hep/iminuit/pull/1348), [#1349](https://github.com/scikit-hep/iminuit/pull/1349), [#1350](https://github.com/scikit-hep/iminuit/pull/1350)) and three for ROOT ([#24784](https://github.com/root-project/root/pull/24784), [#24789](https://github.com/root-project/root/pull/24789) and [#24791](https://github.com/root-project/root/pull/24791)). Three additions to the Minuit2 interface are developed and held back, see section 10. The current state of all pull requests is in the [overview](../contributions/README.md).

**What was reviewed.** Minuit2 in ROOT `master` at `3ed7ebb667a` (2026-12-21, includes our five merged pull requests), iminuit `develop` at `9a236302`, the notes and patches in minuit-checks, and for comparison FORTRAN MINUIT 96.03, minuit2-rs, ganesh, basin, argmin, Ceres, NLopt, GSL, SciPy, lmfit, Optim.jl and RooFit's result class. Six research agents each wrote detailed notes with file and line references; they are in [`notes/`](notes/), and their test programs in [`probes/`](https://github.com/cdeil/minuit-checks/tree/8275e11/minuit2-review/probes).

**How sure each statement is.** "Run" means a small program reproduced it against that ROOT version, built standalone, or against iminuit. "Re-run" means I executed the program again myself in a second pass and saw the same result; that now covers every item in section 4 except where the table says otherwise. "Read" means it follows from the code and was not executed. Line counts for savings are estimates. Section 10 describes the second pass.

## Summary

1. **The constructor question from [#1340](https://github.com/scikit-hep/iminuit/pull/1340).** The one remaining memory trick (`MnUserParameterState`) cannot be removed with a setter for the covariance status alone: function value, EDM, call count and validity have no setters either, and the internal values cannot be recomputed exactly. It needs one constructor that takes all fields. Three more constructors would remove hand-written code in iminuit that has already caused bugs: `MnUserTransformation` from a list of parameters, `FunctionMinimum` from a user state, and `operator==` for the value classes. Details in [section 1](#1-the-constructor-question).
2. **The hypothesis "many bugs are state handling" holds partly.** State handling is 13 of our 34 recorded Minuit2 findings, and 6 of the 9 open pull requests. The fixes are small (median 6.5 source lines). The fits that end at a wrong point and still count as valid are mostly numerical or algorithmic, and a cleaner state design would not fix those.
3. **The core of Minuit2 already has the clean design.** `MinimumState` is an immutable state object and holds more than basin's. The problems sit at four seams around it, see [section 3](#3-where-the-structure-fails). The clearest one: **`MnHesse` turns a failed fit into a valid one**, because `FunctionMinimum::Add` defaults to "valid" and the minimum does not know its EDM goal. iminuit works around it, ROOT's own `Minuit2Minimizer` does not.
4. **Following these patterns turned up new defects**: 17 entries for the Minuit2 core, 6 for `Minuit2Minimizer`, and 5 in iminuit itself, almost all reproduced. Three of the iminuit ones are fixed in #1348 to #1350, each with a test. The most relevant for iminuit users: `m.simplex(); m.minos()` evaluates the function at NaN, and a changed `errordef` leaves old MINOS errors in place. [Section 4](#4-new-defects) lists them.
5. **No redesign is needed.** I recommend a sequence of small pull requests in three groups: one-line fixes with a reproducer, additive constructors and accessors, and four internal clean-ups that each close one seam. The single most useful structural change is a `FunctionMinimum` that stores its EDM goal. [Section 5](#5-proposals-for-minuit2) has the list, [section 6](#6-proposals-for-iminuit-alone) the changes iminuit can make alone.

## 1. The constructor question

After #1340, iminuit rebuilds five of six classes through public constructors. What is still missing, in order of how much hand-written code each would remove:

| Proposal | Why the existing API is not enough | What iminuit could delete |
|---|---|---|
| `MnUserParameterState(const MnUserParameters &par, std::span<const double> intParameters, const MnUserCovariance &cov, const MnUserCovariance &intCov, int covStatus, double fval, double edm, unsigned int nfcn, bool valid = true)` | No setter for `fCovStatus`, `fValid`, `fFVal`, `fEDM`, `fNFcn` (`MnUserParameterState.h:146-158`). Converting internal values to external and back was not bit-exact in 706 of 1000 trials (run), and the internal covariance needs the error definition, which the state does not store | The last layout copy, about 35 lines and the only remaining undefined behaviour |
| `explicit MnUserTransformation(std::span<const MinuitParameter>, double eps)`, same for `MnUserParameters` | No constructor takes existing parameters. #1340 needs 27 lines that add each parameter, clip and unclip, because the class keeps an unclipped copy of the start value | About 35 lines |
| `FunctionMinimum(const MnUserParameterState &state, double fval, double edm, double up, Status = MnValid)` | `FunctionMinimum` can only be built from a `MinimumSeed`. iminuit builds seeds by hand for `scan`, for `hesse` without a fit and for SciPy results. That code dropped the gradient once ([#1207](https://github.com/scikit-hep/iminuit/pull/1207)) and forgot the chain rule once ([#1240](https://github.com/scikit-hep/iminuit/pull/1240)) | About 70 lines (`init` and `init2` in `functionminimum_extra.cpp`) |
| `operator==` for the value classes | Minuit2 has none. iminuit wrote 14, one of them was always true ([#1134](https://github.com/scikit-hep/iminuit/pull/1134)), and the one for `MnStrategy` misses two fields | About 130 lines |
| `unsigned int MnStrategy::Level() const` | The level is private without a getter (`MnStrategy.h:312-314`) | A subclass, 12 lines |

Notes on the design:

- All five are additive in source. No existing constructor has the same argument list, and none is virtual.
- The restoring constructor should check its invariants and throw: sizes equal to the number of free parameters, matrices either empty or of that size, status in -1 to 3.
- The `FunctionMinimum` constructor was prototyped as a free function of about 10 lines (run). Followed by `MnHesse`, it gave the same HESSE and MINOS results as MIGRAD plus HESSE on one problem with a limited and a fixed parameter, for error definitions 1 and 0.5. `MnSeedGenerator` is not needed for it.
- `MnStrategy::Level()` is the smallest possible first pull request.

So the sentence in #1340, "Minuit2 now has public constructors and setters for almost everything we need", is accurate: one class is missing for pickling. The larger gain is elsewhere, in building a `FunctionMinimum` and in comparisons.

## 2. Is the hypothesis right?

Counted from our own records ([`notes/evidence.md`](notes/evidence.md) has the table of all 34 findings):

| Sample | State handling | Numerical or algorithmic | Other |
|---|---:|---:|---:|
| All 34 recorded Minuit2 findings | 13 (38 %) | 13 (38 %) | 8 |
| The 9 open ROOT pull requests | 6 | 1 | 2 |
| The 15 submitted or merged findings | 8 | 4 | 3 |
| iminuit fixes in the minimiser layer since December 2022 (51, rough count from titles and files) | 13 | 4 | 34 |

"State handling" here means four things: a value not carried over when one object is built from another (precision), two code paths for the same job that disagree (the HESSE overloads), wrong counters or status flags, and a mix-up of internal and external index or coordinates.

Two qualifications:

- **By size and by harm, numerics weighs more.** The eight submitted state fixes change 91 source lines together. The three submitted numerical fixes change 170. Fits that stop at a wrong point and are reported valid come from rounding near limits, the seed and the search, not from state.
- **In iminuit, most state bugs were found by one systematic review in 2026**, not reported by users. They went unnoticed for a long time; they were not frequent.

## 3. Where the structure fails

The inner classes are sound: `MinimumParameters`, `MinimumError`, `FunctionGradient`, `MinimumState` and `MinimumSeed` are set once by a constructor and never changed. MIGRAD passes a new `MinimumState` from step to step. Only one of our findings ([ROOT #24780](https://github.com/root-project/root/pull/24780)) is inside the iteration.

The defects come from the places where this kernel meets mutable objects:

1. **`FunctionMinimum::Add` assumes "valid".** `Add(state, status = MnValid)` overwrites both failure flags (`FunctionMinimum.h:63-71`), and `MnHesse` calls it without a status (`MnHesse.cxx:81`). MIGRAD has the right rule after its own HESSE call (`VariableMetricBuilder.cxx:186-197`), Fumili and `MnHesse` do not, and iminuit copied the rule into `src/hesse.cpp`. `MnHesse` cannot do better today, because the minimum does not store the EDM goal it was judged against.
2. **`MnUserParameterState` has two roles and stores everything twice.** It is the editable start of a fit and the readable result of one. It holds value and covariance in external and internal form, plus two overlapping covariance flags, and each of its setters updates a different subset ([table in the notes](notes/state-classes.md)). After a fit it is rebuilt by adding every parameter again by name through the public setters (`MnUserParameterState.cxx:96-162`), so whatever that code does not mention is lost. This explains the lost precision, the stale covariance status, [#24773](https://github.com/root-project/root/pull/24773), [#24776](https://github.com/root-project/root/pull/24776) and [#24779](https://github.com/root-project/root/pull/24779).
3. **EDM and call count travel as bare numbers.** About 30 places build a `MinimumState` with `(…, double edm, int nfcn)` as the last two arguments. One of them passes the function value as EDM (`FunctionMinimum.h:50-51`), several pass an old call count. The default call limit `200 + 100 n + 5 n²` is written in six places.
4. **The same fact lives in several objects.** The error definition is in the FCN, in the `FunctionMinimum` and folded into the numbers of the user state. The covariance status is mapped to an integer in two places that disagree. The precision is in the transformation and gets dropped on conversion. Each driver (`Minuit2Minimizer`, RooFit's `RooMinimizer`, iminuit) keeps a user state next to a minimum and re-syncs them by hand.
5. **Indices are plain `unsigned int`.** `Ext2int` takes the external index, `DExt2Int` the internal one, and the headers do not name the parameters (`MnUserTransformation.h:57-71`). A mix-up is invisible until a parameter is fixed. This explains [#24754](https://github.com/root-project/root/pull/24754), #24779 and one new finding.

A sixth, smaller one: copies of a `FunctionMinimum` share their data, and `Add` and `SetErrorDef` change it. After `auto b = a; b.SetErrorDef(4);`, `a.Up()` is 4 (run, re-run). For the immutable inner classes sharing is harmless; here it is a trap.

**Comparison with FORTRAN MINUIT.** FORTRAN had one global state and one function that invalidates it, `MNRSET`, called from every command that changes parameters. Minuit2 made the kernel immutable, which is better, but the invalidation rules did not move into the setters of the user state. Running both side by side shows six rules lost or half lost ([table](notes/ancestors-and-peers.md)), for example: FORTRAN's HESSE never touches the convergence flag, and FORTRAN's MINOS runs HESSE first if there is no accurate covariance. The Minuit2 user's guide of 2004 promises correct handling of parameter changes between two minimisations, so restoring these rules is restoring documented behaviour.

## 4. New defects

Not in our log and not covered by an open pull request. A search of ROOT issues by title found no duplicates; search again before sending anything.

### Minuit2 core

| # | Defect | Where | Evidence |
|---|---|---|---|
| M1 | **HESSE makes a failed minimum valid.** Rosenbrock stopped by a call limit of 30: invalid. After `MnHesse`: valid, with an EDM of 0.45. Also for a fit above the EDM limit | `MnHesse.cxx:81`, `FunctionMinimum.h:63` | re-run; fix in [ROOT #24791](https://github.com/root-project/root/pull/24791) |
| M2 | **HESSE counts earlier calls against its budget.** After a fit with 176 calls, `MnHesse(fcn, min, 100)` stops after 3 calls and replaces the good covariance by a failed one | `MnHesse.cxx:52,79,297` | re-run |
| M3 | HESSE on a user state with analytical derivatives reports EDM 0 and 0 calls far from the minimum; the numerical path gives 14.5 at the same point. [#24781](https://github.com/root-project/root/pull/24781) leaves this path unchanged | `MnHesse.cxx:57-61` | re-run |
| M4 | A fixed parameter with limits can be evaluated outside them: after `SetValue(5)` in [0, 1], `Value()` is 1 and the FCN gets 5 | `MnUserTransformation.cxx:398` | re-run |
| M5 | After `SetValue`, the next MIGRAD seeds from the old covariance and treats it as exact. If the new start is already a minimum, the old error is reported as accurate: 0.389 instead of 0.642 through `m.values["x"] = -1; m.migrad()` at strategies 0 and 1. Narrow, since the start must be practically at the minimum | `MnSeedGenerator.cxx:77-85` | re-run |
| M6 | `SetLimits`, `Release`, `RemoveLimits` and `Add` leave `CovarianceStatus()` at 3 while `HasCovariance()` is false; the old matrix can have the wrong size | `MnUserParameterState.cxx:220,326,357,373,387,401` | re-run |
| M7 | `AddCovariance` ignores the error definition (factor 0.5 marked `//?`), so the seed metric is off by that factor in likelihood fits with a user covariance | `MnUserParameterState.cxx:296` | re-run |
| M8 | The internal value and the internal covariance of a limited parameter can lie on different branches of the sine. The covariance then has the wrong sign for the next seed: 39,326 instead of 21,184 calls over 856 refits | `MnUserParameterState.cxx:122-128,148` | re-run |
| M9 | HESSE at the saddle point of x² − y² reports status 3, "accurate". `MnPosDef` shifts the diagonal without marking the result as made positive definite | `MnPosDef.cxx:109-142` | re-run |
| M10 | `UserState().IsValid()` is true for a failed state, because `Add` overwrites the flag. The one-line fix has side effects on a cache check and an assert | `MnUserParameterState.cxx:97,221` | re-run |
| M11 | Call counts and limits: contours at a limit report 278 of 562 calls; two more MIGRAD exits and `MnScan::Scan` drop calls; the HESSE of the seed ignores the limit (125 calls with limit 50); with no free parameters nothing is counted | `MnContours.cxx:95-105`, `VariableMetricBuilder.cxx:304,317`, `MnSeedGenerator.cxx:114` | re-run |
| M12 | `MnMinimize` at the call limit returns the SIMPLEX result from the original start (655.6) and discards MIGRAD's point (1.28) | `CombinedMinimumBuilder.cxx:29-46` | re-run |
| M13 | Out-of-bounds access with a gradient in internal coordinates and a parameter fixed inside Minuit2. Only RooFit's multi-process gradient uses this path. MINOS fails there: status 30 and a missing error for a simple Gaussian | `ExternalInternalGradientCalculator.cxx:53-68` | run in RooFit on two platforms; fix in [ROOT #24789](https://github.com/root-project/root/pull/24789) (section 10) |
| M14 | MINOS and contours drop custom strategy settings: `NextLower()` builds a new strategy from the level alone | `MnStrategy.cxx:95-98` | read |
| M15 | MINOS on a minimum without covariance (after SIMPLEX) divides by zero and calls the FCN with NaN. The result is invalid, but `Lower()` and `Upper()` still return numbers | `MnMinos.cxx:146-156` | run; iminuit avoids it with [#1350](https://github.com/scikit-hep/iminuit/pull/1350) |
| M16 | Move assignment of `LASymMatrix` and `LAVector` leaks, and a moved-from object crashes on assignment. No leak seen in a normal fit | `MnMatrix.h:467-498,845-880` | crash re-run, leak run |
| M17 | Smaller: duplicate names lose a parameter after a fit; `MnUserParameters::Release` frees a constant; `HessianForcePosDef(0)` is ignored by the analytical path; an `assert(true)` where `assert(false)` was meant | see [notes](notes/evidence.md) | run, last one read |

### ROOT's `Minuit2Minimizer`

| # | Defect | Where | Evidence |
|---|---|---|---|
| R1 | **Wrong errors after a contour.** `Hesse()` does not sync the error definition. After a contour at error definition 4 and a reset to 1, errors are 2.07 instead of 1.03. RooFit's contour code follows this sequence | `Minuit2Minimizer.cxx:1256-1279` | re-run for the minimizer, read for RooFit; fix in [ROOT #24784](https://github.com/root-project/root/pull/24784) |
| R2 | Use after free: the trace object is deleted, but the builder keeps the pointer for the next `Minimize()` | `:573-576,604-606` | re-run, sanitizer |
| R3 | A failed HESSE gives status 300 where 100 is documented, because two `if` are not chained. `CovMatrixStatus()` returns 1 where the user state says 0 | `:1314-1319,1343` | re-run |
| R4 | A precision set after the fit has no effect on HESSE, MINOS and contours. Values and fixed flags changed after the fit are silently undone by `Hesse()` | `:964,1208,1263,1276-1278` | re-run |
| R5 | `Contour` restores the print level before it computes, so debug output appears at print level 0 | `:1214-1219` | re-run |
| R6 | MINOS ignores the strategy set by the user | `:966` | read |

These matter for the argument more than for iminuit: ROOT's own adapter needs the same workarounds as iminuit (precision set again in five places, error definition synced by hand, covariance expanded to all parameters in four methods) and has bugs where it lacks them.

### iminuit

| # | Defect | Where | Evidence |
|---|---|---|---|
| B1 | **`m.simplex(); m.minos()` evaluates the function at NaN** and returns invalid errors, although `m.valid` is true. Same after `scan()`; `mncontour` raises an opaque `ValueError`. iminuit runs HESSE first only if the state was modified, not if the covariance is missing | `minuit.py:1670` | re-run; fixed in [#1350](https://github.com/scikit-hep/iminuit/pull/1350) |
| B2 | A rejected limit deletes the old one: after `m.limits["x"] = (3, 1)` raises, the limits are `(-inf, inf)` | `util.py:224` | re-run; fixed in [#1349](https://github.com/scikit-hep/iminuit/pull/1349) |
| B3 | Changing `errordef` rescales `errors` (1.12 to 2.24) and leaves `merrors` at 1.12 | `minuit.py:148-154` | re-run; fixed in [#1348](https://github.com/scikit-hep/iminuit/pull/1348) |
| B4 | The precision is ignored in the seed of `hesse()` and `scan()` without a fit, and in `minos` and `mncontour`. [#24774](https://github.com/root-project/root/pull/24774) fixes only the last two | `minuit.py:1024,1555,1696,2259` | run |
| B5 | `copy.copy(m)` shares its views: changing a value of the copy changes the original | `util.py:75` | re-run |

## 5. Proposals for Minuit2

Sizes: S is under about 30 source lines plus a test, M up to about 150. "Removes" names the iminuit workaround that could go.

### 5.1 Small fixes, no API change

Each has a reproducer in [`probes/`](https://github.com/cdeil/minuit-checks/tree/8275e11/minuit2-review/probes).

| # | Fix | Finding | Size | Note |
|---|---|---|---|---|
| F1 | Store the clipped value in `fCache` | M4 | S, 1 line | |
| F2 | Reset the covariance status together with the flag | M6 | S | Status only at first; clearing the stale matrix is a second step |
| F3 | Analytical HESSE on a user state computes the gradient and counts the call | M3 | S | |
| F4 | The public HESSE overloads count only their own calls against the limit | M2 | S | Removes half of `update_fmin` |
| F5 | Count the calls of contour crossings at limits, and of the two MIGRAD exits | M11 | S | With the counting test of [section 7](#7-tests-that-catch-whole-classes) |
| F6 | `Minuit2Minimizer`: error definition in `Hesse()` | R1 | S | Wrong numbers for RooFit users. [ROOT #24784](https://github.com/root-project/root/pull/24784) |
| F7 | `Minuit2Minimizer`: unset the trace object | R2 | S | Memory error |
| F8 | `Minuit2Minimizer`: chain the status conditions, one covariance status mapping | R3 | S | Changes status codes to the documented ones |
| F9 | `Minuit2Minimizer::Contour`: restore the print level on scope exit | R5 | S | |
| F10 | `MnMinimize` returns the better point at the call limit | M12 | S | |
| F11 | Pass one entry per parameter to gradients in internal coordinates | M13 | S | [ROOT #24789](https://github.com/root-project/root/pull/24789), tested in RooFit, see section 10 |
| F12 | `MnPosDef` reports the diagonal shift | M9 | S | Changes status numbers, needs the RooFit tests |
| F13 | Matrix and vector move assignment | M16 | S | |

### 5.2 Additive API

| # | Addition | Removes in iminuit | Size |
|---|---|---|---|
| A1 | `MnStrategy::Level()` | `PyStrategy` | S |
| A2 | Restoring constructor of `MnUserParameterState` ([section 1](#1-the-constructor-question)) | last layout copy | S, developed, held back |
| A3 | `MnUserTransformation` and `MnUserParameters` from a list of parameters | rebuild code of #1340 | S, developed with A2, held back |
| A4 | `FunctionMinimum` from a user state | `init`, `init2` | M, developed, held back |
| A5 | `MinimumError::Status FunctionMinimum::ErrorStatus() const` and `bool HasFailedCovariance() const`; leave `HesseFailed` as it is | `hesse_failed` | S |
| A6 | `MnHesse::operator()(fcn, min, maxcalls, maxEdm)` that applies MIGRAD's rule | `update_fmin` | S |
| A7 | Error level as an argument of `MnMinos::Minos` and `MnContours` | `_TemporaryErrordef`, which changes `Up()` of the user function during the call and triggers a warning | S |
| A8 | `MnUserParameterState::FullCovariance()` over all parameters, zeros for fixed ones | expansion loop; `Minuit2Minimizer` has it four times | S |
| A9 | `operator==` for the value classes | `equal.hpp` and friends | M, developed, held back |
| A10 | `AddCovariance(cov, up)` | M7 | S |
| A11 | Exceptions instead of asserts in public constructors, name lookup and `IntOfExt`; MINOS refuses a minimum without covariance | size checks, M15 | M |
| A12 | `FunctionMinimum::Termination()` as one enum plus `Message()`, computed from the existing flags | part of `FMin` | S |
| A13 | One status enum in `MnCross` for why a crossing failed | | S |

A11 changes behaviour only where it is undefined or NaN today, but debug builds would throw where they abort now.

### 5.3 Structural changes inside the library

These close the seams of section 3. All keep the existing signatures.

**S1. The minimum knows its EDM goal (recommended).** Store the goal in `FunctionMinimum`, and decide the status in one function used by MIGRAD, Fumili and HESSE. `Add(state)` then derives the status from the state; `Add(state, status)` stays as an override. This is the clean version of A6 and makes iminuit's `edm_goal` copy and `update_fmin` unnecessary. To decide first: what an old call-limit flag means after a successful HESSE, whether `SetErrorDef` rescales the goal, and that the two existing rule variants in `VariableMetricBuilder` differ (order of the tests, an exception for machine accuracy). It changes results for C++ callers in the correct direction: some fits that count as valid after HESSE today become invalid. Size M.

**S2. Copies of `FunctionMinimum` are independent.** Copy the data on write in `Add` and `SetErrorDef`. The copy is cheap, since the states are handles. Alternative: an additional `MnHesse` overload that returns a new minimum, as minuit2-rs does. Risk: code that relies on seeing a change through a copy; RooFit was not searched for this. Size S.

**S3. One invalidation function and one conversion in `MnUserParameterState`.** Port FORTRAN's `MNRSET`: a private `Invalidate(level)` that every setter calls, and one private function that updates the internal value. Build the state after a fit from a copy of the transformation instead of adding every parameter again by name; that single change removes the lost precision (#24774), M10, M8 and the duplicate-name problem. Submit in steps, because numbers change: the contradictory status first (F2), then the constructor, then "a covariance carried across a user change is approximate" (M5), which costs extra HESSE calls in MINOS and needs benchmarks. Size M in total.

**S4. One covariance status.** One documented enum and one function that maps `MinimumError` to it, used by the user state and by `Minuit2Minimizer`. `CovarianceStatus()` keeps returning `int`. One of the two existing mappings must change for a matrix that is not positive definite. RooFit prints -1 as "matrix was externally provided", which needs its own fix. Size S to M.

**S5. Less hand-copying.** `MinimumState::WithError(err, edm, nfcn)` and `WithNFcn(n)` for the 30 construction sites, one function for the default call limit, named constants for the EDM factors (0.002 for MIGRAD, 0.0001 for Fumili, 1 for SIMPLEX; the header comment says 0.001). One shared tail for the analytical and the numerical Hessian, which differ today in three details. Size S each.

**S6. Indices.** Name the parameters in `MnUserTransformation.h`, and add `ParameterOfInt(i)`. Typed indices (`ExtIndex`, `IntIndex`) inside the implementation would have caught #24754, #24779 and M13 at compile time, but the diff is large for the gain. Size S for the first step.

### 5.4 Bigger ideas, not recommended now

- **Separate an editable start from a frozen result.** This is the real cure for seam 2: `result.ToStart()` would be the only way to continue, and the one place that decides what carries over. In Minuit2 it could only be added next to the existing class, since `MnApplication::State()` returns a mutable reference. iminuit can make this separation on its own side ([section 6](#6-proposals-for-iminuit-alone)).
- **A run context** that carries FCN, transformation, counter and budget through seed, MIGRAD, HESSE and MINOS. `MnFcn` already carries the first three. Medium size, moderate gain.
- **A step function for MIGRAD**, as in basin. It would allow progress display, interruption and exact resume. It would have prevented almost none of the bugs here.
- **One source of truth in `Minuit2Minimizer`.** Worth doing, but it is ROOT's adapter and needs the RooFit tests.

### 5.5 What ROOT has accepted in this directory

From the commit history since 2019: the reference-counted pointer was replaced by `shared_ptr`, the gradient interface was merged into `FCNBase`, 325 lines of redundant overloads and 233 lines of `MnApplication` facade were removed (the latter with the argument that a duplicated state interface is "prone to copy-paste errors"), `MnUserFcn` was merged into `MnFcn` with an alias header, and status enums were added in 2022. Source-breaking clean-up is accepted when it removes duplication and leaves a migration path. The one hard limit: a change of *virtual* signatures in `FCNBase` was reverted because it broke user code. So everything in 5.1 to 5.3 is within what has been accepted before.

## 6. Proposals for iminuit alone

None of these needs a change in Minuit2.

**Fixes** (one small pull request each):

1. B1: `minos` and `mncontour` also run `hesse` if the minimum has no covariance. One condition each. [#1350](https://github.com/scikit-hep/iminuit/pull/1350).
2. B2: validate the new limit before removing the old one. [#1349](https://github.com/scikit-hep/iminuit/pull/1349).
3. B3: clear `_merrors` in the `errordef` setter, if the value changes. [#1348](https://github.com/scikit-hep/iminuit/pull/1348).
4. B4: one helper that returns the state with the precision set, used for every call into C++.
5. B5: `__copy__` makes a deep copy of the state and shares the function, or raises.

**Structure.** The `Minuit` class keeps `_init_state`, `_last_state`, `_fmin`, `_covariance` and `_merrors`. Six code blocks build an `FMin` (in `migrad`, `simplex`, `scan`, `scipy` and twice in `hesse`), and each repeats the updates of the other pieces by hand; [the matrix of who updates what](notes/iminuit-layer.md) shows the gaps. "Was the state modified since the fit?" is not stored but derived from object identity, `self._fmin._src.state is not self._last_state`. Three changes remove most of this without touching the public API:

1. **One `_commit(fm, algorithm, edm_goal, time, keep_merrors=False)`** that installs a result. Saves about 50 lines, and a new algorithm cannot forget a step.
2. **Compute the covariance from the last state** instead of storing a copy, so it cannot go stale. Cost: a new array per access.
3. **An explicit "modified" flag** instead of the identity test. `_copy_state_if_needed` is already the only gate for modifications. This also removes a repair step in `__setstate__`.

After these, `Minuit` has three pieces: the parameters to start from, the last result (frozen, with covariance and MINOS errors), and a flag. That is the start/result separation of 5.4, done where we control the code.

Smaller: decide whether `fmin.nfcn` means "until the minimum" or "in total" (today `mncontour` and `mnprofile` do not update it, `minos` does); report why a contour failed, using the two MINOS errors the binding already returns; a typed status on `FMin` next to the booleans.

## 7. Tests that catch whole classes

`test/testMinuit2.cxx` has 14 tests, most for one past bug each. Four generic tests would have caught 9 of the 13 recorded state findings (assigned by reasoning, the tests are not written):

| Test | Rule | Would have caught |
|---|---|---|
| Counting FCN | After every public operation, reported calls equal real calls. Include limits, call limits, NaN and no free parameters | scan count (#24612), #24780, M3, M11 |
| State invariants | One `CheckInvariants(state)` after every setter, constructor and fit: the internal value maps to the external one, both covariances agree through the Jacobian, sizes equal the number of free parameters, status and flag agree | #24773, #24776, #24779, M6, M8 |
| Extra parameters | The same fit with fixed and constant parameters added in front, in between and behind | #24754, #24775, #24779, M13 |
| Two paths, one answer | HESSE from a state and from a minimum, with no derivative, a gradient, a gradient and a Hessian, for each strategy | #24781, M1, M3 |

The same idea applies to iminuit: one invariant check after every public method of `Minuit` would have caught B1 to B3.

## 8. What the other libraries show

Full comparison in [`notes/rust-designs.md`](notes/rust-designs.md) and [`notes/ancestors-and-peers.md`](notes/ancestors-and-peers.md).

**basin.** A state there is an owned record of published progress: point, cost, gradient, best point, counts. A solver advances it, and one function in the executor does all bookkeeping after each step, so a solver cannot forget it. Termination is one enum that carries its evidence (value, bound, tolerance). Three points for us:

- Minuit2's `MinimumState` already is such a state object, and a more complete one: it contains the inverse Hessian, which basin keeps inside the solver. `MnFcn` is basin's counting wrapper around the function. The split into builder, seed generator, gradient calculator and error updator is finer than in any library compared.
- What basin has and Minuit2 lacks is one owner for each kind of bookkeeping: one place that counts, one that decides the status, one that derives the user-facing result. That is what S1, S3 and S5 add.
- basin has no uncertainty estimation, nothing like HESSE or MINOS. Most of Minuit2's state complexity is there, so basin is no model for that part.

**ganesh** is the better model for errors. Its result separates convergence from uncertainty: an enum `Uncertainty` with the cases not requested, estimated, rank deficient, and unavailable with a reason. Minuit2's `MinimumError::Status` already has that detail and one more useful case (made positive definite). It is lost when the status is flattened to an integer (S4, A5).

**minuit2-rs** kept Minuit2's classes one to one. Rust's ownership removed the shared mutable minimum and the lazy cache: HESSE returns a new minimum. It did not remove the design problems. The port loses the precision in the same constructor, its HESSE also clears the "above EDM" flag, and its covariance status is worse (an enum plus five booleans). Where its data has another shape (external values only, a modification reported as a return value) it avoids our bugs. The shape of the data matters, not the language.

**Ceres, NLopt, SciPy, lmfit, Optim.jl, RooFit.** They contribute presentation: one termination enum with a message (Ceres), goal and achieved value stored side by side (Optim.jl), "fit worked" separate from "error bars exist" (lmfit), a log of steps with their status (RooFit), a callback that can stop the fit (Ceres, SciPy), option validation that returns a reason (Ceres). These are cheap and useful (A12, S1) but would not have prevented the bugs in section 4. RooFit had to build a snapshot, a step log and start values on top of Minuit2, which is the best evidence of what the core does not provide.

**Not worth copying:** argmin's single state with about 25 optional fields, basin's generic evidence types, a `Result` type for non-converged fits (users need the partial result), separate coordinate types throughout the code, and dropping the built-in handling of fixed parameters and limits, which no general library offers as completely.

**Where Minuit2 is as good or better:** immutable states, so MINOS cannot damage the minimum (FORTRAN had to save and restore about ten items by hand); HESSE, MINOS and contours as consumers of a result; the detailed reasons for a bad covariance; the history of states; a strategy passed by value; a thread-local print level.

## 9. Suggested order

1. **iminuit now:** B1, B2, B3 as three small pull requests. They are real bugs for normal call sequences.
2. **ROOT, first batch:** A1 (`MnStrategy::Level()`), F1 (`fCache`), F6 (error definition in `Minuit2Minimizer::Hesse`), F7 (trace object), F8 (status codes). Small, independent, each with a reproducer.
3. **ROOT, the constructors:** A2, A3, A4, then A9. After they reach iminuit, the last layout copy and about 200 lines of hand-built objects can go.
4. **ROOT, HESSE:** F3 and F4, then S1 with its open decisions written into the pull request. Discuss S1 before writing it, since it changes which fits are valid.
5. **iminuit structure:** `_commit`, computed covariance, explicit flag.
6. **ROOT, user state:** F2, then S3 in steps with the invariant test and the fit grids we already have.

## 10. Second pass: validation and the three fixes

Done on 2026-12-22 after the first draft.

**Probes run again.** I executed the agents' test programs myself, built from ROOT `master` at `3ed7ebb667a`: all 17 cases of the algorithm probe, the three evidence probes and the three state-class probes. Every number quoted in section 4 came out the same. Two details worth knowing:

- M1 holds in both directions of failure. A fit stopped by the call limit and a fit above the EDM limit both become valid after `MnHesse`; in one case the EDM after HESSE is 0.047 against an accepted maximum of 0.02.
- R2 is a real memory error: AddressSanitizer reports a heap use after free in `MinimumBuilder::TraceIteration` on the second `Minimize()`.

Not run again: M13 (the sanitizer build of that probe was not kept; I re-read the code, see below), M14 and R6 (read only from the start), and the precision measurements of B4.

**iminuit on current `develop`.** The first pass used a build of 2026-12-21. I built `develop` at `9a236302` and ran the reproducers again: B1, B2, B3 and B5 are all present.

**RooFit, by reading `master`.**

- R1 can be reached: `RooMinimizer::contour` sets the error definition to n² times the original on the minimizer, runs `Contour`, and restores it at the end (`RooMinimizer.cxx:690-732`). `Minuit2Minimizer::Contour` copies the raised value into the minimum, and nothing copies the restored one. `RooMinimizer::hesse` then calls `Minuit2Minimizer::Hesse` on that minimum (`:1066`). So a `hesse()` after a `contour()` should return errors scaled by the last contour level. Not run in RooFit.
- M13 can be reached: RooFit's multi-process gradient reports the internal parameter space (`MinuitFcnGrad.cxx:52-56`, "hardcoded to true" at `:187`), which selects `ExternalInternalGradientCalculator`. There, `previous_g2` and `previous_gstep` have one entry per free parameter and are read at `ExtOfInt(i)` (`ExternalInternalGradientCalculator.cxx:53-67`). MINOS fixes the scanned parameter, so every parameter behind it reads one entry too far. Not run in RooFit.

**Duplicates.** I searched ROOT issues and pull requests for twelve of the findings by their class and function names (for example `MnTraceObject`, `CovMatrixStatus`, `AddCovariance`, `MnMinimize`, "Hesse valid call limit"). No report of any of them came up; the hits were our own pull requests and old feature work. The ROOT forum was not searched.

**The three iminuit fixes.** Each is one commit on `develop`, submitted as [#1350](https://github.com/scikit-hep/iminuit/pull/1350), [#1349](https://github.com/scikit-hep/iminuit/pull/1349) and [#1348](https://github.com/scikit-hep/iminuit/pull/1348). Each new test fails without the change and passes with it.

| Branch | Change | Tests | Suite |
|---|---|---|---|
| `minos-without-covariance` | `minos` and `mncontour` run `hesse` first if there is no covariance (+11 −5 lines in `minuit.py`) | 4 new: MINOS and contour after `simplex` and after `scan` | 974 passed, 3 skipped |
| `limits-validate-first` | `LimitView._set` validates before it removes the old limits (+2 −1 in `util.py`) | 3 new: reversed limits, three values, a scalar | 973 passed, 3 skipped |
| `errordef-clears-merrors` | The `errordef` setter clears the MINOS errors if the value changes (+3 in `minuit.py`) | 1 new | 971 passed, 3 skipped |

- All three merged together pass 978 tests with 3 skipped.
- Each merges cleanly with the eleven open pull requests that are up to date. All three conflict with [#1272](https://github.com/scikit-hep/iminuit/pull/1272), which already conflicts with `develop`.
- A finding while writing the first test: after `simplex()` or `scan()` plus the added HESSE, MINOS works on the imprecise minimum that these algorithms return (their EDM goal is 0.1). The interval ends agree with those after MIGRAD within 0.1 in the test function; the errors relative to the minimum differ, because the minimum does. From a start far away, `scan` can end at an invalid minimum, and `minos` then raises the existing "Function minimum is not valid" error instead of evaluating NaN.
- Not done: B4 (precision) and B5 (`copy.copy`). B5 needs a decision between a real copy and an error.

### Third pass: the two ROOT fixes

**ROOT `master` moved** to `55aea242e38`: [#24776](https://github.com/root-project/root/pull/24776), [#24779](https://github.com/root-project/root/pull/24779) and [#24781](https://github.com/root-project/root/pull/24781) are merged. Where this report calls them open, that is outdated. Six of our pull requests are still open there.

**R1 is fixed in [ROOT #24784](https://github.com/root-project/root/pull/24784).**

- The change is five lines: `Hesse` passes `ErrorDef()` to the FCN and to the function minimum first, as `GetMinosError` and `Contour` do.
- The defect is wider than "after a contour". Any error definition set after the minimization was ignored by `Hesse`, and without a function minimum `Hesse` used the value from `SetFunction`. The new test covers all three cases and fails in all three without the fix.
- Checks, standalone Minuit2 on macOS arm64: 14 CTests and 18 unit tests pass with Apple Clang, with GCC 16.2 in a debug build, and with the address and undefined behaviour sanitizers. Merged with the six open pull requests, 25 unit tests pass. The changed lines need no reformatting.
- Not run: RooFit and the full ROOT suite.

**M13: my first assessment was wrong, and the fix is [ROOT #24789](https://github.com/root-project/root/pull/24789).** I first wrote that it needs a change on both sides. Reading RooFit more closely shows that RooFit is already consistent: it reads and writes one entry per parameter in every array (`MinuitFcnGrad.cxx:212-218`, `LikelihoodGradientJob.cxx:267-284`). Only Minuit2 has to change, to pass exactly that, with the internal value of a fixed parameter.

- **Change:** one commit on `master` at `55aea242e38`, submitted as [ROOT #24789](https://github.com/root-project/root/pull/24789). It changes `ExternalInternalGradientCalculator.cxx` (+37 −17 lines), states the convention in the class documentation, and adds two tests to `testMinuit2` and one to RooFit's `testLikelihoodGradientJob`.
- **The defect is real in RooFit.** ROOT `master` built from source with RooFit, new test `LikelihoodGradientJob.Minos`: a Gaussian with free mean and width, MIGRAD, HESSE and MINOS with two workers. Without the fix `minos()` returns status 30 and no lower error for the width; the standard minimizer gives −0.0257. Identical on macOS arm64 (Apple Clang 21) and Linux x86-64 (GCC 16.2). With the fix the errors agree within 0.001.
- **The user-facing call:** `pdf.fitTo(data, Parallelize(2), Minos(true))` returns status 30, no lower error for the width and an upper error of 0.0262 without the fix. With it, status and errors are identical to the fit without `Parallelize` (−0.0257, +0.0267). Run on macOS.
- **Suites with the fix, on both machines:** `testLikelihoodGradientJob` 101 of 101, `testMinuit2` 19 of 19. Of the 158 RooFit, RooStats and Minuit2 tests of the minimal build, 157 pass; `testHistFactory` fails with and without the fix, also on unmodified `master`.
- **Standalone Minuit2:** without the fix AddressSanitizer reports a heap buffer overflow in `ExternalInternalGradientCalculator::operator()` in the new tests; with the fix the sanitizer run is clean, and a GCC 16 debug build passes. Merged with the seven open pull requests, 27 unit tests pass.
- **Side effect:** RooFit now also computes the derivative of the parameter that Minuit2 fixed, which Minuit2 ignores. That costs function calls during MINOS. Avoiding them needs a way to tell the FCN which parameters are fixed.
- **Not run:** the full ROOT suite, and RooFit builds other than the minimal one.

### Fourth pass: the HESSE status fix and three additions

**M1 is fixed in [ROOT #24791](https://github.com/root-project/root/pull/24791).** `MnHesse` on a `FunctionMinimum` now keeps the status of the minimum, and sets the call limit flag if HESSE itself runs out of calls. FORTRAN MINUIT does the same: its HESSE leaves the convergence flag alone.

- The change is 12 lines with documentation, plus a 50-line test that fails without it in three cases: a minimum at the call limit, one above the maximum EDM, and HESSE running out of calls.
- **Example:** Rosenbrock function, MIGRAD stopped after 30 calls at (−0.91, 0.79) with an EDM of 0.18. After `MnHesse` it was valid with an EDM of 0.56; now it stays invalid.
- **RooFit:** with the change, all tests of the minimal ROOT build give the same result as without it, on macOS arm64 (719 tests) and Linux x86-64 (723 tests). The one failure, `testHistFactory`, fails the same ten cases on unmodified `master`.
- **Limit of the fix:** `MnHesse` does not know the EDM goal, so a minimum that was above the maximum EDM stays invalid even if the EDM after HESSE is within the goal. Storing the goal in the minimum (proposal S1) would decide that case. MIGRAD is not affected; it decides the status itself.
- It merges cleanly with the eight pull requests that were open.

**Three additions are developed and held back.** They are local branches on ROOT `master`, with tests, and are not submitted, to leave the ROOT maintainers room and to wait for feedback in [iminuit #1351](https://github.com/scikit-hep/iminuit/issues/1351). The patches and what their tests show are in [patches/root/interface](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/interface).

| Branch | Adds | Lines, with test |
|---|---|---:|
| `restore-user-state` | Constructor of `MnUserParameterState` from everything its getters return; `MnUserTransformation` from a list of parameters; `MnUserParameters` from a transformation | 160 |
| `minimum-from-user-state` | `FunctionMinimum(state, fval, edm, up, status)` | 119 |
| `value-equality` | `operator==` and `operator!=` for 15 classes | 209 |

All three pass the standalone tests with Apple Clang, GCC 16 in a debug build and the sanitizers. Merged with each other, with the HESSE fix and with the eight other open pull requests, 31 unit tests pass.

## 11. Limits of this review

- The agents looked for state bugs on purpose, so the share of state bugs among the *new* findings says nothing about the hypothesis. Section 2 counts only what was recorded before.
- No fix for Minuit2 was written, and no proposal was built into ROOT, except three prototypes in scratch builds (the `FunctionMinimum` constructor, the precision line, the probes).
- RooFit was read, not built. Whether it relies on shared `FunctionMinimum` copies is not checked; R1 and M13 can be reached by reading (section 10), but neither was run in RooFit.
- The iminuit history count is rough: classified mostly from titles and changed files.
- Line numbers are for ROOT `master` at `3ed7ebb667a`, unless a newer commit is named.
- The probes ran on macOS arm64 with Apple Clang only.
