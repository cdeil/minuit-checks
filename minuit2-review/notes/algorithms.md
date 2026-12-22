# Algorithm and driver layer of Minuit2: how state flows

Paths are relative to `math/minuit2/`. Line numbers refer to ROOT `origin/master` at `3ed7ebb667a`.

Evidence labels:

- **[tested]**: reproduced with a small standalone program, built with address and undefined-behaviour sanitizers from the sources of that master version. Program: `../probes/algorithms/t.cxx`, test number given as T1 to T17. The open pull requests were *not* applied.
- **[read]**: from reading the code only. Statements with a file and line but no label are also from reading.

## 1. State-flow walkthrough

```
MnUserParameters / MnUserParameterState            user, external + internal values
   | copied into MnApplication::fState
   v
MnApplication::operator()                           maxfcn default, npar == 0 shortcut
   v
ModularFunctionMinimizer::Minimize(fcn, state,...)  new MnFcn (counter = 0), picks gradient calculator
   | SeedGenerator                                  FCN + gradient (+ G2 / HESSE)
   v
MinimumSeed = MinimumState + copy of MnUserTransformation
   v
MinimumBuilder::Minimum                             vector<MinimumState>, edm goal = factor * tol * Up
   v
FunctionMinimum = seed + states + Up + 2 flags      shared, mutable
   | UserState(): MnUserParameterState(MinimumState, Up, trafo)
   v
MnApplication::fState = min.UserState()             next call starts here
   |--> MnHesse(fcn, FunctionMinimum&)  -> min.Add(state)
   |--> MnHesse(fcn, MnUserParameterState) -> new MnUserParameterState
   |--> MnMinos / MnContours -> MnFunctionCross -> many MnMigrad on copies of the user state
```

| Step | Copied | Recomputed | Dropped or changed |
|---|---|---|---|
| User state to `MnApplication` (`src/MnApplication.cxx:23-27`) | whole state, strategy | nothing | FCN only by reference |
| `MnApplication::operator()` (`:29-49`) | | default `maxfcn` | with no free parameters it returns early at `:40-48` and never updates `fState` or `fNumCall`. **[tested T5]**: FCN called once, `NumOfCalls()` is 0, `State().Fval()` is 0 while the minimum has 14.52 |
| `Minimize` (`src/ModularFunctionMinimizer.cxx:33-60`) | | default `maxfcn` again, call counter restarts at 0 | |
| Tolerance (`:73-77`) | | `toler * Up`, floor at `Eps2` | the floor uses a default `MnMachinePrecision()`, not the user's precision **[read]** |
| Seed (`src/MnSeedGenerator.cxx:43-124`) | internal values, internal covariance if present | FCN, gradient, G2, EDM, optionally HESSE | `maxfcn` is not passed on, see 2.3 |
| Builder (`src/VariableMetricBuilder.cxx:51-202`) | seed state | all | with storage level 0, reduced states without parameters are stored in between (`:330-334`) |
| `FunctionMinimum` to user state (`src/MnUserParameterState.cxx:96-162`) | names, limits, fval, EDM, call count | parameters re-added one by one, errors, external covariance, integer covariance status | precision (#24774); the distinct error states (HESSE failed, invert failed, call limit) all collapse to status 0 |
| `fState = min.UserState()` (`src/MnApplication.cxx:52`) | | | see 1.1 |
| `MnHesse` on a minimum (`src/MnHesse.cxx:74-82`) | last state, transformation | second derivatives, EDM, covariance | both validity flags are reset, see 2.1 |
| `MnHesse` on a user state (`:46-72`) | internal values, `Edm`, `NFcn` | FCN, gradient (numerical case only) | with analytical derivatives the gradient is a zero vector, see 2.4 |
| `MnMinos` (`src/MnMinos.cxx:100-207`) | user state | start point from internal covariance | holds references to FCN and minimum (`inc/Minuit2/MnMinos.h:63-64`) |

`MinimumState`, `MinimumError`, `FunctionGradient` and `MinimumSeed` are immutable handles on shared data (apart from a lazily computed Hessian in `MinimumError`). That part is clean. The mutable objects are `FunctionMinimum`, `MnUserParameterState`, `MnApplication::fState` and the call counter in `MnFcn`, and nearly all problems below sit there.

### 1.1 `MnApplication::operator()` semantics

- It is stateful: after the call, `fState` holds the result, so a second call is a warm start. If the result has a valid error matrix, the seed uses it as metric (`src/MnSeedGenerator.cxx:77-85`) and skips the negative-G2 search and the initial HESSE (`:98`, `:109`). The second call therefore starts differently from the first. `MnFunctionCross` reuses one `MnMigrad` this way (`src/MnFunctionCross.cxx:92-105`, `:153`, `:211`).
- If the previous result was an invalid *state* (for example HESSE failed inside MIGRAD), `fState.IsValid()` is false and a second call stops at `assert(fState.IsValid())` (`src/MnApplication.cxx:32`) **[read]**. Release builds go on silently. A call-limit result does not trigger this, because the flag lives in `FunctionMinimum` and not in the state **[tested T16]**. So the validity of the state and of the minimum mean different things.
- `maxfcn` applies per call; `NumOfCalls()` accumulates over calls (`:51`).
- The comment on the tolerance says `edm < tolerance * 10**-3` (`inc/Minuit2/MnApplication.h:50`). The code uses `0.002 * tol * Up` for MIGRAD (`src/VariableMetricBuilder.cxx:63`), `0.0001 * tol * Up` for Fumili (`src/FumiliBuilder.cxx:38`) and `tol * Up` for Simplex (`src/SimplexBuilder.cxx:196`). MIGRAD accepts ten times that.

### 1.2 Errordef

`Up` lives in three places: the FCN (`FCNBase::Up`), `FunctionMinimum::fErrorDef`, and folded into the numbers of `MnUserParameterState` (errors and external covariance), which does not store the value it was scaled with.

- `FunctionMinimum::SetErrorDef` (`inc/Minuit2/FunctionMinimum.h:107-112`) rescales its own user state. It cannot reach user states already copied from it, nor the FCN.
- Changing the FCN's value reaches nothing else. `MnMinos` only prints a warning (`src/MnMinos.cxx:29-31`, `:41-43`) and then mixes both values: the first step uses the user error scaled with the old value (`:129`), the shift of the other parameters uses the new one (`:143`, `:150`). The crossing search should still converge, from a worse start (not verified). `MnContours` warns only through `MnMinos`.
- After a change in the FCN only, the two HESSE overloads give different errors: the `FunctionMinimum` overload keeps `min.Up()` (via `Add`), the user-state overload uses `fcn.Up()` (`src/MnHesse.cxx:71`). **[tested T8]**: 1 against 2 for the same fit.

### 1.3 Sharing: copies of `FunctionMinimum` are aliases

`FunctionMinimum` holds a `shared_ptr<Data>` (`inc/Minuit2/FunctionMinimum.h:124`), and `Add` and `SetErrorDef` modify the shared data in place. **[tested T3]**: after `auto b = a;`, calling `b.SetErrorDef(4)` and HESSE on `b` changes `a.Up()` from 1 to 4, `a`'s errors from 1 to 2 and its number of states from 3 to 4. For the immutable classes sharing is harmless, here it is a trap: one cannot keep the MIGRAD result and compare it with the HESSE result.

`UserState()` is `const` but writes a cache (`:77-82`), and for an invalid state it rebuilds and reassigns that cache on every call. Two threads reading the same minimum may race **[read]**.

### 1.4 Global and thread state

| Item | Where | Assessment |
|---|---|---|
| Print level | `src/MnPrint.cxx:81` `thread_local` | safe, but `Minuit2Minimizer` sets and restores it by hand, so an exception thrown by the FCN leaves it changed (`src/Minuit2Minimizer.cxx:511` and `:596`) |
| Builder print level | `src/MinimumBuilder.cxx:17` | copied from the global level at construction; later changes of the global level do not reach an existing minimizer |
| Prefix filter, show-prefix flag | `src/MnPrint.cxx:72-77` | process-wide, documented as such |
| Stack allocator | `inc/Minuit2/MnMatrix.h:236-244` | one global object, but only calls `malloc` unless `MN_USE_STACK_ALLOC` is defined (`:28-30`); with it, not thread safe |
| Call counter | `inc/Minuit2/MnFcn.h:66` | plain `mutable int`, incremented inside the OpenMP loop (`src/Numerical2PGradientCalculator.cxx:99`, `:144`), so a data race and possibly lost counts when OpenMP is switched on **[read]** |
| OpenMP switch | `inc/Minuit2/GradientCalculator.h:41` | process-wide static, off by default |
| Fumili gradient | `inc/Minuit2/FumiliGradientCalculator.h:49` | mutable Hessian cached from the last call; the FCN is `const_cast` and mutated (`src/FumiliGradientCalculator.cxx:48-50`) |

`MnMachinePrecision` is an ordinary value inside `MnUserTransformation`. Its problem is not global state but lost copies (#24774) and the default instance in the tolerance floor.

## 2. Duplicated paths that must agree, and where they do not

### 2.1 Who decides that a minimum is valid

Four places classify a new state after HESSE:

| Place | EDM above 10x goal | Call limit in HESSE | Otherwise |
|---|---|---|---|
| `src/VariableMetricBuilder.cxx:186-197` | `MnAboveMaxEdm` | `MnReachedCallLimit` | `Add(latest)` |
| `src/FumiliBuilder.cxx:154` | not checked | not checked | `Add(result.back())` |
| `src/MnHesse.cxx:81` | not checked | not checked | `min.Add(st)` |
| iminuit `src/hesse.cpp`, `update_fmin` | copy of the first | copy of the first | copy of the first |

`Add` has the default `status = MnValid` and *overwrites* both flags (`inc/Minuit2/FunctionMinimum.h:63-71`). So calling `MnHesse` turns a failed fit into a valid one:

- **[tested T1]** Rosenbrock, MIGRAD stopped by the call limit at fval 2.69 with EDM 0.105: `IsValid()` is false. After `MnHesse`: EDM 0.45, `HasReachedCallLimit()` false, `IsValid()` **true**.
- **[tested T17]** A function with kinks: MIGRAD ends with `IsAboveMaxEdm()`. After `MnHesse` the EDM is 0.047, more than 20 times the limit of 0.002, and `IsValid()` is **true**.
- The reverse **[tested T2]**: if HESSE itself hits the call limit, `IsValid()` is false but `HasReachedCallLimit()` and `HesseFailed()` are also false. No flag of `FunctionMinimum` tells why.

`MnHesse` cannot do better today, because `FunctionMinimum` does not store the EDM goal. iminuit therefore replaced this overload and passes the goal in. `Minuit2Minimizer::Hesse` (`src/Minuit2Minimizer.cxx:1276`) calls the overload as is.

Whether an earlier call-limit flag should survive a successful HESSE is a decision; iminuit clears it too if the new EDM is good. The missing EDM check is a bug.

The Fumili case needs the loop to end by the "no improvement" break (`src/FumiliBuilder.cxx:125-128`) with a large EDM **[read, not reproduced]**. Fumili also runs HESSE with the user's strategy (`:111`), while MIGRAD forces a positive-definite result (`src/VariableMetricBuilder.cxx:137-139`), so they differ at strategy 3.

### 2.2 Call budget of HESSE

`ComputeNumerical` compares the *total* count with `maxcalls` (`src/MnHesse.cxx:297`). Inside MIGRAD that is right. The public overloads start the counter at the calls already made (`:52`, `:79`) and then apply a budget that the user, or the default formula at `:191`, presumably means for this HESSE.

**[tested T2]**: after a fit with 176 calls, `MnHesse(fcn, min, 100)` stops after 3 calls and replaces the good covariance by a diagonal one. With the default budget, repeating HESSE on the same minimum fails at the 25th time, although each needs about 10 calls. In practice this can hit a long fit or a low explicit limit. iminuit resets the counter (comment in its `src/hesse.cpp`). `Minuit2Minimizer` passes the *same* `MaxFunctionCalls()` to MIGRAD and HESSE (`src/Minuit2Minimizer.cxx:580`, `:590`, `:1276`), so a user limit just above what MIGRAD needs makes HESSE fail **[read]**.

### 2.3 Call limits elsewhere

- The HESSE of the seed is called without a limit (`src/MnSeedGenerator.cxx:114`, `:239`). **[tested T6]**: 10 parameters, strategy 2, `maxfcn = 50` uses 125 calls.
- `MnMinimize` on an exhausted budget: `CombinedMinimumBuilder` starts Simplex from the *original* seed with the same limit (`src/CombinedMinimumBuilder.cxx:33`) and returns the Simplex result when both fail (`:37`). **[tested T7]**: with a limit of 60 calls MIGRAD reaches 1.28, `MnMinimize` returns **655.6**, without a covariance. It throws away the better point. It also replaces the user's strategy by `MnStrategy(2)` (`:32`), losing individual settings.
- `MnFunctionCross` gives the full `maxcalls` to each of its up to about 30 MIGRAD runs (`src/MnFunctionCross.cxx:47`, `:105`, `:153`, `:211`, `:290`, `:502`), and `MnContours` the full contour budget to each crossing (`src/MnContours.cxx:332`).
- `MnContours` ignores the calls of the crossings at a parameter limit: `findCrossValue` (`src/MnContours.cxx:95-105`) never adds `crossResult.NFcn()`. **[tested T15]**: reported 100, made 112.
- The default formula `200 + 100 n + 5 n²` exists in six executable places: `src/MnApplication.cxx:36`, `src/ModularFunctionMinimizer.cxx:54`, `src/MnFumiliMinimize.cxx:27`, `src/FumiliMinimizer.cxx:47`, `src/MnHesse.cxx:191`, `src/Minuit2Minimizer.cxx:500`. The MINOS variant is in `src/MnMinos.cxx:114` and `src/Minuit2Minimizer.cxx:985`. They agree today.
- `FumiliMinimizer` hard-codes `NFcn = 1` and `EDM = 1e10` in its seed (`src/FumiliMinimizer.cxx:73`). `EvaluateAll` calls the FCN directly and is not counted (`src/FumiliGradientCalculator.cxx:50`).

### 2.4 The `MnHesse` overloads

| | user state (`:46`) | minimum (`:74`) | internal (`:84`) |
|---|---|---|---|
| chooses analytical if | `HasGradient` (#24781) | via internal | state's gradient is analytical *and* FCN has gradient and Hessian |
| gradient for the EDM | zero vector if analytical | from the last state | given |
| errordef | `fcn.Up()` | `min.Up()` | none |
| flags | none | reset | none |

**[tested T4]** With analytical gradient and Hessian, HESSE on a user state far from the minimum reports `Edm() == 0` and `NFcn() == 0`. The numerical path gives 14.52 at the same point. The comment says "no need to compute gradient here" (`:58`), but `ComputeAnalytical` estimates the EDM from it (`:128`, `:163`). The diff of #24781 leaves this path unchanged. A zero EDM claims perfect convergence.

`ComputeAnalytical` and `ComputeNumerical` repeat the steps "force positive definite, invert, fall back to diagonal, estimate EDM, build state", and differ:

- The diagonal fallback guards small or negative G2 in the numerical version (`:404`) and divides blindly in the analytical one (`:145`).
- `HessianForcePosDef` is respected only numerically (`:391`, `:417` against `:133-134`, `:155`).
- After failed inversion the numerical version keeps the old gradient, the analytical one the new G2 (`:408` against `:148`).

### 2.5 Covariance status

The mapping from `MinimumError::Status` to the integer -1 to 3 is written twice: `src/MnUserParameterState.cxx:137-160` and `src/Minuit2Minimizer.cxx:1343-1353`. They disagree for a matrix that is not positive definite. **[tested T10]**: strategy 3, `CovMatrixStatus()` returns 1 ("only approximate"), the user state of the same minimizer returns 0, and the header documents 0 (`inc/Minuit2/Minuit2Minimizer.h:209`). The cause is that `MinimumError::IsValid()` includes `IsNotPosDef()` (`inc/Minuit2/MinimumError.h:82`). `Minuit2Minimizer::Hesse` has a third mapping for its status code, see section 3.

### 2.6 EDM

One estimator is used in the gradient-based code, which is good. The value is then corrected by `1 + 3 * Dcovar` before comparison (`src/VariableMetricBuilder.cxx:337`, `src/FumiliBuilder.cxx:500`), but the uncorrected value is stored (`:329`). So a minimum may report an EDM below the goal and still be flagged above it **[read]**. The outer loop compares the uncorrected value (`:130`, `:186`), with a comment that asks whether that is right (`:131`).

The goal itself is copied in iminuit (`_edm_goal` in `src/iminuit/minuit.py`, with the factor 0.002). That copy uses the user's precision for the floor, the C++ code the default one, so they can disagree if the user sets a low precision **[read]**.

### 2.7 Building states by hand

About 30 places in the algorithms construct a `MinimumState`, eleven of them in `MnHesse.cxx`. The last two arguments are a bare `double edm, int nfcn`. `FunctionMinimum(seed, up)` passes `Fval()` in the EDM slot (`inc/Minuit2/FunctionMinimum.h:50-51`), which fits the known wrong EDM of a fit that returns its starting point. #24780 is a stale `nfcn` from the same pattern. `MinimumSeed::fValid` is always true (`inc/Minuit2/MinimumSeed.h:27`), so the check at `src/VariableMetricBuilder.cxx:79` is dead code.

## 3. `Minuit2Minimizer`: workarounds and bookkeeping

It keeps **two** states: `fState` (user state, also the input) and `fMinimum`. Many bugs here are the two drifting apart. Line numbers without a file are in `src/Minuit2Minimizer.cxx`.

| Bookkeeping | Where | Result |
|---|---|---|
| Errordef copied to FCN and minimum before MINOS and contours | `:914-917`, `:1194-1198` | missing in `Hesse()` (`:1265-1279`). **[tested T9]**: 1-sigma fit, contour at errordef 4, errordef back to 1, `Hesse()`: errors are **2.07 instead of 1.03**, `ErrorDef()` says 1. `fState` is also not refreshed at `:917` |
| Precision set on `fState` before each step | `:964`, `:1208`, `:1263` | no effect if a minimum exists, since MINOS, contours and HESSE use `fMinimum`. **[tested T11]** for HESSE: identical step sizes with precision 1e-4; without a minimum they change |
| User changes after a fit | `:258-333` change only `fState` | `Hesse()` works on `fMinimum` and then overwrites `fState` (`:1276-1278`). **[tested T12]**: value set to 5 and other parameter fixed, both silently undone. The header documents that HESSE uses the minimum, but not that the changes are lost |
| Status code | `:640-680`, `:944`, `:1311-1325` | if HESSE failed, `hstatus = 1` is overwritten by 3, because the second `if`/`else if` is not chained to the first (`:1314-1319`). **[tested T10]**: status 300, documented is 100. `+=` also accumulates over repeated calls |
| Covariance status | `:1334-1359` | see 2.5 |
| HESSE after MIGRAD if the matrix is approximate | `:587-591` | reasonable, but every caller must know the `Dcovar() != 0` rule |
| MINOS bits | `:1073-1097` | re-encodes `MinosError` flags; a new minimum triggers a refit and a new MINOS (`:923-942`) |
| Strategy | `:1265` customised, `:1211` level only, `:966` default 1 | MINOS ignores the user's strategy, contours ignore the extra options **[read]** |
| Print level | five save/restore pairs | in `Contour` the level is restored *before* the contour is computed (`:1214-1219`). **[tested T13]**: debug output at print level 0 |
| Trace object | `:573-576`, `:604-606` | deleted, but the builder keeps the pointer (`inc/Minuit2/MinimumBuilder.h:47`). **[tested T14]**: the next `Minimize()` is a use after free |
| Hessian matrix | `:828` | `fState.Hessian()` inverts the covariance inside a double loop, so up to n² inversions for one matrix |
| Free to full index | `:755-878` | the same fixed/const branch written in five methods |

**Shared with iminuit**, so candidates for the core: precision that has to be set again, errordef kept in step, the EDM and call-limit rules, the reason why HESSE failed. iminuit additionally reclassifies the minimum after HESSE and resets the budget; `Minuit2Minimizer` does neither and has the bugs.

**RooFit** (`roofit/roofitcore/src/RooMinimizer.cxx` on master) keeps a third copy, `_result`, and a fourth, `_config`, and copies values by hand after each step (`fillResult`, `update`, `updateFitConfig`). Its contour code does the errordef sequence of T9: it sets `n² * errdef`, runs `Contour` and restores the option at the end (lines 684-732). A later `hesse()` should then return errors scaled by the last contour level **[read for RooFit, tested for the minimizer]**. Also, `calculateHessErrors` does `ret |= update(ret)` and `update` always returns true, so its return value hides a failed HESSE **[read]**.

## 4. What ROOT accepts here

The local clone is shallow, so this list comes from the GitHub API (commits to `math/minuit2` on master since 2019). Since 2024 most changes are by one ROOT maintainer, who also reviewed our merged pull requests.

| Precedent | What it shows |
|---|---|
| `011f7ced94` (2020, #6918), `0705015974` (2025, #17849) | reference-counted pointer replaced by `shared_ptr`, later deleted |
| `71806b3111` (2024, #16393) | gradient interface merged into `FCNBase`, described as completely backward compatible |
| `91bb4d73ef` (2024, #16443) | 325 lines of redundant public overloads removed, because the migration also works in older versions |
| `63636f6aeb` (#15037), then `d8458ddebd` (#16491) | `std::span` for parameters accepted; the change of *virtual* signatures was reverted soon after because it broke user code |
| `9135b9f20a` (2025, #18018) | `MnUserFcn` merged into `MnFcn`, with an alias header kept |
| `34076f7586` (2025, #17817) | `MnHesse` internals made private |
| `e8a2fbad34` (2025) | 233 lines of `MnApplication` facade removed, with the reason that the duplicated state interface is "prone to copy-paste errors" |
| `f25ee4ad0f`, `094847bb97` (2025, #20057) | strategy no longer converts to an integer, unused getters and setters removed |
| `1ea640073b` (2025, #20026) | two adapter classes merged |
| `34c506e239` (2025, #17925) | duplicated `Minimize` code merged |
| `195f873302` (2022, #8176) | `Status` enums added by an iminuit maintainer: a structural fix on exactly our topic |
| `d9679a1b5a` (2026, #23053) | two strategy flags made settable individually |

So source-breaking cleanup is accepted if it removes duplication and a migration path exists. I saw no commit message that argues with ABI. The hard limit is virtual functions that users override (`FCNBase`).

## 5. Improvement candidates

| # | Title | Problem and evidence | Proposed change | Risk | Size |
|---|---|---|---|---|---|
| 1 | HESSE must not validate a failed fit | 2.1, `src/MnHesse.cxx:81`, `inc/Minuit2/FunctionMinimum.h:63` | store the EDM goal in `FunctionMinimum`, one function that classifies a state, used by MIGRAD, Fumili and HESSE | source: additive; class layout changes; behaviour: some fits become invalid | M |
| 2 | HESSE budget counts only its own calls | 2.2, `src/MnHesse.cxx:52,79,297` | public overloads add the earlier calls to the limit | behaviour: more permissive | S |
| 3 | Copies of `FunctionMinimum` are independent | 1.3, `inc/Minuit2/FunctionMinimum.h:63-71,107-112` | copy the data on write in `Add` and `SetErrorDef`; cheap, since states are handles | behaviour, only for code relying on aliasing | S |
| 4 | EDM 0 from analytical HESSE on a user state | 2.4, `src/MnHesse.cxx:57-61` | compute the gradient, count the call | behaviour: EDM and count become right; one more gradient call | S |
| 5 | `Minuit2Minimizer`: errordef in `Hesse()` | 3, `src/Minuit2Minimizer.cxx:1265` | one private function used by all three steps, which also refreshes `fState` | behaviour: correct errors | S |
| 6 | `Minuit2Minimizer`: dangling trace object | 3, `src/Minuit2Minimizer.cxx:604` | reset the tracer; needs a way to unset it in `MinimumBuilder` | additive | S |
| 7 | `Minuit2Minimizer`: HESSE and covariance status | 2.5, 3, `src/Minuit2Minimizer.cxx:1314,1343` | chain the conditions; use the status of the user state | status codes change to the documented ones | S |
| 8 | `Minuit2Minimizer::Contour` print level | 3, `src/Minuit2Minimizer.cxx:1214` | small guard object that restores on scope exit, also safe for exceptions | output only | S |
| 9 | `MnMinimize` returns the best point | 2.3, `src/CombinedMinimumBuilder.cxx:29-46` | return MIGRAD's result if the limit is reached; keep the user's strategy settings | behaviour | S |
| 10 | Precision in the tolerance floor | `src/ModularFunctionMinimizer.cxx:74` | use `seed.Precision()` | behaviour only with user precision | S |
| 11 | Contour call count | 2.3, `src/MnContours.cxx:100` | add the calls | count only (and the limit is reached earlier) | S |
| 12 | One default budget, one EDM factor | 2.3, 1.1 | free function for the budget; named constants; fix the comment in `inc/Minuit2/MnApplication.h:50` | additive | S |
| 13 | Failure reason of a HESSE | 2.1 | forward `Error().GetStatus()` in `FunctionMinimum` | additive | S |
| 14 | One tail for both Hessian calculations | 2.4 | share "force, invert, fall back, estimate" | rare fallbacks change | M |
| 15 | No free parameters: update the application | `src/MnApplication.cxx:40-48` | update `fState` and `fNumCall` as in the normal path | behaviour, small | S |
| 16 | Copy-with-change methods on `MinimumState` | 2.7 | for example `state.WithNFcn(n)`, `state.WithError(err, edm)` | additive | S |
| 17 | `GetHessianMatrix` inverts once | `src/Minuit2Minimizer.cxx:828` | compute before the loop | none | S |
| 18 | Limit for the seed HESSE | 2.3 | needs the limit in the seed generator, see 6.2 | behaviour | M |
| 19 | Call counter with OpenMP | `inc/Minuit2/MnFcn.h:66` | atomic, or count per thread and add up | small cost if atomic | S |

Items 2 and 4 to 8 look like the best first pull requests: small, each with a reproducer at hand. Item 1 removes the largest workaround in iminuit's HESSE.

## 6. Bigger ideas and verdict

**6.1 The minimum knows its own goal (extends item 1).** `FunctionMinimum` stores the EDM goal and derives the flags from the last state. `Add(state)` then cannot forget the check. The existing `Add(state, status)` stays as an override. Compatible in source. Cost: decide what an old call-limit flag means after HESSE, whether `SetErrorDef` rescales the goal, and what to do for minima built without a goal (keep today's behaviour). *I recommend this one.*

**6.2 A run context instead of loose arguments.** `MnFcn` already carries FCN, transformation and counter. Adding the budget would let the seed, HESSE, MIGRAD and MINOS share one object and end the "counter starts at x, limit means y" confusion. Internal signatures already take `const MnFcn &`, so much of this is invisible to users. Cost: the virtual `MinimumBuilder::Minimum` and the seed generator keep their now redundant arguments, and the meaning of `maxfcn` must be kept per entry point. Medium size, moderate gain.

**6.3 One source of truth in `Minuit2Minimizer`.** Keep "problem" (start values, limits, options) and "result" (`fMinimum`) apart, and derive the getters from the result. Changing a parameter would mark the result as stale, similar to iminuit's check whether the last state was modified. No API change, but RooFit may rely on present behaviour in ways I did not trace. Medium to large, needs the RooFit tests.

**6.4 Explicit solver state with a step function.** In MIGRAD the loop state is already an immutable `MinimumState`, so splitting out a step looks feasible. It would allow callbacks and interruption, but it would have prevented almost none of the bugs listed here, as only #24780 is in the iteration itself. Large, low priority for this goal.

**Verdict on the hypothesis: right about the symptom, too broad about the cause.**

- Of the known fixes, about half are state bookkeeping: #24774, #24780, #24781, the start-point EDM, `HesseFailed`, the scan call count (#24612), and in a wider sense #24773. The others are different: rounding and units near limits (#24613, #24707, #24753), internal against external index (#24754, #24779), and constructors or edge cases (#24775, #24776).
- Most new findings here are state bookkeeping too, but I searched for exactly that, so the share is not representative.
- They mostly do not come from how state passes *between iteration steps*. That is immutable and sound. They come from four seams:
  1. `FunctionMinimum::Add`, whose default is "valid" and which cannot check it;
  2. metadata (EDM, call count) passed by hand as bare numbers;
  3. values stored twice or more (errordef, precision, call budget, covariance status);
  4. drivers holding a user state *and* a minimum.
- So a rewrite is not needed. Items 1, 3 and 16 address seams 1 and 2 with source-compatible changes. Seam 3 needs the small fixes and 6.2. Seam 4 is a matter for each driver.
