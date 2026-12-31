# State, status and result design in Rust optimisation libraries, and what Minuit2 can use

## Sources and method

| Library | Version read | Where |
| --- | --- | --- |
| basin | 4.2.0 line, commit `4886448` (2026-12-22) | https://github.com/jolars/basin, site https://basin.rs. Paths below are relative to `crates/basin/src/` |
| minuit2-rs | `96956e3` | `~/code/oss/minuit2-rs` |
| ganesh | `b158645` | `~/code/oss/ganesh` |
| argmin | `b300285` | https://github.com/argmin-rs/argmin. Paths relative to `crates/argmin/src/core/` |
| levenberg-marquardt | `e67066c` | https://github.com/rust-cv/levenberg-marquardt |
| nlopt wrapper | default branch, 2026-12-22 | https://github.com/adwhit/rust-nlopt |
| Minuit2 C++ | ROOT `origin/master` at `3ed7ebb` (2026-12-21) | `~/code/oss/root/math/minuit2` |

The local ROOT checkout is on a topic branch (`bb15f20`) that is behind `origin/master`. Statements marked **[ran]** come from a small C++ program compiled in the scratch directory against `origin/master`. Everything else comes from reading source.

Not covered: `optimization`/`optimize`, `cobyla`, and `faer`/`nalgebra` based solvers. minuit2-rs was read, not run.

## Four Minuit2 behaviours the comparison exposed

Each belongs to the "path X forgot Y" class, and each one maps to a pattern below.

1. **`MnHesse` can turn an unconverged minimum into a valid one [ran].** I built a `FunctionMinimum` at the start point with status `MnAboveMaxEdm` and EDM 8.03, then called `MnHesse()(fcn, min)`. Afterwards `IsValid()` is true and `IsAboveMaxEdm()` is false, with the EDM still 8.03. Cause: `MnHesse::operator()(const FCNBase&, FunctionMinimum&, unsigned)` ends with `min.Add(st)`, and `Add` defaults to `MnValid`. The minimum does not store its EDM goal, so `MnHesse` cannot do better. iminuit avoids this with its own version (`update_fmin` in `src/hesse.cpp`).
2. **The user state loses the precision [ran].** Input precision 1e-6: `min.Seed().Trafo()` keeps 1e-6, `min.UserState()` reports 8.9e-16. The constructor `MnUserParameterState(const MinimumState&, double, const MnUserTransformation&)` rebuilds the parameters one by one and never copies the precision. `MnHesse` then reads `min.UserState().Trafo()`, and `MnFunctionCross` reads `fState.Precision()`. iminuit works around it in `Minuit._hesse` by writing to `fm.state.precision`.
3. **Copies of a `FunctionMinimum` are aliases [ran].** After `auto b = a; MnHesse(2)(f, b);` the number of states in `a` goes from 4 to 5. `Add` and `SetErrorDef` mutate through a `shared_ptr`.
4. **Internal and external indices are both `unsigned int`.** `MnHesse` used `trafo.Parameter(i)` with an internal `i`, so a limit on a *fixed* parameter capped the step of a different, unlimited one. On the older checkout the probe stopped at 0.51 instead of reaching 100 **[ran]**. This is already fixed upstream (`e689933`, 2026-12-20), but nothing in the types prevents the next case.

## 1. basin

### What the "state object" is

A state is a plain, owned record of *published progress*: point, cost, optional gradient, best point so far, iteration count, evaluation counts. It holds no algorithm machinery (`core/state/progress.rs`):

```rust
struct Progress<V, D, F> {          // private; wrapped by PointState, FirstOrderState, ...
    param: V,
    evaluated: Option<(F, D)>,      // cost and derivatives become available together
    best: Option<Incumbent<V, F>>,
    iter: u64,
    counts: EvalCounts,
}
```

Details that matter:

- **Atomic replacement.** `FirstOrderState::replace(param, cost, gradient) -> Result<(), GradientDimensionMismatch>` is the public way to publish a new point. A new point with an old gradient cannot be expressed. "Not evaluated yet" is `None`, not a zero.
- **Capability traits.** `State` is minimal. `GradientState`, `SimplexState`, `PopulationState` and others add accessors, so a gradient check on a state without gradient fails at compile time.
- **The inverse Hessian is in the solver, not the state.** `Bfgs` has `inverse_hessian: Option<M>` (`solver/bfgs.rs`). A state alone therefore cannot resume a run. `Checkpoint<So, S> { solver, state, counts }` exists for that reason (`core/checkpoint.rs`).

Minuit2's `MinimumState` is richer here: it holds parameters, inverse Hessian, gradient, EDM and call count, which is everything MIGRAD needs to continue apart from the transformation, strategy and limits.

### Who advances it

```rust
pub trait Solver<P, S: State> {
    type Error;
    fn init(&mut self, problem: &mut Problem<P>, state: &mut S)
        -> Result<SolverInit<S::Float>, Self::Error>;
    fn next_iter(&mut self, problem: &mut Problem<P>, state: &mut S)
        -> Result<SolverStep<S::Float>, Self::Error>;
    fn check_convergence(&mut self, _: &Problem<P>, _: &S) -> Option<Termination<S::Float>>;
}
```

(`core/solver.rs`.) The state is advanced by `&mut`. The `Executor`/`Stepper` owns problem, solver and state (`core/executor.rs`). After every step one function, `step_once`, copies the counts into the state, increments the iteration and updates the best point. **Bookkeeping has one owner; solvers never touch it.** If a step returns `Err`, the half-updated state is dropped. `Stepper::step()` exposes one iteration at a time.

### Termination

```rust
#[non_exhaustive]
pub enum Termination<F> {
    Converged(Convergence<F>), Limit(Vec<ExecutionLimit>), Target { cost: F, target: F },
    Stalled(Stall<F>), Failed(NumericalFailure<F>), Cancelled, Application(ApplicationStop),
}
pub struct TerminationReport<F> { termination, stage: TerminationStage, iteration: u64 }
```

(`core/termination.rs`.) `Converged` carries which test passed and its evidence: `UpperBound { value, bound, tolerance, reference }`. The verdict travels with the numbers it was based on. A numerical failure is `Ok(result)` with `Failed`; `Err` is reserved for errors raised by the user's function.

### Counts, results, observers, bounds, uncertainties

- `Problem<P> { inner, counts }` wraps the user function. Evaluation goes through `&mut Problem`, so no interior mutability is needed. `EvalCounts` separates cost, gradient, Hessian and more. `Executor::max_evaluations(kind, n)` sets a budget per category.
- `OptimizationResult<S> { counts, state, report }`. `run_with_solver` also returns the solver, and through `Bfgs::inverse_hessian()` the last inverse Hessian.
- Observers implement `Observe<S>` (`observe_init`, `observe_iter`, `observe_final`) and have a frequency (`ObserverMode`). Stopping is separate: `stop_when` hooks and a `CancellationToken`.
- Bounds belong to the problem (`BoxBounds`), and solvers handle them natively. `ParameterTransform` is an explicit opt-in wrapper with `encode`/`decode` returning `Result` (`core/parameter_transform.rs`). Physical and unit vectors have the *same* type; only the wrapper separates them. Fixed coordinates must be eliminated by the caller.
- **There is no uncertainty estimation.** I found no covariance output for fit parameters. basin has nothing like HESSE or MINOS, which is where most of Minuit2's state complexity comes from.

## 2. minuit2-rs compared with the C++

### Kept one to one

`MinimumSeed`, `MinimumState`, `FunctionMinimum`, `MnUserParameterState`, `MnUserTransformation`, `MnStrategy`, `MnCross`, `MinosError` have the same fields and mostly the same accessors. The layering that makes C++ hard to follow is still there.

### What ownership changed

| Topic | C++ | Rust |
| --- | --- | --- |
| Sharing | `std::shared_ptr<Data> fPtr` in seed, state, error, gradient, parameters, minimum | Plain fields, `Clone` copies. No aliasing |
| User state cache | `mutable MnUserParameterState fUserState`, filled lazily in `UserState() const` | `user_state` field, built in every constructor |
| HESSE on a minimum | `void MnHesse::operator()(const FCNBase&, FunctionMinimum&, unsigned = 0) const` | `fn calculate(&self, fcn: &dyn FCN, minimum: &FunctionMinimum) -> FunctionMinimum` |
| Transformation used by HESSE | `min.UserState().Trafo()` (precision lost) | `minimum.seed().trafo()` (precision kept) |
| Status of the minimum | `FunctionMinimum(seed, states, up, Status = MnValid)` | Named constructors `new`, `with_call_limit`, `above_max_edm` |
| Internal HESSE result | `MinimumState`; the failure sits in `Error().GetStatus()` | `HesseResult { state, hesse_failed, invert_failed, made_pos_def }` |
| Default number of calls | `maxcalls = 0` means default | `Option<usize>` |
| External index lookup | `unsigned IntOfExt(unsigned)` | `fn int_of_ext(&self, ext) -> Option<usize>` |
| Call counting | `mutable int fNumCall` | `num_calls: Cell<usize>`: the same interior mutability, made visible |

The fourth row is the clearest gain: the port cannot have behaviour 2 in HESSE because it takes the transformation from the seed. The same change is possible in C++ (`MnHesse.cxx:79-80`), and `VariableMetricBuilder` already does it (`min.Seed().Trafo()`).

### Where the port is not better

- **The same duplication bug risk.** The user state is built in two places: `FunctionMinimum::build_user_state` (`minimum/mod.rs`) and `build_user_state_with_covariance` (`hesse/mod.rs`), which then overwrites the first through `set_user_state`. `build_user_state` also starts from `MnUserParameters::new()` and drops the precision, so MINOS, which starts from the user state, still loses it.
- **Behaviour 1 was ported too.** `MnHesse::calculate` ends in `FunctionMinimum::new(...)`, which clears `is_above_max_edm` without looking at the EDM. (Changed since: version 0.8.1 at 11d1690 returns `above_max_edm` in this case.)
- **The covariance status got worse.** C++ has one `MinimumError::Status`. Rust has `ErrorMatrixStatus` *plus* four booleans and `valid`, with setters that must keep them consistent (`minimum/error.rs`). Two consequences:
  - `is_accurate()` tests the status and the call limit but not `Dcovar() < 0.1`, unlike the C++.
  - `MnUserParameterState::covariance_status()` returns only 0 or 1, instead of C++ -1 to 3.
- **Minimum status is two booleans in both languages**, although both only ever set one at a time.

Lesson: moving to Rust removed aliasing and the lazy cache by force. It did not remove duplicated derivation or split status, because those are design choices, not memory safety.

## 3. ganesh

- **Types.** `Algorithm<P, S: Status, U, E>` with associated `Summary`, `Config`, `Init` (`traits/algorithm.rs`). `GradientStatus { message, x, fx, evals, hess: Option<_>, uncertainty }` is the state. `MinimizationSummary` is the separate, final, user-facing result. `L-BFGS-B` keeps its history in the algorithm object, as basin does.
- **Step.** `fn step(&mut self, current_step, problem, status: &mut S, args, config) -> Result<(), E>`. Then `check_termination`, callbacks, `postprocessing` and `summarize` run in one driver (`run_and_finalize`).
- **Status.** `StatusMessage` combines a coarse `StatusType`, a typed `StopReason` (`Converged`, `StepLimit`, `EvaluationLimit`, `NumericalFailure`, ...) and free text. According to `docs/migration-0.30.1.md`, users previously had to inspect the text.
- **Uncertainty is separate from convergence.** This is the best match for Minuit2's problem in any of the libraries (`core/summary.rs`):

```rust
#[non_exhaustive]
pub enum Uncertainty<T, B> {
    NotRequested,
    Estimated { covariance: Matrix<T, B>, standard_errors: Vector<T, B>, eigenvalue_tolerance: T },
    RankDeficient { rank: usize, eigenvalue_tolerance: T,
                    unresolved_directions: Vec<Vector<T, B>>, pseudoinverse: Matrix<T, B> },
    Unavailable { reason: UncertaintyFailure },   // InvalidFit, NegativeCurvature, EvaluationLimit, ...
}
```

  The covariance is only reachable where it exists. A failed Hessian leaves the fit result intact and records a reason. There is no equivalent of "made positive definite": negative curvature is a failure. Minuit2 needs that extra variant.
- **Profile likelihood.** `ProfileLikelihood` consumes a reference `MinimizationSummary` and returns `ProfilePoint { target, outcome }` with `ProfileOutcome::{Fit, Infeasible, InvalidFit, Error}` (`core/profile.rs`). Compare the four booleans in `MnCross`.
- **Counts.** `EvalCounts { f, g, h }` with `Add`/`AddAssign`, stored in the status and copied to the summary. Unlike basin, the algorithm must call `record_f()` itself. `EvaluationBudget` is an optional wrapper that reserves a call *before* evaluating, so the limit is strict. Minuit2's limit is checked between steps and can be exceeded.
- **Transforms.** `Transform` has checked `to_internal`/`try_to_external` and gradient/Hessian pullbacks (`traits/transform.rs`). Vectors on both sides share one type. The covariance is computed in external coordinates.
- **Checkpoints.** `CheckpointableAlgorithm` with `checkpoint(&status, next_step)` and `restore(...) -> Result`. It checks that the transform still maps the saved internal point to the saved external one, a useful consistency test.

## 4. argmin

- `Solver::next_iter(&mut self, problem: &mut Problem<O>, state: I) -> Result<(I, Option<KV>), Error>`: the state is passed **by value** and returned. `Executor` owns everything; `OptimizationResult { problem, solver, state }` hands it all back.
- `IterState` is one large struct with about 25 public fields, many of them `Option`s: `param`, `prev_param`, `best_param`, `grad`, `hessian`, `inv_hessian`, `jacobian`, `max_iters`, `termination_status`, ... (`state/iterstate.rs`). It mixes progress, configuration and status, and a solver finds out at run time that `inv_hessian` is missing. basin's narrower states avoid this. **It is a warning, not a model:** a universal state with optional parts is close to `MnUserParameterState` today.
- `TerminationStatus::{NotTerminated, Terminated(TerminationReason)}` lives in the state. Reasons: `MaxItersReached`, `TargetCostReached`, `Interrupt`, `SolverConverged`, `Timeout`, `SolverExit(String)`. No evidence, and numerical failure has no variant of its own.
- `Problem { problem, counts: HashMap<&'static str, u64> }` counts on access; the executor copies counts into the state with `func_counts`. Same single-owner idea as basin, weaker typing.
- Checkpoints save `(solver, state)`. Observers receive state plus a `KV` list of solver-specific values.
- Settings are validated by builder methods, e.g. `BFGS::with_tolerance_grad(..) -> Result<Self, Error>`.
- I found no covariance or error estimation in the core crate.

## 5. Smaller libraries

- **levenberg-marquardt**: `minimize(&self, target: O) -> (O, MinimizationReport<F>)` with `MinimizationReport { termination, number_of_evaluations, objective_function }`. `TerminationReason` has grouping methods `was_successful()` and `was_usage_issue()`. This is the pattern to copy for a flat C++ enum: fine-grained value, coarse questions as methods.
- **nlopt**: `Result<(SuccessState, f64), (FailState, f64)>`. `MaxEvalReached` is a *success* there. Encoding partial success in `Result` forces that decision; an enum does not.

## 6. Comparison

| | basin | ganesh | argmin | minuit2-rs | Minuit2 C++ |
| --- | --- | --- | --- | --- | --- |
| (a) Types | Problem / Solver / State / Result; executor owns all | Algorithm / Status / Summary | Problem / Solver / State / Result | As C++ | FCN / `MnApplication` + `MinimumBuilder` / `MinimumState` / `FunctionMinimum` |
| (a) Inverse Hessian in | Solver | Algorithm | State | State | **State** |
| (b) Step | `&mut S` | `&mut S` | By value | New value per step | New immutable value per step |
| (b) Intermediate states | Observer, `Stepper` | Observer | Observer + `KV` | History vector | History vector + `MnTraceObject` |
| (c) Termination | One enum with evidence | `StatusType` + `StopReason` + text | One enum | 2 booleans | 2 booleans, set from one enum |
| (c) Partial success | Not applicable | `Uncertainty` enum, separate | None | Enum + 5 booleans | `MinimumError::Status` + `Dcovar` + integer |
| (d) Counting | Wrapper, 10 categories | Status, by the algorithm | Wrapper, string keys | `Cell` in `MnFcn` | `mutable int` in `MnFcn`, FCN calls only |
| (d) Budget | Per category, at step boundary | Strict, reserved before the call (optional) | Iterations, time | Calls, between steps | Calls, between steps |
| (e) Int/ext types distinct | No | No | No transform | No | No |
| (e) Fixed parameters | Caller | Affine transform (caller) | Caller | Built in | **Built in** |
| (f) Errors after the fit | None | Hessian in postprocessing; profile consumes summary | None | HESSE returns a new minimum; MINOS | HESSE mutates the minimum; MINOS |
| (g) Checkpoint | Solver + state + counts, serde | Per algorithm, serde | Solver + state, serde | None found | None; the parts are public |
| (g) Equality | Derived on states | Partly | Derived on `IterState` | Not on the minimum or state | None; iminuit adds it |
| (h) Validation | Typed errors | `ConfigError` | `Result` in builders | Panics, `Option` | `assert`, off in release builds |
| (i) Configuration | Solver builders + run controls | `Config` struct | Builders, closure for the state | Builders + `MnStrategy` | `MnStrategy`, arguments, global print level |

## 7. What Minuit2 already has under another name

- **State object.** `MinimumState` is one, and it is immutable after construction. Its inclusion of the inverse Hessian makes it more complete than basin's.
- **Algorithm/driver split.** `ModularFunctionMinimizer` + `MinimumBuilder` + `MinimumSeedGenerator` + `GradientCalculator` + `MinimumErrorUpdator` are finer grained than any Rust library here.
- **Counting wrapper.** `MnFcn` is basin's `Problem<P>`. `ncall` in the constructor is the continuation mechanism.
- **Warm start and resume.** `ModularFunctionMinimizer::Minimize(const MnFcn&, const GradientCalculator&, const MinimumSeed&, ...)` is public. A run can start from any `MinimumState` wrapped in a `MinimumSeed`. It is undocumented as such, and iminuit does not use it.
- **Observer.** `MnTraceObject` receives `(iteration, MinimumState)`. It returns `void`, so it cannot stop a run, and iminuit does not bind it.
- **Strategy object.** `MnStrategy` is the configuration struct.
- **Covariance status enum.** `MinimumError::Status` is a single enum and better than the Rust port's version. The loss happens later, when it is flattened to an integer.

So the maintainer's suspicion is largely right. The *types* are fine. What basin has and Minuit2 lacks is **discipline at the boundaries**: one place that derives, one place that decides the status, one place that counts.

## 8. Transfer list for Minuit2 (additive, C++17)

Ranked by value. Names are suggestions.

### 8.1 Store the EDM goal; decide the status in one place

From basin's evidence and single decision point. The rule "EDM above 10 times the goal, else call limit, else valid" is written in the outer loop of `VariableMetricBuilder.cxx` (line 187). The inner loop (lines 351-365) has a variant that tests the call limit first and also accepts an EDM below the machine-accuracy limit. iminuit repeats the rule in `hesse.cpp`, and in `functionminimum_extra.cpp` twice without the factor 10. `MnHesse` omits it (behaviour 1). The variants must be reconciled, or kept on purpose, before they can be merged.

```cpp
// FunctionMinimum
double EdmGoal() const;                         // NaN if unknown (old constructors)
static Status Evaluate(const MinimumState &, double edmGoal);
void AddEvaluated(const MinimumState &state);   // status from the stored goal
```

`MnHesse` calls `AddEvaluated`. With an unknown goal it could at least keep an existing `MnAboveMaxEdm` flag when the new EDM is not smaller. This changes results for C++ callers, in the correct direction, so it needs its own pull request and a release note. iminuit could then drop `update_fmin`, except that it also resets the call counter there.

### 8.2 One derivation of the user state, including precision

Set the precision in the `MnUserParameterState(const MinimumState&, double, const MnUserTransformation&)` constructor:

```cpp
SetPrecision(trafo.Precision().Eps());
```

One line, no API change. With this line in a scratch copy, `UserState()` reports the input precision **[ran]**; I did not run the Minuit2 or iminuit test suites with it. By reading, it covers both HESSE and MINOS, and removes the reason for `fm.state.precision = ...` in `Minuit._hesse` for minima created with that precision. A precision changed after the fit would still need handling. Also let `MnHesse` use `min.Seed().Trafo()`, as minuit2-rs does.

### 8.3 `enum class CovarianceStatus`, and a reason when there is none

From ganesh's `Uncertainty`. Today the integer merges HESSE failure, inversion failure and call limit into 0, and iminuit rebuilds "failed" from four flags (`hesse_failed` in `src/functionminimum.cpp`).

```cpp
enum class CovarianceStatus { NotAvailable, HesseFailed, InvertFailed, CallLimit,
                              NotPosDef, MadePosDef, Approximate, Accurate };
CovarianceStatus MinimumError::CovStatus() const;   // combines GetStatus() and Dcovar()
```

Keep `CovarianceStatus()` returning `int` on `MnUserParameterState`, documented as a coarse view. Keep it separate from the convergence status: ganesh keeps the two independent, and mixing them is why `FunctionMinimum::IsValid()` is hard to explain.

### 8.4 A non-mutating HESSE and an explicit copy

From minuit2-rs. The in-place overload stays.

```cpp
FunctionMinimum MnHesse::Calculate(const FCNBase &, const FunctionMinimum &, unsigned maxcalls = 0) const;
FunctionMinimum FunctionMinimum::Clone() const;     // deep copy of Data
```

At minimum, document that copies share data (behaviour 3). Copy-on-write inside `Add` and `SetErrorDef` would be cleaner but changes behaviour for code that relies on sharing.

### 8.5 Named updates of `MinimumState`

From basin's `replace`. The sources contain about 20 `MinimumState(...)` constructions, many repeating four unchanged arguments (`st.Parameters(), ..., st.Gradient(), st.Edm(), ...`). Forgetting to update one is easy.

```cpp
MinimumState WithError(const MinimumError &, double edm, int nfcn) const;
MinimumState WithNFcn(int nfcn) const;
```

An internal refactoring with no user-visible change. Moderate value, low risk.

### 8.6 Typed parameter indices

No Rust library here does this, minuit2-rs included, but behaviour 4 argues for it.

```cpp
struct ExtIndex { unsigned value; };   // explicit construction only
struct IntIndex { unsigned value; };
const MinuitParameter &Parameter(ExtIndex) const;
const MinuitParameter &Parameter(IntIndex i) const { return Parameter(ExtOfInt(i)); }
```

Add overloads and convert internal code gradually. Indices give most of the benefit; distinct *vector* types would touch every calculator and are not worth it. A cheaper step is one helper `ParameterOfInt(unsigned)`.

### 8.7 Evaluation counts as a value

From basin and ganesh. `NFcn()` counts only function calls. Gradient, G2 and Hessian calls are invisible, so iminuit counts all four in its own `FCN` with `mutable` members.

```cpp
struct EvalCounts { unsigned fcn = 0, gradient = 0, g2 = 0, hessian = 0; };
```

Add `Counts()` to `MnFcn` and `MinimumState`. The gradient calculators hold an `FCNBase`, not an `MnFcn`, so this needs more plumbing than it appears. Medium effort.

### 8.8 Public reconstruction and equality

From `Checkpoint::from_parts`/`into_parts`. Pull request 1340 shows what is missing: a public way to set the covariance status of `MnUserParameterState`. A constructor taking all parts would remove iminuit's last layout copy. `operator==` for the value classes could move upstream from `src/functionminimum_extra.cpp`.

Related: `MinimumSeed` has a single constructor that always sets `fValid = true`, so the `!seed.IsValid()` branch in `VariableMetricBuilder.cxx:79` is dead. minuit2-rs uses `state.is_valid()` instead.

### 8.9 One outcome in `MnCross`

From `ProfileOutcome`. Replace the four booleans internally by `enum class Outcome { Valid, ParameterLimit, CallLimit, NewMinimum, Failed }`, with an `Outcome()` accessor. The existing accessors derive from it. Note that the C++ sets `fValid = true` for `CrossParLimit`, whereas minuit2-rs sets `valid: false` in `limit_reached`; an enum removes that ambiguity.

### 8.10 An observer that can stop

From basin's hooks. Add `virtual bool ShouldStop() const { return false; }` to `MnTraceObject`, checked where `TraceIteration` is called. It needs a new `FunctionMinimum::Status` value, which can break exhaustive `switch` statements downstream. Useful for time limits and interactive use.

## 9. Bigger ideas

- **A `Stepper` for MIGRAD.** `VariableMetricBuilder::Minimum` holds the loop, the HESSE check and the repeat passes in local variables. An object with `Step()` and `State()` would give progress display, interruption and exact resume. The current function becomes a loop around it. Large, and bit-identical results must be demonstrated.
- **Transformation as a wrapper around the FCN.** In basin, solvers see only one coordinate system. Minuit2 could present an internal-coordinate objective and keep `MnUserTransformation` out of HESSE and the gradient calculators. They use it for step limits at bounded parameters, so those would have to become a property of the objective. A redesign, not a cleanup.
- **`MnUserParameterState` split in two.** It is both *input* (parameters to start from) and *output* (values, covariance, EDM, count). basin and ganesh separate them. In Minuit2 it could only be a new result type next to the old one.

## 10. Patterns for iminuit's `Minuit` class

1. **Replace the identity test with explicit state.** "Was the state modified?" is `self._fmin._src.state is not self._last_state`. It needs a comment in `_copy_state_if_needed`, a repair in `__setstate__`, and special handling in `scan` and `errordef`. An explicit flag, or a small object that owns "current parameters" and "minimum they came from", says it directly.
2. **One method that installs a result.** `migrad`, `simplex`, `scan`, `scipy` and `_hesse` each set `_last_state`, `_fmin`, `_covariance` and `_merrors`, and pass four counters to `FMin`. This is basin's `step_once` idea: `self._publish(fm, algorithm, edm_goal, time, keep_merrors=False)`. No upstream change needed, and it removes the most likely place for the next "forgot to update" bug.
3. **`EvalCounts` as a frozen dataclass**, instead of four integers in `FCN`, `FMin` and every call site.
4. **A typed status on `FMin`**, e.g. `fmin.status` (converged, above EDM goal, call limit) and `fmin.covariance_status`, next to the existing booleans. ganesh's Python class exposes `stop_reason` as a string in the same way.
5. **Store `edm_goal`, precision and strategy with the minimum.** `_hesse` recomputes the goal from the algorithm *name* (`self._fmin.algorithm not in ("Simplex", "Scan")`). With 8.1 the minimum would carry it.

## 11. What not to copy

- basin's generic evidence types and capability traits: too heavy for one algorithm family.
- argmin's all-optional `IterState`.
- `Result` for non-converged fits: users need the partial result, and basin and ganesh both return it normally.
- Removing the built-in handling of fixed parameters and limits. No general Rust library here offers it as completely.
