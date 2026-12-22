# Evidence base: what went wrong in Minuit2, and why

Internal working notes, 2026-12-22.

**Which source.** Line numbers refer to ROOT `master` at `3ed7ebb667a`, path `math/minuit2/`. It contains the merged #24612, #24613, #24614, #24753 and #24754. The working tree of the local clone is older: `MnFunctionCross.cxx`, `MnMinos.cxx`, `ScanBuilder.cxx`, `MnParameterTransformation.cxx` and `MnHesse.cxx` differ there. "Proven" means: run against a standalone Release build of that commit (macOS arm64, Apple Clang). "Read only" means: seen in the source, not run. Our notes are quoted by their path in `minuit-checks`.

## 1. Classification of the recorded findings

Size = added plus removed lines in `src/` and `inc/`, without tests. Classes: **S1** state not propagated, **S2** duplicated paths out of sync, **S3** counters and status, **S4** index or coordinate confusion, **N** numerical, **A** algorithmic, **V** missing validation, **I** interface gap, **T** test, docs or build only.

| id | What | Where | Status | Size | Class |
|---|---|---|---|---:|---|
| E1 | SCAN calls are not counted, `MnParameterScan` bypasses the `MnFcn` counter | `ScanBuilder.cxx` | merged #24612 | 23 | S3 |
| E2 | Small distances to a one-sided limit are rounded away | `MnParameterTransformation.cxx` | merged #24613 | 48 | N |
| E3 | Example and library built with different C++ standards | README, tutorial CMake | merged #24614 | 11 | T |
| E4 | MINOS exactly at a limit: a zero step loses which side was meant | `MnMinos.cxx:119-127` | merged #24753 | 9 | A |
| E5 | MINOS in small units: a distance in x compared with a dimensionless epsilon | `MnFunctionCross.cxx:65-85` | merged #24753 | 49 | N |
| E6 | HESSE step cap taken from the wrong parameter if one is fixed | `MnHesse.cxx`, `ComputeNumerical` | merged #24754 | 5 | S4 |
| E7 | Small distances to two-sided limits are lost, the start moves | `MnParameterTransformation.cxx`, `ModularFunctionMinimizer.cxx` | open #24707 | 73 | N |
| E8 | New limits move the start: the internal value is read as an external one | `MnUserParameterState.cxx:353-395` | open #24773 | 30 | S4 |
| E9 | User precision lost when the state is built from a fit | `MnUserParameterState.cxx:96-162` | open #24774 | 3 | S1 |
| E10 | HESSE without free parameters reads out of bounds | `MnHesse.cxx:46-96` | open #24775 | 10 | V |
| E11 | Two constructors read the empty member instead of the covariance argument | `MnUserParameterState.cxx:44-74` | open #24776 | 18 | S1 |
| E12 | `testCovariance` passes with a wrong covariance | `test/testCovariance.cxx` | open #24778 | 0 | T |
| E13 | Initial covariance transformed with the values of the wrong parameters | `MnUserParameterState.cxx:288` | open #24779 | 2 | S4 |
| E14 | MIGRAD drops the calls of the last line search | `VariableMetricBuilder.cxx:282-288,347` | open #24780 | 8 | S3 |
| E15 | HESSE from a user state asks for a Hessian that does not exist | `MnHesse.cxx:57` | open #24781 | 2 | S2 |
| E16 | Function value stored as EDM if a fit returns its seed | `FunctionMinimum.h:48-54` | held back, `edm/seed.patch` | 5 | S3 |
| E17 | A negative EDM counts as converged | `FunctionMinimum.h:104` | held back, same patch | 3 | S3 |
| E18 | Search gives up after a negative EDM | seed and builder | not ready, `edm/retry.patch` | 51 | A |
| E19 | MIGRAD stops at the wrong limit | `VariableMetricBuilder.cxx` | not ready, `boundary/inward.patch` | 55 | A |
| E20 | HESSE probes cross the turn of the sine | `ComputeNumerical` | not ready, `hesse/spacing.patch` | 84 | N |
| E21 | "Accurate" does not say that both probes straddled the minimum | `MinimumError` status | for discussion, `hesse/resolution.patch` | 34 | I |
| E22 | A positive 1×1 curvature below epsilon is replaced by 1 | `MnPosDef.cxx:90-96` | patch, `scaling/scalar.patch` | 6 | N |
| E23 | Seed uses 1 for small curvature, depends on units | `MnSeedGenerator.cxx:87-90` | patch, `scaling/seed.patch` | 79 | N |
| E24 | Covariance over all parameters: wrong rows removed | `MnUserParameterState.cxx:270-299` | patch, needs a decision, `covariance/axes.patch` | 28 | S4 |
| E25 | Contour accepts a midpoint but returns an unevaluated prediction | `MnFunctionCross.cxx:129-130`, `MnContours.cxx:316-329` | not ready, `contours/contours.patch` | 45 | A |
| E26 | Contour reports too few calls | `MnContours.cxx:95-105` (cause found here, see X8) | noted, `contours/README.md` | – | S3 |
| E27 | Other internal coordinate, scaled by the step | wrapper, not in Minuit2 | experiment, `coordinates/` | – | N |
| E28 | Wrong sizes and indices only hit asserts | 112 lines with `assert(`, 4 with `throw`, in `src` and `inc` | idea, `ideas.md` item 4 | – | V |
| E29 | No constructor of `MnUserParameterState` with a covariance status | `MnUserParameterState.h:39-54` | idea, `ideas.md` item 5 | – | I |
| E30 | No way to build a `FunctionMinimum` without a `MinimumSeed` | `FunctionMinimum.h:48-60` | idea, `ideas.md` item 6 | – | I |
| E31 | `MnScan` scans one parameter after the other, 41 steps | `MnScan.h`, `ScanBuilder.cxx` | noted, `code-notes.md` | – | I |
| E32 | Second-derivative term missing in the internal curvature | `AnalyticalGradientCalculator.cxx` | fixed upstream before 6.42, `checks/parity/README.md` | – | S4 |
| E33 | `Error(i)` and √`Covariance(i,i)` use different formulas (0.956 and 1.000 in one example) | `MnUserTransformation.cxx:109-135`, `:137-175` | noted, `two-sided/README.md` | – | N |
| E34 | Call limit is soft: seeds and iterations run past it | seed generators, builder | noted, `edm/README.md`, `coordinates/README.md` | – | A |

Short paths such as `edm/seed.patch` are below `patches/root/` in minuit-checks.

### Totals

| Class | S1 | S2 | S3 | S4 | N | A | V | I | T | Sum |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Findings | 2 | 1 | 5 | 5 | 8 | 5 | 2 | 4 | 2 | 34 |

**The hypothesis holds partly.**

- **All 34 findings:** 13 are state handling (38 %), 13 numerical or algorithmic (38 %), 8 other.
- **The nine open pull requests:** 6 of 9 are state handling (#24773, #24774, #24776, #24779, #24780, #24781).
- **The 15 submitted or merged findings:** 8 of 15 (#24753 counts twice).
- **By size it is the other way round.** The eight submitted state fixes change 91 source lines, median 6.5. The three submitted numerical fixes (E2, E5, E7) change 170.
- **By harm to normal fits, numerics weighs more.** Fits that end at a wrong point and are called valid come mostly from E7, E18, E19 and E23. No clean-up of the state classes fixes those.

So: state handling explains most of the *small, clearly wrong, easy to accept* fixes. It does not explain the hard problems. "Somebody forgot a line when calling HESSE" is literally true for E10, E15 and X3, X6, X12 below.

Borderline: E4 loses information between two functions and could be S1. E16 and E17 change which fits count as valid. E32 could be numerical.

## 2. New defects found by following the patterns

Not in our notes and not fixed by any open pull request, except where marked. I looked for S classes on purpose, so their share here says nothing about the hypothesis. I searched ROOT issues only by the title word "Minuit2", so check for duplicates before reporting.

### Proven

**X1 (S1/S3). A user state built from a failed state calls itself valid.** The constructor sets `fValid(st.IsValid())` (`MnUserParameterState.cxx:97`), then calls `Add`, which sets `fValid = true` (`:221`). The comment at `:137` shows that the same trap was noticed for `fCovarianceValid`, but not for `fValid`. Example: `MnHesse` on a constant function returns `IsValid() == 1`, `HasCovariance() == 0`.
*Careful:* `FunctionMinimum::UserState()` uses `IsValid()` as "cache is filled" (`FunctionMinimum.h:79`), and `MnApplication` asserts a valid state (`MnApplication.cxx:32`). From reading: fixing one line alone would make a second MIGRAD after a failed one stop at that assert in debug builds.

**X2 (S3). HESSE at a saddle point reports an accurate covariance.** F = x² − y² at (0, 0), strategies 0 to 2, numerical or analytical: status 3, errors 0.667 and 2. `MnPosDef` adds a constant to the diagonal (`MnPosDef.cxx:109-117`), but if the shifted matrix passes the test it returns `MinimumError(err, e.Dcovar())` (`:133-134`, `:141-142`), which means "positive definite", not "made positive definite". MIGRAD on x² + cos(y), started at the maximum y = 0, escaped to −π, so this may mainly affect direct HESSE calls.

**X3 (S2/S3). HESSE makes a failed minimum valid.** `MnHesse::operator()(fcn, FunctionMinimum&)` calls `min.Add(st)` with the default status `MnValid` (`MnHesse.cxx:81`), and `Add` overwrites both failure flags (`FunctionMinimum.h:63-71`). Rosenbrock from (−1.2, 1) with `maxfcn = 30`: before, invalid with call limit. After HESSE: **valid**, F = 3.83, EDM 0.56. `VariableMetricBuilder.cxx:185-197` has the right logic. iminuit had to copy it (`src/hesse.cpp`, `update_fmin`: "Need to re-evalute status of minimum"). Also: HESSE that runs out of calls sets `Error().HasReachedCallLimit()` but not `min.HasReachedCallLimit()`.

**X4 (S3). The covariance status goes stale.** `SetLimits`, `Release`, `RemoveLimits` and `Add` clear `fCovarianceValid` but not `fCovStatus` (`MnUserParameterState.cxx:220,326,357,373,387,401`). After a fit and `SetLimits`: `HasCovariance() == 0`, `CovarianceStatus() == 3`.

**X5 (S4). The internal covariance and the internal value can belong to different branches of the sine or square root.** The most useful new find. The constructor copies the internal covariance as it is (`:148`), but recomputes the internal value from the external one through `Add` and `SetLimits` (`:122-128`). Several internal values give the same x, and `Ext2int` always returns the main one.

- Limits [0, 4], correlated parabola: the fit ends at u = −2.3553, the state stores −0.7863. The external covariance is +0.2500, the internal one −0.0885. It has the **wrong sign** for the stored value.
- 137 of 4,000 random bounded fits ended on another branch, 107 with a flipped sign.
- A new MIGRAD uses exactly these two members as its seed (`MnSeedGenerator.cxx:61-62,77-84`). In 856 such fits (ρ = 0.98), refitting from a slightly moved state took **39,326 calls**, against **21,184** with the covariance converted again from the external one, and 34,570 with no covariance. All fits of the first two variants were valid.
- `Minuit2Minimizer::Correlation` uses the internal covariance (`Minuit2Minimizer.cxx:850`), so its sign can differ from `GetCovMatrix`. Read only.

**X6 (S2/S3). HESSE from a user state, analytical and numerical path disagree.** F = (x − 1)² at x = 3. Numerical: EDM 4, 8 calls reported, 8 made. Analytical: **EDM 0**, 0 calls reported, 1 made. The analytical branch passes a zero gradient ("no need to compute gradient here", `MnHesse.cxx:58-60`), from which `ComputeAnalytical` estimates the EDM (`:160-163`), and it returns the old count `st.NFcn()` (`:168`).

**X7 (S3). Two more exits of MIGRAD drop calls.** `VariableMetricBuilder.cxx:304` and `:317` store the old `s0`, like E14 but not covered by #24780. With a function that returns NaN from some call on, 50 of 55 fits reported too few calls, for example 9 instead of 28. (Which of the exits each fit took was not traced.)

**X8 (S3). Cause of E26.** The lambda `findCrossValue` in `MnContours.cxx:95-105` ignores `crossResult.NFcn()`. It only runs at a limit. Circle clipped at ±0.8, 20 points: 278 reported, 562 made. Unclipped: 602 and 602. Because `nfcn` is also compared with `maxcalls` (`:306`), the budget is not respected either.

**X9 (S4). Out-of-bounds read with an internal-space gradient and a fixed parameter.** `ExternalInternalGradientCalculator.cxx:53-68` sizes `previous_g2` by free parameters and reads it with the external index. AddressSanitizer confirms a heap overflow with one fixed parameter in front. Only for `GradientParameterSpace::Internal`, which `FCNBase.h` reserves for RooFit. Whether RooFit reaches it (MINOS fixes a parameter) is **not verified**.

**X10 (new class S5, aliasing). Copies of `FunctionMinimum` are the same object.** The data is behind a `shared_ptr`, but `Add` and `SetErrorDef` change it (`FunctionMinimum.h:63,107,124`). `auto c = m; c.SetErrorDef(4.)` changes `m.Up()` from 1 to 4 and its errors from 1 to 2.

**X11 (V). Duplicate names lose a parameter.** `SetName` does not check (`MnUserTransformation.cxx:437-442`). The state after a fit is rebuilt by name (`MnUserParameterState.cxx:104-135`), so two parameters named `x` come back as one.

**X12 (S2). `HessianForcePosDef(0)` is ignored by the analytical path.** Compare `MnHesse.cxx:133-134,154-155` with `:389-393,417`. Saddle x² + y² + 3xy: status 2 analytical, 0 numerical.

**X13 (S3). `MnScan::Scan` and MIGRAD without free parameters do not count.** `NumOfCalls()` is 0 after 42 calls and after 1 call (`MnScan.cxx:20-30`, `MnApplication.cxx:41-48`).

**X14 (V). `MnUserParameters::Release` on a constant makes it free.** `MnUserTransformation.cxx:381-391` adds it to the list of free parameters. `MnUserParameterState::Release` guards against this (`:323`), the class below does not.

**X15 (S4, another symptom of E24).** After `AddCovariance` with a 3×3 matrix (constant c, free x and y), `Fix(x)` leaves a 2×2 covariance for one free parameter, and entry (0, 0) is 4 instead of the 9 given for y.

### Suspects, read only

| id | Suspect | Where | Class |
|---|---|---|---|
| X16 | `SetValue` keeps the covariance. For a limited parameter the internal and external matrix then disagree (0.000975 and 0.01 in a run). Perhaps intended, for seeding | `MnUserParameterState.cxx:334-345` | S1 |
| X17 | The tolerance floor uses the default precision, not the user's | `ModularFunctionMinimizer.cxx:74` | S1 |
| X18 | A failed Hesse always gives status 3 ("not positive definite"), 1 is unreachable, because the second `if` has no `else` in front | `Minuit2Minimizer.cxx:1314-1319` | S3 |
| X19 | ROOT's MINOS ignores the strategy set by the user, contours ignore the extra options | `Minuit2Minimizer.cxx:966`, `:1211` | S1 |
| X20 | `assert(true)` where `assert(false)` was probably meant: a failed Hessian continues as zeros | `MnSeedGenerator.cxx:171-179` | V |
| X21 | MINOS returns the state of the last fit, which need not be the point it reports | `MnFunctionCross.cxx:262`, `:422` | S1 |
| X22 | FUMILI adds the last state without looking at the call limit of HESSE | `FumiliBuilder.cxx:154` | S2 |
| X23 | `MnPosDef` turns "Hesse failed" into "positive definite" for more than one parameter, but not for one (shown for the function itself, no caller found where it matters) | `MnPosDef.cxx:94-95`, `:134` | S3 |
| X24 | Scan accepts an index one too large (`>` instead of `>=`) | `Minuit2Minimizer.cxx:1130` | V |

## 3. What made the mistakes possible

### C1. One class stores the same thing twice and keeps it in sync by hand

`MnUserParameterState` has 10 members (`MnUserParameterState.h:147-158`). External value and `fIntParameters` are two forms of one value, `fCovariance` and `fIntCovariance` of one matrix, `fCovarianceValid` and `fCovStatus` overlap. Every setter has to update all of them (`MnUserParameterState.cxx:303-404`).
*Explains:* E8, E13, E24, X4, X5, X15, X16.
*Would prevent it:* store one form, compute the other. If both must stay for speed, one private function `RebuildInternal(e)` and one `InvalidateCovariance()` that every setter calls. One optional covariance with its status replaces two flags. No public change is needed.

### C2. Results are rebuilt through the public setters

The constructor from `MinimumState` (`:96-162`) does not copy the transformation. It adds each parameter again by name, then limits, then fixes. Whatever it does not mention is lost (precision, E9), side effects of the setters overwrite earlier values (X1), names must be unique (X11), and internal values are recomputed (X5).
*Would prevent it:* copy `trafo` and update values and errors in it, copy `st.Vec()` for the internal values. One change removes E9, X1, X5 and X11. **Risk:** the internal value may then lie outside the main branch, so next steps could change. Folding value *and* covariance together is the alternative.

### C3. Similar jobs are written several times

- 7 constructors (`MnUserParameterState.h:39-54`), of which two pairs repeat the same loop (`.cxx:27-39` and `:76-92`, `:44-58` and `:60-74`). E11 was the same mistake in both copies.
- HESSE decides "analytical or numerical" in two places (`MnHesse.cxx:57` and `:88-91`) with different conditions, and the two calculations have separate code for failure, positive definiteness, EDM and counts.
- The rule "which status does the minimum get after HESSE" exists in `VariableMetricBuilder.cxx:185-197`, is missing in `MnHesse.cxx:81` and `FumiliBuilder.cxx:154`, and was copied to iminuit.
- The choice between three limit transformations is repeated in five functions (`MnUserTransformation.cxx:93-107`, `:205-280`).

*Explains:* E10, E11, E15, X3, X6, X12, X22.
*Would prevent it:* delegating constructors (as #24776 does), one `ComputeHessian(mfcn, state, trafo, …)` used by both entry points, one `FinishHessian` for both calculations, and `FunctionMinimum::Add` that derives the status from the state instead of assuming `MnValid`.

### C4. Indices and coordinates are plain `unsigned int` and `double`

`Ext2int(i, …)` takes the **external** index (`MnUserTransformation.cxx:205-209`), but `Int2ext`, `DInt2Ext`, `D2Int2Ext` **and `DExt2Int`** take the internal one (`:93-96`, `:221-227`, `:242-248`, `:261-267`). The declarations leave the parameters unnamed (`MnUserTransformation.h:57-71`). Our own binding needs two index checks to get this right (`src/usertransformation.cpp`, `ext_index` and `int_index`). A mix-up is invisible as long as nothing is fixed.
*Explains:* E6, E8, E13, X9.
*Would prevent it:* small types `ExtIndex` and `IntIndex` inside the implementation, so the compiler rejects E6, E13 and X9. Cheap first step: name the parameters in the headers and add `ParameterOfInt(i)`. Types for values (internal or external double) would also catch E8, but touch far more code.

### C5. Every function reports its own calls and status

`MnFcn` counts every call that goes through it. But each exit copies that number, or an older one, into a state: `st.NFcn()`, `s0`, `fcn.NumOfCalls()`. Further copies live in `MnApplication::fNumCall`, `MnCross`, `MinosError` and `ContoursError`. The constructor of `MinimumState` takes `(…, double edm, int nfcn)`, so any double fits (E16). Status is stored as flags in three classes. iminuit counts in its own `FCN` instead.
*Explains:* E1, E14, E16, E26, X3, X6, X7, X8, X13.
*Would prevent it:* set the count once, where the outermost function returns, from the counter. Hand the same counter to nested fits instead of adding numbers. Return a state through one helper, `WithCalls(state, fcn)`.

### V and I items

- **E10, E28, X14, X20:** the contract is only in asserts, which release builds drop. Throw `std::invalid_argument` in public constructors and in `MnUserTransformation::Parameter`, keep asserts in inner loops.
- **E21, E29, E30:** status is set as a side effect and cannot be passed in. One factory for a state with all fields would serve pickling in iminuit and fits made elsewhere (SciPy).
- **X10:** `MinimumState`, `MinimumParameters` and `FunctionGradient` have no setters, so sharing is safe. `FunctionMinimum` has two. Either copy on write in `Add` and `SetErrorDef`, or return a new object as Rust does.

## 4. What the Rust port shows

Read only, `minuit2-rs` at `96956e3`.

| Defect | Rust | Why |
|---|---|---|
| E8, X5 | avoided | The state holds only external values (`user_parameter_state.rs:23-32`). There is nothing to keep in sync |
| E11 | avoided | One constructor, the covariance is an `Option` |
| X1 | avoided | Validity is set last, once (`minimum/mod.rs`, `build_user_state`) |
| X2 | avoided | `make_pos_def` returns `(matrix, was_modified)`, and the diagonal shift sets it (`posdef.rs`) |
| X10 | avoided | `MnHesse::calculate` returns a new minimum |
| E9 | reproduced | `build_user_state` starts from `MnUserParameters::new()` and adds parameters again, like C++ |
| X3 | partly reproduced | The call limit of HESSE is handled, but earlier failure flags are dropped (`hesse/mod.rs:94-140`) |
| X4 | other form | `set_limits`, `fix` and `release` do not touch the covariance at all (`user_parameter_state.rs:183-242`) |
| X6 | same count | `hesse/analytical.rs` passes on `state.nfcn()` |
| MINOS beyond a limit, covariance lost in other units | own defects | Numerical and control flow, `patches/minuit2-rs/minos/README.md`, `patches/minuit2-rs/limits/README.md` |

**Lesson:** what helped was the *shape* of the data (one form of each value, results that are not changed in place, a modification reported as return value), not the language. Where Rust copied the C++ shape, it copied the bug. The 15 reference workloads also passed with a missing derivative (`checks/parity/README.md`), so comparing two ports does not replace tests of properties.

## 5. Tests that would have caught several at once

`test/testMinuit2.cxx` has 14 tests today, most of them for one past bug each. The assignments below are reasoned from the reproducers, the tests were not written.

| Test | Rule | Would have caught |
|---|---|---|
| **T1 Honest counter** | An FCN that counts. After every public operation, reported equals real calls. Include limits, call limits, NaN and no free parameters | E1, E14, E26, X6, X7, X8, X13 |
| **T2 State invariants** | One function `CheckInvariants(state)` after every setter, constructor and fit: internal value maps to the external one, both covariances agree through the Jacobian, sizes equal the free parameters, status and flag agree | E8, E11, E13, E24, X4, X5, X15, X16 |
| **T3 Extra parameters** | Same fit with fixed and constant parameters added in front, in between and behind. Also with everything fixed | E6, E10, E13, E24, X9, X15 |
| **T4 Two paths, one answer** | HESSE from a state and from a minimum, with no derivative, a gradient, a gradient and Hessian, for each strategy | E15, X3, X6, X12 |
| **T5 Shift the cost** | Add a constant to F: same x, error and EDM within tolerance | E16, E18, E19 |
| **T6 Change the units** | x → s·x, F → c·F with `Up` | E2, E5, E22, E23 |
| **T7 Honest status** | "Accurate" implies: covariance × true Hessian ≈ 1. "Valid" implies: near the known minimum | E17, E19, E20, X2, X3 |
| **T8 Nothing lost** | State → fit → state keeps names, limits, fixed flags and precision, copies are independent | E9, X1, X10, X11 |

Order by use: **T2, T1, T3, T4**. They need almost no tuning and only small fits. Together they cover all 13 recorded state findings except E9 (T8), E16 (T5), E17 (T7) and E32 (a derivative check). T5 to T7 need tolerances and will fail today for known open problems.

Two warnings from our own notes. A test on a Mac can pass while Linux fails (`edm/README.md`), and passing unit tests missed the regressions of the HESSE steps (`hesse/README.md`), so any structural change that alters internal values (C2) also needs the fit grids.

## 6. Small pull requests that follow from this

1. X3: `MnHesse` keeps or recomputes the status of the minimum. Could remove a workaround in iminuit.
2. X2: `MnPosDef` reports the diagonal shift. A few lines, but changes status numbers, so RooFit tests must run.
3. X8 and X7: missing calls. A few lines each, together with T1.
4. X5 with X1 and X11: build the state from a copy of the transformation, together with T2. The first structural step.
5. X4: reset the covariance status with the flag.
6. X9, X18, X20, X24: one to three lines each.

The sizes are estimates, nothing was written as a patch.

## Reproduce

```cpp
// X3: a failed fit becomes valid
FunctionMinimum min = MnMigrad(rosenbrock, start)(30); // IsValid() == false
MnHesse()(rosenbrock, min);                            // IsValid() == true, Edm() == 0.56

// X2: a saddle point with an "accurate" covariance
MnUserParameterState s = MnHesse()(saddle, origin);    // x*x - y*y at (0, 0)
s.CovarianceStatus();                                  // 3
```

All probes: `probe.cpp`, `probe2.cpp` and `p3.cpp` in `../probes/evidence/`.
