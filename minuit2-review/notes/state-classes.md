# Minuit2 state classes: review notes

Paths are relative to `math/minuit2/`; `X.h` means `inc/Minuit2/X.h`, `X.cxx` means `src/X.cxx`. Line numbers refer to ROOT `origin/master` at `3ed7ebb667a`. A bare `:123` refers to the file named last, or to the main file of the section.

Labels: **[run]** = reproduced with a small program linked against an export of that master commit (`-DNDEBUG`, built outside the checkout); **[read]** = follows from the code; **not verified** = inferred.

## 1. Map of the object model

```
MnApplication / MnHesse / MnMinos
   takes MnUserParameterState (external + internal, plain value)
        | MnSeedGenerator
        v
FunctionMinimum -> shared_ptr<Data>                      MUTABLE, shared by copies
  MinimumSeed -> shared_ptr<Data>                        immutable
     MinimumState, MnUserTransformation, fValid (always true)
  vector<MinimumState>, each -> shared_ptr<Data>         immutable
     MinimumParameters  Vec, Dirin (internal), Fval, valid, hasStep
     MinimumError       InvHessian, Hessian (lazy cache), Dcovar, Status
     FunctionGradient   Grad, G2, Gstep (internal), valid, analytical, hasG2
     Edm, NFcn
  fErrorDef, fAboveMaxEdm, fReachedCallLimit
  fUserState: MnUserParameterState                       lazy cache

MnUserParameterState (value)
  fParameters: MnUserParameters -> MnUserTransformation
     MinuitParameter[] (external), fExtOfInt, fCache (external values), precision
  fCovariance     external coordinates, FREE parameters only
  fIntParameters  internal coordinates, free parameters only
  fIntCovariance  internal, = inverse Hessian, i.e. cov / (2 up)
  fValid, fCovarianceValid, fCovStatus, fFVal, fEDM, fNFcn
```

The inner layer (`MinimumParameters`, `MinimumError`, `FunctionGradient`, `MinimumState`, `MinimumSeed`) is sound: small, set once by a constructor, cheap to copy. The trouble is concentrated in two places:

1. `MnUserParameterState` stores the same facts several times and each mutator updates a different subset.
2. `FunctionMinimum` is a mutable object with handle semantics, and validity is derived differently at each layer.

A user must know three conventions that do not appear in the types:

| Quantity | Index | Coordinates | Scale |
|---|---|---|---|
| `Value`, `Error`, `SetLimits`, `Ext2int` | external | external | |
| `Covariance()` | **internal** | external | `2 up H^-1` |
| `IntCovariance()`, `InvHessian()` | internal | internal | `H^-1` |
| `MinimumError::Matrix()` | internal | internal | `2 H^-1` (no `up`) |
| `Int2ext`, `DInt2Ext` | internal | internal | |
| `DExt2Int` | internal | **external** | |

`Ext2int` takes an external index but its derivative `DExt2Int` takes an internal one (`MnUserTransformation.h:65-71`). The comment in `Ext2intCovariance` says that its vector holds internal values (`MnUserTransformation.cxx:180-181`), but `DExt2Int` needs external values (`MnParameterTransformation.cxx:84-88`), and `AddCovariance` passes those. #24754 and #24779 are both index mix-ups of this kind.

## 2. Findings per class

### 2.1 MnUserParameterState

**What each mutator updates.** "Stale" means that the old number is kept although it no longer applies. [read, main rows run]

| Mutator (`MnUserParameterState.cxx`) | `fIntParameters` | `HasCovariance` | covariance matrices | `fCovStatus` | fval, edm, nfcn |
|---|---|---|---|---|---|
| `Add` (new, free) :213, :237 | appended | false | stale, wrong size | **stale** | stale |
| `Add` (new, const) :261 | - | unchanged | unchanged | unchanged | stale |
| `Add` (existing name) | through the setters below | | | | |
| `Fix` :303 | erased | unchanged | both squeezed | unchanged | stale |
| `Release` :319 | inserted | false | stale, wrong size | **stale** | stale |
| `SetValue` :334 | updated | **unchanged** | unchanged | unchanged | **stale** |
| `SetError` :347 | - | unchanged | unchanged | unchanged | unchanged |
| `SetLimits` and one-sided :353-395 | converted, maybe moved inside | false | stale | **stale** | stale |
| `RemoveLimits` :397 | updated | false | stale | **stale** | stale |
| `AddCovariance` :270 | - | true | both set | set to 0 | unchanged |
| `SetPrecision` :519 | not recomputed | unchanged | unchanged | unchanged | unchanged |

Consequences:

- **`CovarianceStatus()` survives invalidation.** After MIGRAD + HESSE, `SetLimits`, `Add` or `Release` give `HasCovariance() == false` but `CovarianceStatus() == 3` ("accurate"). `Covariance()` still returns the old matrix, whose `Nrow()` can differ from `VariableParameters()` (2 vs 3 after `Add`, 1 vs 2 after `Fix` + `Release`). [run] The printer then shows "CovarianceStatus: 3" beside "matrix is not present or not valid" (`MnPrint.cxx:290-295`).
- **External and internal value disagree after `SetLimits`.** With value 5 and `SetLimits(0, 0, 1)`, `Value(0)` is 5 but the fit starts from 0.99. [run] #24773 fixes the double conversion but still changes only the internal value.
- **Errors are not kept in step with the covariance.** `Fix` squeezes the covariance through the Hessian, so the rest becomes the conditional covariance, but the parameter errors stay: `Error(1)` = 1.0328 while the square root of the variance is 1. `AddCovariance` does not update errors either. [run] Either may be intended; nothing documents it.
- **`SetValue` keeps the covariance.** This is useful for a warm start, but for a limited parameter the internal covariance contains the Jacobian of the old value, and `Fval` and `Edm` describe another point.

**`IsValid()` is true for failed results.** The constructor from `MinimumState` initialises `fValid(st.IsValid())` (:97) and then calls `Add` for each parameter, which sets `fValid = true` (:221, :245, :265). The comment at :137 shows that the same problem was noticed for `fCovarianceValid`, which is restored; `fValid` is not. If HESSE failed, the inversion failed or the call limit was reached, `MinimumState::IsValid()` is false but `UserState().IsValid()` is true. [run] The fix is one line but has two side effects. `MnApplication` asserts `fState.IsValid()` (`MnApplication.cxx:32`), so calling `migrad()` again after such a failure would abort in debug builds. And `FunctionMinimum::UserState()` uses `IsValid()` as its "cache is filled" flag (`FunctionMinimum.h:79`), so it would rebuild the state on every call.

**`AddCovariance` has two more errors besides #24779:**

- *Wrong row removed.* If the matrix is larger than the number of free parameters, one row is removed, always the one at index `nrow`, whichever parameter is fixed (:281-282). For parameters a, b, c with a fixed and `diag(1, 4, 9)`, the internal covariance is built from 1 and 4 instead of 4 and 9. [run] With two fixed parameters, still only one row is removed and the copy loop cuts off the rest. `fCovariance` keeps the full size (:277), so `Covariance()` has 3 rows for 2 free parameters. #24779 does not touch this.
- *Error definition ignored.* The internal covariance is `0.5 * cov`, marked `//?` (:296), but the constructor from `MinimumState` uses `cov = 2 up InvHessian` (:147-150). For `up` = 0.5, a state rebuilt from its own parameters and covariance has an internal covariance of 2 instead of 4. [run] The seed uses this matrix directly as inverse Hessian (`MnSeedGenerator.cxx:77-91`), so the first step and the first EDM are off by the factor `up` for every likelihood fit with a user covariance. I expect that MIGRAD recovers and only efficiency suffers (not verified).

**Constructors.** Only the constructor from `MinimumState` sets `fFVal`, `fEDM` and `fNFcn`. `(par, err)` reads `err[i]` for each parameter without any size check, not even an assert (`MnUserTransformation.cxx:50-54`). The state cannot be rebuilt from its getters, see section 3.1.

**Smaller points.** `SetLimits(10, 0)` is swapped by `MinuitParameter`, but the state compares with the unswapped numbers, so value 5 starts at 9.99999 [run]; fixed by #24773. `SetUpperLimit` silently removes an existing lower limit and vice versa (`MinuitParameter.h:107-121`); this is not documented. `Add(name, val)` for an existing free parameter does not make it constant, and adding a limited parameter again without limits keeps the limits. [run] `SetName` accepts a duplicate name, after which `Index(name)` finds only the first. [run]

### 2.2 MnUserTransformation, MnUserParameters, MinuitParameter

- **A fixed parameter can be reported at one value and evaluated at another.** `SetValue` stores the clamped value in `MinuitParameter` (`MinuitParameter.h:86-92`) but the raw value in `fCache` (`MnUserTransformation.cxx:397-398`). The FCN gets the values of fixed parameters from `fCache` (`MnFcn.cxx:41-42`). For a parameter fixed in [0, 1] and `SetValue(5)`, `Value(0)` is 1 after the fit, but the FCN was called with 5. [run] The fix is one line: `fCache[n] = fParameters[n].Value()`.
- `fCache` is `mutable` (`MnUserTransformation.h:160`), but no const method writes to it any more. The keyword can go.
- The lookup of an unknown name dereferences `end()` in release builds (`MnUserTransformation.cxx:523-526`). `SetValue("nope", 1.)` returned without any sign of an error. [run] `FindIndex` (:529) is the safe version, but `MnUserParameters` and `MnUserParameterState` do not forward it.
- `IntOfExt` of a fixed parameter returns an invalid index in release builds (:282-292). [run]
- `fExtOfInt` and `fCache` both follow from the parameter list, but no constructor takes a list of `MinuitParameter`.
- `MinuitParameter` is a plain value and fine. It declares its copy operations explicitly (:69-71), which suppresses moves, and so do `MnUserParameters.h:43-45`, `MnUserTransformation.h:45-47`, `MinosError.h:35-37` and `MnCross.h:67-69`. Deleting these lines is the whole fix.

### 2.3 MnUserCovariance

- `MnUserCovariance(unsigned int n)` is implicit (:46), so even a `double` converts to a covariance matrix. [run] The size check of the span constructor is an assert (:37); with a wrong size, `operator()` reads past the end in release builds.
- It carries no index information. Since `Covariance()` covers only free parameters, each caller writes the same mapping. `Minuit2Minimizer` does it four times (`Minuit2Minimizer.cxx:760-768`, `:774-792`, `:810-828`, `:842-851`). At :828 it even calls `fState.Hessian()`, a matrix inversion, inside the double loop.

### 2.4 MinimumError

- The `Status` enum (:30-38) is a good design: one value, mutually exclusive. The problems start when it is translated to the outer layers (section 2.7).
- Not reachable: a status other than `MnPosDef` with a `Dcovar` other than 1 or with a stored Hessian (:41-47).
- `Hessian()` is const but writes to the shared data without a lock (:54-59), so two threads reading copies of the same state can race. Only the Fumili builder uses it (e.g. `FumiliBuilder.cxx:289`).
- `Matrix()` is `2 * InvHessian` with the comment "why *2 ?" (:49). Since `up` is missing, it is the covariance only for `up` = 1.

### 2.5 MinimumParameters, FunctionGradient, MinimumState, MinimumSeed

- `FunctionGradient` infers "analytical" from the number of arguments: two vectors mean analytical, three mean numerical (:35-44). An analytical gradient with step sizes cannot be expressed.
- `MinimumSeed::IsValid()` is always true, even for an invalid state, because the only constructor sets it (`MinimumSeed.h:27`). [run]
- `MinimumState::IsValid()` treats "no covariance" as valid and "covariance failed" as invalid (:67-75). That is reasonable, and the first half is explained at :42-44.
- `MinimumError(unsigned)`, `MinimumState(unsigned)` and `MnCross(unsigned)` are implicit [run]; `FunctionGradient` already has `explicit` (:25).
- `NFcn` is `int` in `MinimumState` and `FunctionMinimum` but `unsigned` in `MinimumSeed` and `MnUserParameterState`.
- These classes can be rebuilt from their getters, except for member combinations that no public constructor creates in the first place. [read]

### 2.6 FunctionMinimum

- **HESSE turns a failed minimum into a valid one.** `Add` has the default `status = MnValid` and overwrites both failure flags (:63-70). `MnHesse::operator()(fcn, min)` calls `min.Add(st)` (`MnHesse.cxx:81`). A MIGRAD run stopped by a limit of 3 calls is invalid; after HESSE it is `IsValid() == true` with an EDM of 4.27. [run] `Minuit2Minimizer::Hesse` takes this path whenever a minimum exists, valid or not (`Minuit2Minimizer.cxx:1268-1276`), and MINOS then passes its `IsValid` check (:909). `VariableMetricBuilder` does the check correctly after its own HESSE call (`VariableMetricBuilder.cxx:186-197`), and iminuit copied that logic into `src/hesse.cpp`. The comment at `FunctionMinimum.h:68` shows that the limitation is known. The root cause: the minimum does not store the EDM goal, so HESSE cannot judge the new EDM.
- **Copies alias.** `Add` and `SetErrorDef` write through the shared pointer (:63-71, :107-112). After `auto before = min; MnHesse()(fcn, min);`, `before` has the additional state and the new validity too. [run] There is no deep copy; the workaround is `FunctionMinimum(min.Seed(), min.States(), min.Up(), status)`.
- **Same name, different meaning.** `FunctionMinimum::HasCovariance()` means "available", also after a failure (:103). `MnUserParameterState::HasCovariance()` means "valid". For a failed HESSE the first is true and the second false. [run]
- `UserState()` is a lazy cache, written from a const method without a lock (:77-82).
- An empty `states` vector is accepted, but the getters then call `back()` on it and crash. [run]
- The constructor `(seed, up)` passes `Fval` as EDM (:50-51). Already known: local branch `edm-of-seed`.
- There is no way to set the precision. `Minuit2Minimizer` sets it on its own `fState` before MINOS, contours and HESSE (:963-966, :1207-1211, :1262-1276), but these work on `*fMinimum`, so a precision changed after the fit has no effect. [read]
- The single `Status` argument cannot express "above max EDM" and "call limit" together, while the data has two flags.

### 2.7 Validity and covariance status across the layers

Measured translation of the inner status [run]:

| `MinimumError::Status` | `fm.IsValid` | `fm.HesseFailed` | `fm.HasCovariance` | `fm.HasValidCovariance` | `user.IsValid` | `user.HasCovariance` | `user.CovarianceStatus` |
|---|---|---|---|---|---|---|---|
| Unset | 1 | 0 | 0 | 0 | 1 | 0 | -1 |
| PosDef, `Dcovar` >= 0.1 | 1 | 0 | 1 | 1 | 1 | 1 | 1 |
| MadePosDef | 1 | 0 | 1 | 1 | 1 | 1 | 2 |
| NotPosDef | 1 | 0 | 1 | 1 | 1 | 1 | **0** |
| HesseFailed | 0 | 1 | 1 | 0 | **1** | 0 | 0 |
| InvertFailed | 0 | **0** | 1 | 0 | **1** | 0 | 0 |
| ReachedCallLimit | 0 | **0** | 1 | 0 | **1** | 0 | 0 |

PosDef with `Dcovar` < 0.1 gives status 3 (`MnUserParameterState.cxx:159-160`).

**There is no single definition of the integer.** Four places disagree:

- `MnUserParameterState.h:68`: "0 = not valid, 1 approximate, 2, full but made pos def, 3 accurate". It does not mention -1.
- `MnUserParameterState.cxx:140-160`: -1 is "not available"; 0 covers three kinds of failure and also a usable matrix that is not positive definite. `AddCovariance` sets 0 for a matrix supplied by the user (:298, marked `//?`).
- `Minuit2Minimizer.cxx:1334-1357`: a separate mapping from `FunctionMinimum`. Its comment says that -1 means "inversion failed or Hesse failed", but the code returns 0 for these. For NotPosDef it returns 1, where the user state says 0.
- `mathcore/inc/Math/Minimizer.h:271`: "0 not calculated".

The reason for a failure is lost when a result becomes a `MnUserParameterState`. `MnHesse` called with a state returns only such an object (`MnHesse.cxx:46-72`), so there the reason cannot be recovered at all.

### 2.8 MnGlobalCorrelationCoeff

Fine now that it is computed on demand (`MnUserParameterState.cxx:525-538`). One edge case: for a negative `denom` (matrix not positive definite), `sqrt(1 - 1/denom)` is above 1 and `IsValid()` is true (`MnGlobalCorrelationCoeff.cxx:34-38`). [read]

### 2.9 MnCross, MinosError, ContoursError

- `MinosError().Upper()` crashes: the default `MnCross` holds an empty state, and `Upper()` reads parameter 0 from it (`MinosError.h:65-79`). [run]
- `Lower()` and `Upper()` return the HESSE error if MINOS failed (:62-63, :77-78). This is documented only inside the function bodies.
- `MnCross` encodes the reason in three booleans that exclude each other by construction (:52-65). The remaining case, an invalid inner MIGRAD, sets no flag (`MnFunctionCross.cxx:119-120`), so the user cannot tell what went wrong.
- `operator()(const T &)` acts as assignment in all three classes (e.g. `MnCross.h:71`). Obsolete, but harmless.
- `MnMinos` and `MnContours` hold the minimum by reference (`MnMinos.h:64`, `MnContours.h:65`), so passing a temporary leaves a dangling reference. A copy would cost only one `shared_ptr`.

### 2.10 MnStrategy

- **MINOS and contours drop custom settings.** `NextLower()` builds a new `MnStrategy(level - 1)` (`MnStrategy.cxx:95-98`), which the inner MIGRAD runs use (`MnFunctionCross.cxx:92`, `MnContours.cxx:87`, `:193`). Tolerances, cycles and storage level set by the user have no effect there. [read]
- The level has no getter, so iminuit needs a subclass to remember it (`src/strategy.cpp` in iminuit).
- Three behaviours are tied to the level and cannot be set: `RefineGradientInHessian`, `ComputeInitialHessian`, `HessianRecomputeThreshold` (`MnStrategy.h:277-281`).

### 2.11 MnMachinePrecision

Fine. `SetPrecision` accepts 0, negative numbers and NaN without a check (:44-48).

### 2.12 LASymMatrix, LAVector

- **Move assignment leaks.** It overwrites `fData` without freeing it (`MnMatrix.h:491-498`, `:874-880`). A test loop leaked every block. [run] MIGRAD + HESSE + MINOS on a small problem showed no leak, so I have no evidence that the library itself is affected.
- **A moved-from object is broken.** The move constructor clears the pointer but keeps the size (:467-473, :845-849). Assigning a matrix of the same size to it copies to a null pointer and crashes. [run]
- Copy assignment from a smaller object throws (:484-486, :867-869). Surprising, but at least explicit. The header uses `std::runtime_error` without including `<stdexcept>` (includes at :13-21).
- Neither type has `noexcept` moves. [run]

## 3. Design of the two known wishes

### 3.1 Restore a MnUserParameterState (wish a)

A setter for the covariance status alone is not enough. `Fval`, `Edm`, `NFcn` and `IsValid` have no setters either. Internal values cannot be recomputed exactly: internal to external and back was not bit-exact in 706 of 1000 trials [run]. And the internal covariance needs `up`, which the state does not know. One constructor with all members solves this:

```cpp
/// Restore a state from the values returned by its getters.
/// Throws std::invalid_argument if a size does not match the number of free parameters.
MnUserParameterState(const MnUserParameters &par, std::span<const double> intParameters,
                     const MnUserCovariance &cov, const MnUserCovariance &intCov, int covStatus,
                     double fval, double edm, unsigned int nfcn, bool valid = true);
```

Invariants to check: `intParameters.size() == par.VariableParameters()`; both matrices are either empty or have that size; `covStatus` is in -1..3. `HasCovariance()` becomes true if the matrices are not empty. Candidate 3 should come first, because the stale matrices described in 2.1 would be rejected. One case changes: with all parameters fixed, `HasCovariance()` can be true with an empty matrix today [run] and would be restored as false.

Compatibility: additive for source and ABI (not virtual, no new member; no existing constructor has this many arguments).

For the parameters, a second constructor would replace iminuit's layout copy of `MnUserTransformation`:

```cpp
explicit MnUserParameters(std::span<const MinuitParameter> par);  // derives fExtOfInt and fCache
```

It should reject duplicate names and numbers that do not match the position. `MnUserTransformation` needs the same constructor.

**iminuit may already be able to drop most of its layout copies.** It has seven (`MinuitParameter`, `MnUserTransformation`, `MnUserParameterState`, `MinimumParameters`, `MinimumState`, `MinimumSeed`, `FunctionMinimum`). By reading, `MinimumState`, `MinimumSeed`, `MinimumParameters` and `MinuitParameter` can be rebuilt with public constructors and setters. `FunctionMinimum` can be rebuilt with `(seed, states, up, status)`, unless both failure flags are set or iminuit has changed the precision of the cached user state (#24774 should make that unnecessary). Not tested in iminuit.

### 3.2 A FunctionMinimum from a user-made result (wish c)

`MnSeedGenerator` is not strictly needed. The chain `MinimumParameters`, `MinimumState`, `MinimumSeed`, `FunctionMinimum` is public, and iminuit's SciPy path already uses it (`init2` in `src/functionminimum_extra.cpp`). But the caller must convert values, errors and covariance to internal coordinates, with the right factor `2 up`. Proposal:

```cpp
/// Construct from a result in external coordinates, e.g. from another minimizer or a scan.
/// The covariance of the state is used if it has one. The gradient is unset.
FunctionMinimum(const MnUserParameterState &state, double fval, double edm, double up,
                Status status = MnValid);
```

I prototyped this as a free function (about 10 lines) and compared it with MIGRAD + HESSE on one problem with a limited and a fixed parameter, for `up` = 1 and 0.5 [run]:

- Without covariance, followed by `MnHesse`: HESSE errors agree to about 5 digits, covariance status and MINOS errors are the same.
- With covariance, without HESSE: MINOS errors are the same.
- Without covariance and without HESSE: MINOS runs, but its result is invalid.

`MnHesse` needed no change for this: starting from an unset gradient, it found usable step sizes at strategies 0, 1 and 2 on a simple problem. It does take the numerical path even if the FCN provides a Hessian, because `IsAnalytical()` is false (`MnHesse.cxx:88`).

Points to get right:

- Compute the internal covariance as `Covariance() / (2 up)` with the Jacobian. Do not take `IntCovariance()`, because of the scale error in `AddCovariance`.
- `Dirin` must hold internal errors, since `UserState()` takes the errors from it if there is no covariance (`MnUserParameterState.cxx:121`, `:132`).
- Use the constructor with `states`, not `(seed, up)`, because of the EDM problem in 2.6.
- A covariance from the user should get `Dcovar` 1 ("approximate", status 1).

Compatibility: additive. There is no ambiguity, because `MinimumSeed` and `MnUserParameterState` do not convert into each other.

## 4. Improvement candidates

| # | Title | Problem and evidence | Proposed change | Risk | Size | Known bug |
|---|---|---|---|---|---|---|
| 1 | HESSE must not validate a failed minimum | `MnHesse.cxx:81`, `FunctionMinimum.h:63-70` | Overload `void MnHesse::operator()(const FCNBase &, FunctionMinimum &, unsigned int maxcalls, double maxEdm) const` with the check from `VariableMetricBuilder.cxx:186-197`. Without `maxEdm`, keep earlier failure flags | Overload: none. New default: behaviour, a failed fit stays invalid after HESSE | S-M | Replaces iminuit's copy in `hesse.cpp` |
| 2 | Fixed parameter evaluated outside its limits | `MnUserTransformation.cxx:398` | `fCache[n] = fParameters[n].Value()` | Bug fix | S | New; two copies of one value, like #24773 |
| 3 | Reset the covariance status on invalidation | `MnUserParameterState.cxx:220, 243, 326, 357, 373, 387, 401` | Private `void InvalidateCovariance()` that resets flag, status (to -1) and both matrices | Behaviour: `Covariance()` becomes empty instead of stale. Resetting only the status is safer | S | New |
| 4 | `AddCovariance` removes the wrong row | `MnUserParameterState.cxx:274-284` | Accept the free size or the full size; for the full size, squeeze each fixed parameter; otherwise throw | Bug fix; wrong sizes now throw | S | New, sibling of #24779 |
| 5 | `AddCovariance` ignores `up` | `MnUserParameterState.cxx:296` | `void AddCovariance(const MnUserCovariance &cov, double up, int covStatus = 0)`; the old overload keeps `up` = 1; `Minuit2Minimizer.cxx:195` passes `ErrorDef()` | Additive. In ROOT, fits with a user covariance and `up` other than 1 take another path | S | New |
| 6 | Constructor to restore a state | section 3.1 | see there | Additive | S | Wish (a) |
| 7 | `FunctionMinimum` from a user result | section 3.2 | see there | Additive | M | Wish (c) |
| 8 | One definition of the covariance status | section 2.7 | One documented enum and one function `int CovarianceStatus(const MinimumError &)`, used by `MnUserParameterState` and `Minuit2Minimizer` | Comments: none. One of the two values for NotPosDef must change | S-M | |
| 9 | Report every kind of HESSE failure | `FunctionMinimum.h:102` | `MinimumError::Status FunctionMinimum::ErrorStatus() const` and `bool HasFailedCovariance() const` (HESSE failed, inversion failed, call limit). Leave `HesseFailed` as it is and document it | Additive | S | Wish (d) |
| 10 | Exceptions for wrong input | `MnUserCovariance.h:37`, `MnUserTransformation.cxx:54, 285-289, 524` | `std::invalid_argument` or `std::out_of_range` for wrong sizes, unknown names, fixed parameters; forward `FindIndex` | Undefined behaviour becomes an exception; debug builds throw instead of aborting | M | Wish (b), #24776 |
| 11 | Validity overwritten by `Add` | `MnUserParameterState.cxx:97, 221` | Set `fValid = st.IsValid()` at the end; separate "cache is filled" flag in `FunctionMinimum::Data`; relax `MnApplication.cxx:32` | Behaviour: `UserState().IsValid()` can be false. Callers must recompile | S-M | New |
| 12 | MINOS and contours drop custom settings | `MnStrategy.cxx:95-98` | Carry over settings that differ from the defaults of the level; add `unsigned int Level() const` | Behaviour for users with custom settings only | S | |
| 13 | Matrix and vector moves | `MnMatrix.h:467-498, 845-880` | Free or swap in move assignment, zero the size, add `noexcept` | None expected | S | New |
| 14 | Keep external and internal start value equal | `MnUserParameterState.cxx:353-395` | In the limit setters, also store the moved value in the parameter | Behaviour: `Value()` can change on `SetLimits` | S | Follow-up to #24773 |
| 15 | Reason for a failed MINOS scan | `MnCross.h:85-88`, `MnFunctionCross.cxx:119-120` | `enum Status` with a getter, derived from the existing flags; keep the booleans | Additive | S | |
| 16 | Cleanup | sections 2.2, 2.3, 2.5, 2.9 | Remove defaulted copy operations and `mutable`; `explicit` size constructors; safe `MinosError()`; throw on empty `states` | `explicit` breaks callers that rely on the conversion; the rest none expected | S | |

## 5. Bigger structural ideas

**A. One source of truth in `MnUserParameterState`.** Derive the internal vectors from the external ones and store only what cannot be derived. This would remove most of the mutator table in 2.1. Obstacles: `IntParameters()` and `IntCovariance()` return references (`MnUserParameterState.h:65-66`), which needs a cache, and recomputed internal values are not bit-exact, so repeated fits would change in the last digits. A realistic first step is one private function that all mutators use to update the internal value. Cost: M, no API or ABI change for the first step.

**B. Separate start point and result.** `MnUserParameterState` is both, which is why `Fval`, `Edm` and the status go stale: editing the start point edits a result. A clean design has a start point (parameters, optional covariance) and an immutable result. In Minuit2 this would break every caller. The cheap version is to reset these fields in one place when the start point changes, or to document that they describe the last fit. iminuit can make the separation on its own side.

**C. Value semantics for `FunctionMinimum`.** Copy on write in `Add` and `SetErrorDef` (`if (fPtr.use_count() > 1) fPtr = std::make_shared<Data>(*fPtr);`) would keep all signatures and the layout. The copy is cheap, because the states are handles. Risks: code that relies on seeing changes through a copy (I did not search for this; RooFit is not in the checkout), and `use_count` is reliable only without concurrent copies.

**D. Store the EDM goal in the minimum.** Then HESSE could decide validity itself, and iminuit would not have to carry `edm_goal` beside the object. It adds a member to the private `Data` struct; since the constructors and getters are inline, callers must recompile. Cost: M. This is the clean version of candidate 1.

**E. Typed indices** (`IntIndex`, `ExtIndex`) would have caught #24754 at compile time. As public API this is too invasive, and even inside the library the diff is large for the gain. A helper such as `trafo.ParameterOfInt(i)` covers the most frequent use at almost no cost.

## 6. What is fine as it is

The immutable inner classes, the `MinimumError::Status` enum, `MinuitParameter`, `MnMachinePrecision`, the global correlation on demand, and the table of settings in `MnStrategy.h`. The `std::vector` copies from `Params()` and `Errors()` are not worth changing, since `MinuitParameters()` gives access without a copy. I found no problem caused by `unsigned int` instead of `size_t`.
