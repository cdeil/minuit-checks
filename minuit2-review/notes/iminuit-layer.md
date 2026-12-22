# The iminuit layer around Minuit2

**Sources.** iminuit `develop` at 9a236302. Minuit2: working tree `~/code/oss/root/math/minuit2` (bb15f2044dd). It is behind `origin/master` in `MnFunctionCross`, `MnHesse`, `MnMinos`, `MnParameterTransformation` and `ScanBuilder`; for `MnHesse` and `MnMinos` I checked master and cite master lines for `MnMinos.cxx`. The submodule commit 035820a is "update to ROOT v6.42.00", 2026-12-14. Paths `x.cpp` mean `src/x.cpp`; `minuit.py` and `util.py` mean `src/iminuit/`; `X.h` and `X.cxx` are Minuit2.

**What "ran" means.** Python code of 9a236302, copied to a scratch folder, with a `_core` built on 2026-12-21 (found in `~/data/iminuit/tasks/stubs/venv`, its exact commit is not verified). Nothing was installed or rebuilt. Line savings are estimates.

## 1. Workaround catalogue

### 1.1 State and results

| Place | What iminuit does | Why (Minuit2) | Additive Minuit2 change | Lines saved |
|---|---|---|---|---:|
| `hesse.cpp:13-31` `update_fmin` | Builds an `MnUserFcn` with counter 0, calls the internal `MnHesse` overload, compares EDM with `10 * maxedm`, chooses the status, calls `Add` | The public overload starts the counter at `min.NFcn()` but compares it with the absolute `maxcalls` (`MnHesse.cxx:79-80, 296`), and always adds the state as `MnValid` (`MnHesse.cxx:81`, default in `FunctionMinimum.h:63`). An EDM above the goal or a reached call limit is lost. MIGRAD has the correct logic privately (`VariableMetricBuilder.cxx:186-197`) | `void MnHesse::operator()(const FCNBase&, FunctionMinimum&, unsigned maxcalls, double maxedm) const;` with `maxcalls` counting only this call. Share the status decision with `VariableMetricBuilder` | 20 |
| `functionminimum_extra.cpp:22-53` `init` | Chooses the gradient calculator, runs `MnSeedGenerator`, computes step errors, builds state and status | No constructor of `FunctionMinimum` without a `MinimumSeed` (`FunctionMinimum.h:48, 57`). The calculator choice is private in `ModularFunctionMinimizer.cxx:36-50`. The copy here lacks the `Internal` gradient case (line 43), harmless for iminuit | `FunctionMinimum MakeFunctionMinimum(const FCNBase&, const MnUserParameterState&, const MnStrategy&, double maxedm);` | 30 |
| `functionminimum_extra.cpp:55-100` `init2` | Converts external values, inverse Hessian and gradient to internal ones by hand, computes EDM and status | Same. `MnUserTransformation` has `Ext2intCovariance` (`MnUserTransformation.cxx:177-203`) but no equivalent for gradients. This manual chain rule was a bug (#1240) | `static FunctionMinimum FunctionMinimum::FromExternal(const MnUserTransformation&, span<const double> values, const MnUserCovariance&, span<const double> grad, double fval, double up, double maxedm, int nfcn, ...);` | 40 |
| `functionminimum.cpp:27-33` `hesse_failed` | ORs four conditions | `FunctionMinimum::HesseFailed` covers one of four failure states (`FunctionMinimum.h:102`, `MinimumError.h:85-91`) | Expose `MinimumError::Status FunctionMinimum::CovarianceStatus() const` | 7 |
| `userparameterstate.cpp:110-153` | Writes through a copied private layout (undefined behaviour by its own comment, line 137) | No way to set `fCovStatus`, `fValid`, `fEDM`, `fFVal`, `fNFcn` from outside (`MnUserParameterState.h:146-158`) | Constructor or factory taking all fields, see 4 | 35 |
| `usertransformation.cpp:14-27, 85-104`; #1340 replaces the layout copy | #1340 rebuilds the object with 27 lines of `Add`, clip and unclip steps | No constructor from existing parameters. `MnUserTransformation::fCache` keeps an unclipped initial value while the parameter value is clipped (`MinuitParameter.h:86-92`) | `explicit MnUserTransformation(std::vector<MinuitParameter>, double eps)` | 35 |
| `minimumstate.cpp`, `minuitparameter.cpp`, `functionminimum_pickle.cpp`, `functionminimum_extra.cpp:106-122` | Four more layout copies | None. Public constructors suffice, #1340 proves it | none, done by #1340 | 0 |
| `minuit.py:1579-1581, 2958-2959, 2969-2976`, `924-925` | Sets the precision again before each call | The constructor from `MinimumState` drops it (`MnUserParameterState.cxx:96-162`). It is lost after every fit, every `Add` and every `SetErrorDef` | [ROOT #24774](https://github.com/root-project/root/pull/24774), open | 10 |
| `util.py:219-241` | Removes limits, sets new ones, then sets value and error again | `SetLimits` treats an internal value as external (`MnUserParameterState.cxx:353-395`) | [ROOT #24773](https://github.com/root-project/root/pull/24773), open. Better: one atomic setter | 8 |
| `minuit.py:1542-1550` | Returns early with no free parameters | Out-of-bounds read in `MnHesse` | [ROOT #24775](https://github.com/root-project/root/pull/24775), open. iminuit still wants the warning | 2 |
| `minuit.py:2596-2618` | Expands the covariance of free parameters to all parameters | `MnUserCovariance` has the size of the free parameters only and does not know which they are. ROOT's own adapter has the same loop twice (`Minuit2Minimizer.cxx:770-835`) | `MnUserCovariance MnUserParameterState::FullCovariance() const` (zeros for fixed ones) | 15 |
| `minuit.py:2620-2636` | Repeats EDM goal and default call limit | Hidden in `ModularFunctionMinimizer.cxx:72-76`, `VariableMetricBuilder.cxx:63`, `MnApplication.cxx:36` and `MnHesse.cxx:191`. The result object does not store the goal | `double FunctionMinimum::EdmGoal() const`, `static unsigned MnApplication::DefaultMaxFcn(unsigned npar)` | 15 |
| `util.py:580-583` | Treats negative EDM as invalid | `IsAboveMaxEdm` only checks the flag and NaN (`FunctionMinimum.h:104`) | Treat negative EDM as not converged. This changes which fits are valid, so discuss first | 3 |

### 1.2 Errors, function calls, printing

| Place | What iminuit does | Why (Minuit2) | Additive Minuit2 change | Lines saved |
|---|---|---|---|---:|
| `minuit.py:2869-2879` `_TemporaryErrordef`, used at 1695 and 2257 | Mutates `Up()` of the user function during MINOS and contours | `MnMinos` reads `fFCN.Up()` (master `MnMinos.cxx:143`), and there is no level argument. It then warns "UP value has changed" (master line 42). I saw this message with `print_level=2` and `cl=0.9` | `MinosError Minos(unsigned par, unsigned maxcalls, double toler, double up) const` and the same for `MnContours` | 15 |
| `fcn.cpp:84, 97, 108, 119`; `fcn.hpp:44` | Four own counters, read as side channel | `MnFcn` counts only function calls (`MnFcn.h:43`), per object. No gradient, G2 or Hessian counters, and `MnApplication` adds only `min.NFcn()` (`MnApplication.cxx:52`) | `struct CallCounts {unsigned fcn, grad, g2, hessian;}` in every result | 25 |
| `fcn.cpp:156-187` | Checks NaN and result sizes | No size check on user vectors in the `FCNBase` interface (`FCNBase.h:95-139`); whether every calculator tolerates wrong sizes is not verified | Throw in `AnalyticalGradientCalculator` on wrong size | 10 |
| `userparameterstate.cpp:28-42, 68-82`, `usertransformation.cpp:37-54`, `usercovariance.cpp:21-26, 39-48` | Index and size checks | Only `assert` (`MnUserCovariance.h:37, 50`), or nothing (`MnUserTransformation.cxx:93-107`) | Throwing constructors for sizes. Index checks stay, negative indices are a Python feature | 6 |
| `strategy.cpp:23-42` `PyStrategy` | Stores the level a second time | `fStrategy` is private without a getter (`MnStrategy.h:312-314`) | `unsigned Level() const` | 12 |
| `strategy.cpp:7-16` | Compares eight fields | No `operator==`. The comparison misses `HessianCentralFDMixedDerivatives` and `HessianForcePosDef` (`MnStrategy.h:272-273`), which iminuit does not bind | `operator==` upstream | 10 |
| `equal.hpp`, `equal.cpp`, `functionminimum_extra.cpp:124-174`, `minuitparameter.cpp:8-16`, `userparameterstate.cpp:9-18`, `usercovariance.cpp:9-11`, `machineprecision.cpp:7-9` | `operator==` for 14 classes, with the one for `MnStrategy` | Minuit2 has none. One of ours was wrong (#1134) | `operator==` for value classes. Defaulted comparison needs C++20, so hand-written ones | 130 |
| `print.cpp:10-20`, `printimpl.cpp` | Replaces `MnPrint::Impl` at link time; makes a local `MnPrint` per message | Designed so (`MnPrint.h:60-66`). The prefix stack holds raw pointers in thread-local storage. The label array must follow the enum, which was a crash (#1208) | `static void MnPrint::SetHandler(std::function<void(Verbosity, const std::string&)>)` | 5 |
| `print.cpp:46-48` | Global print level only | `SetGlobalLevel` is a static (`MnPrint.h:99`) | Level per run. Large change | 0 |

### 1.3 Algorithms

| Place | What | Assessment |
|---|---|---|
| `migrad.cpp`, `simplex.cpp`, `minos.cpp`, `scan.cpp` | Plain forwards. `keep_alive` is needed because the classes store references (`MnMinos.h:63-64`, `MnApplication.h:68`) | `set_print_level` and `MnScan` have no caller in Python |
| `application.cpp:13-15` | Precision is written through `State()` | Fine |
| `contours.cpp:15-19` | Returns both MINOS errors and the points | `minuit.py:2260` drops the two errors, so the reason for a failure is lost |
| `minuit.py:1012-1024` | Grid scan in Python | `MnScan` scans one parameter after the other (`minuit.py:983-988`). A grid scan upstream is a new feature |
| `minuit.py:2944-2979` | Retries MIGRAD with strategy 2 and SIMPLEX in between | A policy of iminuit. ROOT has `CombinedMinimizer`, not compared here |

`Minuit2Minimizer` has the same problems: it sets the precision before every operation (`Minuit2Minimizer.cxx:514, 963, 1140, 1207, 1262`), synchronises `ErrorDef` by hand (916, 1196), and maps five flags to one status (640-663). Before MINOS and contours it sets the precision on `fState`, but passes `*fMinimum` (963-966, 1207-1211), so by reading the code the precision has no effect there (not run). **So the wishes below have a second user inside ROOT.**

## 2. State model of `Minuit`

### 2.1 Pieces

| Piece | Meaning |
|---|---|
| `_init_state` | `MnUserParameterState`, mutable until the first fit |
| `_last_state` | Alias of `_init_state`, alias of `_fmin._src.state`, or an own copy |
| `_fmin` | `FMin`: C++ `FunctionMinimum` plus copies of algorithm, EDM goal, four counters, ndof, time (`util.py:447-458`) |
| `_covariance` | Expanded copy of the covariance in `_last_state` |
| `_merrors` | MINOS results |
| `_fcn` | User functions, errordef, `throw_nan`, four counters |
| `_strategy`, `_tolerance`, `_precision` | Settings |
| print level | Global in C++ |

"Is the minimum stale?" is not stored. It is derived from object identity: `_fmin._src.state is not _last_state` (`minuit.py:2638-2639`). This works because pybind11 returns the same Python object for the same C++ address, and because `Add` and `SetErrorDef` assign into the same member (`FunctionMinimum.h:67, 111`).

### 2.2 State machine

```
              set value/error/limit/fixed: edits _init_state itself
                 +--+
                 v  |
  __init__ --> [UNFITTED] ---- migrad, simplex, scan, scipy, hesse ----+
  reset() -->  last IS init                                            |
      ^        fmin None                                               v
      |                                                            [SYNCED]
      +------------------------ reset ---------------------------  last IS fmin.state
      |                                                            ^        |
      |          migrad, simplex, scan, scipy, hesse, minos*       |        | set value,
      |                 +------------------------------------------+        | error, limits,
      |                 |                                                   v fixed, fixto
      +---- reset --- [MODIFIED]  last is a copy, fmin, covariance, <-------+
                                  merrors, valid, fval stay old
```

\* `minos` and `mncontour` run `hesse` first, then need a valid minimum. A scan before the first fit makes a copy (`minuit.py:997-999`); if it is interrupted, `Minuit` is in a fourth state: `_fmin` is None and `_last_state` is not `_init_state`.

### 2.3 Who updates what

U = updated, C = cleared, - = untouched, **bold** = questionable.

| Operation | `_last_state` | `_fmin` | `_covariance` | `_merrors` | counters in `fmin` |
|---|---|---|---|---|---|
| `migrad` (871-885) | U | U | U | C | U |
| `simplex` (931-945) | U | U | C | C | U |
| `scan` (1018-1038) | U, also during the scan | U | C | C | U |
| `scipy` (1439-1457) | U | U | U | C | U |
| `hesse`, SYNCED (1577-1606) | U | U | U | **-** | U |
| `hesse`, otherwise (1552-1606) | U | U, new | U | C | U |
| `hesse`, all fixed (1544-1550) | - | **-** | **-** | **-** | - |
| `minos` (1694-1723) | - | counters, time | - | U | U |
| `mncontour`, `mnprofile`, `profile`, `contour` | - | - | - | - | **-** |
| set values/errors/limits/fixed | U (copy) | **-** | **-** | **-** | - |
| `errordef` (148-154) | U if SYNCED | U, not EDM goal | U if SYNCED | **-** | - |
| `tol`, `strategy`, `precision` | - | - | - | - | - |
| `reset` (806-813) | U | C | C | C | reset in `_fcn` |

Six code blocks build an `FMin` (873, 933, 1026, 1440, 1561, 1594) and each repeats the other updates by hand.

### 2.4 Edges that are wrong today

All were run.

**B1. MINOS after SIMPLEX or scan evaluates the function at NaN.**

```python
m = Minuit(lambda x, y: (x-1)**2 + ((y-2)/3)**2 + 0.3*x*y + 5, x=1, y=1)
m.throw_nan = True
m.simplex()   # m.valid is True
m.minos()     # RuntimeError: result is NaN for [ 1.51252 nan ]
```

Without `throw_nan` there are 80 calls with NaN and both MINOS errors are invalid. `mncontour` fails with `ValueError: zero-size array to reduction operation`. With `hesse()` in between everything works. After `simplex()` with a single parameter MINOS works.
Cause: `minos` runs `hesse` only if the state was modified (`minuit.py:1670`). The minimum has no covariance (`SimplexBuilder.cxx:222`, and `functionminimum_extra.cpp:50` for the scan). `MnMinos` computes `sqrt(up / m(ind, ind))` with a zero matrix and multiplies infinity by zero (master `MnMinos.cxx:146-156`). The experimental contour already has the right check (`minuit.py:2238-2241`).
Fix in iminuit: also run `hesse` if `not self._fmin.has_covariance`. Fix in Minuit2: refuse or run HESSE if `!fMinimum.HasCovariance()`.

**B2. A rejected limit deletes the old one.**

```python
m = Minuit(lambda x: x**2, x=1); m.limits["x"] = (-3, 3)
try: m.limits["x"] = (3, 1)
except ValueError: pass
m.limits["x"]   # (-inf, inf)
```

`remove_limits` runs before `_normalize_limit` validates (`util.py:224-225`).

**B3. MINOS errors stay when `errordef` changes.** After `migrad().minos()` and `errordef = 4`, `errors[0]` goes from 1.12 to 2.24 and `merrors["x"].upper` stays 1.12. The table then shows both side by side. Same class as #1202, which fixed only the covariance.

**B4. The precision is ignored in three places.** `hesse()` and `scan()` without a fit build the seed from `_last_state` before the precision is set (`minuit.py:1024, 1555`). `minos` and `mncontour` never set it (1696, 2259). For a single-precision function with offset 1000 and `precision=1.2e-7`, `hesse()` alone gives an error of 1.086 with 43 calls; with the precision in the state 1.123 with 19 calls (exact 1.120). `minos` needs 75 instead of 52 calls, with equal errors. ROOT #24774 fixes `minos` and `mncontour` after `migrad`, but not the seeds.

**B5. `copy.copy(m)` is broken.** `m2 = copy.copy(m); m2.values["x"] = 7` changes `m`, because the views point to the original (`util.py:75`, `minuit.py:2641-2649`). After a fit, `m2.values` even shows the values of `m`. `deepcopy` and `pickle` work.

**B6. Smaller ones.**
- After changing a value, `valid`, `accurate`, `fval`, `covariance` and `merrors` describe the old point: `m.fval` gave 5.39 where the function is 88.6. Partly intended, but `fval` next to new `values` misleads.
- With all parameters fixed, `hesse()` after a modification leaves all old results in place.
- With all parameters fixed, `migrad()` reports `edm == fval` (88.6) and `valid`. This is a Minuit2 bug: the constructor `FunctionMinimum(seed, up)` passes `Fval()` as EDM (`FunctionMinimum.h:50-51`). Known, fix held back in `minuit-checks/patches/root/edm`.
- An exception during `hesse()` in MODIFIED leaves a new "External" `_fmin` (1561) next to the old covariance.
- `mncontour` and `mnprofile` do not update `fmin.nfcn` (31 while `m.nfcn` was 147). `minos` does.
- A minimum with NaN counts as modified after `deepcopy`, because `__setstate__` compares by value (2648).
- `hesse(ncall=1)` far from the minimum sets "above max EDM" and hides the call limit, because `Add` takes one status (`hesse.cpp:24-28`).

## 3. History: were these state bugs?

**Method.** Merged pull requests since 2022-12-22 (390, more than half are pre-commit updates, docs, CI). I kept fixes of the minimiser layer: `src/*.cpp`, `minuit.py`, minimiser parts of `util.py`, `minimize`, display and widgets. Fixes in `cost.py`, `describe`, `pdg_format` and CI are excluded. Classified by title and changed files; for 17 I read the description. Mixed ones count once, so take the numbers as rough.

| Class | Count | Pull requests |
|---|---:|---|
| Synchronisation or bookkeeping of state | 12 | 1138, 1194, 1200, 1201, 1202, 1203, 1207, 1262, 1275, 1289, 1291, 1302 |
| Gap in Minuit2 state worked around | 1 | 1271 |
| Memory, lifetime, ODR in the bindings | 6 | 985, 1013, 1028, 1134, 1208, 1209 |
| Numerical or coordinates | 4 | 1199, 1240, 1312, 1313 |
| Logic, validation, API | 14 | 1155, 1157, 1158, 1159, 1160, 1166, 1193, 1205, 1252, 1284, 1285, 1299, 1300, 1322 |
| Display and containers | 8 | 843, 1112, 1139, 1163, 1165, 1170, 1213, 1287 |
| Widgets, not state | 6 | 1036, 1075, 1195, 1290, 1303, 1304 |
| **Sum** | **51** | |

**The hypothesis holds in a weaker form.** State is the largest single cause of bugs in the fit logic, but not the majority: 13 of 51, or 11 of 32 without display, widgets and ODR. Most were found by one systematic review in 2026 (#1192), not reported by users, so they were long unnoticed rather than frequent.

Upstream it is clearer. Of the nine open Minuit2 pull requests, six concern state, construction or bookkeeping: #24773 (limits), #24774 (precision), #24776 (constructors read an empty covariance), #24779 (order of the initial covariance), #24780 (call count), #24781 (two HESSE overloads disagree). The merged #24754 (internal index used as external) and the held-back EDM fix are of the same kind. Not state: #24707, #24775, #24778 (test only).

**Ten instructive examples**

1. #1202: `migrad` and `scipy` kept old MINOS errors, `errordef` did not refresh the covariance. Hand-copied invalidation; B3 is the edge that was missed.
2. #1271: `hesse()` ignored the precision, errors 44 % off in the median. B4 is the rest.
3. #1201: staleness by identity broke with pickle and deepcopy.
4. #1138: `fixto` changed the stored minimum because it skipped the copy. `reset` forgot two of four counters.
5. #1207: building a minimum by hand dropped the gradient, so HESSE failed.
6. #1240: building a minimum by hand forgot the chain rule; the EDM was wrong by a factor of 10,000.
7. #1203: total instead of per-call count gave a false call limit, plus a stale covariance.
8. #1289: the EDM goal was a stale copy.
9. #1291: unpickling lost G2, because the status is spread over several flags.
10. #1134: our own `operator==` for limits was always true.

Numbers 5, 6 and 9 come from rebuilding Minuit2 objects by hand; 1, 3, 4, 7 and 8 from copies in Python.

## 4. Wish list for Minuit2, ranked by iminuit code removed

| # | Wish | Lines | Risk |
|---|---|---:|---|
| 1 | `operator==` for the value classes | 140 | Low. Decide what NaN means |
| 2 | Factories for `FunctionMinimum` from a user state, and from external values, covariance and gradient | 70 | Low, new functions. Avoids bugs like #1207 and #1240 |
| 3 | Restoring constructors: `MnUserParameterState` with all fields, `MnUserTransformation(params, eps)` | 70 | Low. Removes the last undefined behaviour |
| 4 | Error level as argument of MINOS and contours; status, goal and call limit handled in `MnHesse` for a `FunctionMinimum` | 35 | Low as overloads |
| 5 | Results carry what produced them: EDM goal, `CallCounts`, one covariance status | 45 | Medium, touches builders |
| 6 | Precision survives, limits set correctly (#24773, #24774) | 18 | Open already |
| 7 | `FullCovariance()` over all parameters | 15 | Low. ROOT's adapter gains too |
| 8 | `MnStrategy::Level()` | 12 | None. **Best first pull request** |
| 9 | Exceptions for wrong sizes and for MINOS without covariance | 10 | Medium: today asserts, so behaviour changes only where the result is undefined or NaN |

Sketch for 3 and 5:

```cpp
struct MnUserParameterStateData {   // plain, all public
   MnUserTransformation trafo; MnUserCovariance covariance, intCovariance;
   std::vector<double> intParameters;
   double fval, edm; unsigned nfcn; int covStatus; bool valid, covarianceValid;
};
explicit MnUserParameterState(MnUserParameterStateData);
MnUserParameterStateData MnUserParameterState::Data() const;

struct CallCounts { unsigned fcn = 0, grad = 0, g2 = 0, hessian = 0; };
const CallCounts &FunctionMinimum::Calls() const;
double FunctionMinimum::EdmGoal() const;
```

**An immutable result per step** would be the clean design: `MnHesse` returning a new `FunctionMinimum` instead of modifying its argument. `FunctionMinimum` copies share data (`FunctionMinimum.h:124`), so `Add` and `SetErrorDef` change every copy. An additive `[[nodiscard]] FunctionMinimum With(const MinimumState&, Status) const` that copies the data first is possible without breaking anybody. For iminuit it would also remove the need for `_copy_state_if_needed` to protect a shared object.

A status enum exists twice already (`FunctionMinimum::Status`, `MinimumError::Status`), but the first is stored as two booleans (`FunctionMinimum.h:58, 119-120`) and has no getter for the enum itself.

## 5. Possible in iminuit alone

Ordered by value for effort.

1. **Fix B1** in `minos` and `mncontour`: one condition each. New bug, wrong results for a normal call sequence.
2. **Fix B2, B3**: validate before removing; clear `_merrors` in the `errordef` setter. Two small changes.
3. **One place that commits a result.** Replace the six blocks by

   ```python
   def _commit(self, fm, algorithm, edm_goal, time, *, keep_merrors=False):
       self._last_state = fm.state
       self._fmin = FMin(fm, algorithm, *self._counters(), self.ndof, edm_goal, time)
       if not keep_merrors:
           self._merrors = MErrors()
   ```

   Saves about 50 lines, and a new algorithm cannot forget a step. Behaviour unchanged.
4. **Compute the covariance instead of storing it.** Make `covariance` read `_fmin._src.state` and drop `_covariance` and `_make_covariance` calls. Then `errordef`, `scipy` and `hesse` cannot leave it stale. `simplex` and `scan` give None by themselves: `has_covariance` was False after both (run). Cost: a new array per access, so users who write into `m.covariance` would no longer see their change; cache it per state if that matters.
5. **Fix B4 with one helper** that returns a copy of `_last_state` with the precision set, used for every C++ call that takes a state. For `minos` and `mncontour`, set `fm.state.precision` as `_hesse` does (1581).
6. **An explicit flag instead of identity.** `_copy_state_if_needed` already is the only gate for modifications, so it can set `self._modified = True` and `_commit` can reset it. Then the repair in `__setstate__` (2645-2649) and the NaN case go away. Old pickles need a default.
7. **`__copy__`**: make it a deep copy of the state that shares the function, or raise. Fixes B5.
8. **Read counters live** or update them after `mncontour` and `mnprofile`. First decide whether `fmin.nfcn` means "until the minimum" or "in total"; today it is neither.
9. **Report why a contour failed**: use the two MINOS errors that `contours.cpp:18` already returns.
10. Delete `set_print_level` and the unused `MnScan` binding. The comments in `hesse.cpp:15, 22` point to old lines (`MnHesse.cxx:83`, `MnMigrad.cxx:187`); the second is now in `VariableMetricBuilder.cxx:186`.

**Should iminuit get a state object like basin?** It nearly has one: `FMin` plus `_last_state`. Steps 3, 4 and 6 leave three pieces: the parameters to start from, the last result (immutable, with covariance and MINOS errors inside), and a modified flag. That gives most of the benefit without a change of the public API.
