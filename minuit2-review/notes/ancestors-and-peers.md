# Ancestors and peers of Minuit2: how they hold state

Working notes for the Minuit2 API review, 2026-12-22.

**Sources and citation style**

- `m2/` = `~/code/oss/root/math/minuit2/`. All line numbers are for `origin/master` `3ed7ebb667`. The local working tree is slightly older; for the files that differ (`MnHesse`, `MnMinos`, `MnFunctionCross`, `MnParameterTransformation`, `ScanBuilder`), read them with `git show origin/master:...`.
- FORTRAN = MINUIT 96.03 from the CERNLIB mirror [`apc-llc/cernlib@ef83476`, `2006/src/packlib/minuit`](https://github.com/apc-llc/cernlib/tree/ef83476ab09eed4972aff95685fcb27c24e6a18c/2006/src/packlib/minuit). Cited as `mnhess.F:155`.
- `TMinuit.cxx` is not in the working tree (sparse checkout); it was read from git.
- RooFit was read from GitHub at `3ed7ebb667` (also absent from the sparse checkout).
- "**Ran**" marks something executed, not only read. The FORTRAN was compiled with gfortran, Minuit2 from the master sources above, and iminuit was the 2.33.0 build in `~/code/oss/iminuit`.

## Main result

FORTRAN MINUIT has one global state and a few choke points that invalidate it (`MNRSET`, plus explicit resets in `MNEXCM`). Minuit2 replaced this with immutable values inside the minimiser, which is better. But the *user-side* object, `MnUserParameterState`, is mutable, and most of the invalidation rules did not move into its setters. Six rules are lost or half lost. One of them gives a wrong parameter error that is labelled "accurate", and it can be reached from iminuit's public API.

---

# Half 1: FORTRAN MINUIT and TMinuit

## 1.1 The global state

`d506cm.inc:18-47` declares everything. The parts that matter here:

| Block | Content |
|---|---|
| `MN7EXT` | `U`, `ALIM`, `BLIM`: external values and limits |
| `MN7INT` | `X`, `XT`, `DIRIN`: internal values, saved copy, steps |
| `MN7ERR` | `ERP`, `ERN` (MINOS), `WERR` (parabolic), `GLOBCC` |
| `MN7DER` | `GRD`, `G2`, `GSTEP` |
| `MN7VAR` / `MN7VAT` | `VHMAT` covariance / `VTHMAT` saved copy |
| `MN7MIN` | `AMIN`, `UP`, `EDM`, `FVAL3`, `EPSI`, `APSI`, `DCOVAR` |
| `MN7CNV` | `NFCN`, `NFCNMX`, ..., `ISTRAT` |
| `MN7FLG` | `ISW(1..7)` |
| `MN7TIT` | `CFROM`, `CSTATU`: which command ran last, and its status text |

(`EDM` and `APSI` are in `MN7MIN`, not in `MN7CNV`, which holds the counters and the strategy.)

The status switches:

- **`ISW(1)`** call limit reached. Set in `mnmigr.F:268` and `mnsimp.F:188`; cleared at the start of *every* command (`mnexcm.F:147`).
- **`ISW(2)`** covariance status: 0 not calculated, 1 approximate, 2 forced positive-definite, 3 accurate (`mnstat.F:20-24`). The texts are in `COVMES` (`mninit.F:59-62`).
- **`ISW(3)`** user gradient in use.
- **`ISW(4)`** convergence: 1 converged, -1 failed (`mnmigr.F:50,294,310`), 0 reset.

`DCOVAR`, the estimated relative error of the covariance, drives `ISW(2)` during MIGRAD (`mnmigr.F:262-264`): above 0.1 a "3" is demoted to 1, below 0.05 a "1" is promoted to 3.

`MNSTAT` returns `FMIN, FEDM, ERRDEF, NPARI, NPARX, ISTAT` in one call. It sanitises undefined values: with `AMIN` undefined it reports `ISTAT=0` (`mnstat.F:36-40`). It does *not* return convergence. That is reported by `IERFLG` from `MNEXCM` (0 normal, 4 abnormal termination; `mnexcm.F:90-99`).

## 1.2 Who updates and who invalidates

| Event | Effect | Where |
|---|---|---|
| New parameter definition | `MNRSET(1)`: `AMIN` undefined, `EDM=BIGEDM`, `ISW(4)=ISW(2)=0`, `DCOVAR=1`, MINOS errors 0 | `mnparm.F:177`, `mnrset.F:19-35` |
| `SET PAR` | `MNRSET(1)`, then `ISW(2)=MIN(old,1)`: the matrix is **kept but demoted to approximate**, `DCOVAR` stays 1 | `mnset.F:123-131` |
| `SET LIM` | `MNEXIN`, `MNRSET(1)`: everything undefined | `mnlims.F:120-123` |
| `FIX` | Matrix reduced to the conditional one (`mnfixp.F:64-79`); `MNRSET(0)` demotes 3 to 1 and clears MINOS errors; `MNWERR` **recomputes the errors** | `mnexcm.F:255,262` |
| `RELEASE` | `ISW(2)=0`, `DCOVAR=1`, `EDM=BIGEDM`, `ISW(4)=0` | `mnfree.F:97`, `mnexcm.F:256-261` |
| `SET ERR` | MINOS errors zeroed, `MNWERR` rescales errors | `mnset.F:152-162` |
| `HESSE` | Sets `ISW(2)`, `DCOVAR`, `EDM`, `AMIN`. **Never touches `ISW(4)`**: it cannot turn a failed fit into a converged one | `mnhess.F:58,155,190-209` |
| `MIGRAD` | Failure demotes covariance 3 to 1 | `mnmigr.F:293` |
| `MINOS` | Calls `MNCUVE` first, which **runs MIGRAD if not converged and HESSE if covariance < 3**. Saves and restores its state by hand. A new minimum resets everything and restarts MIGRAD | `mncuve.F:18-25`, `mnmnot.F:23-39,141-166`, `mnexcm.F:199-206` |
| `MNWERR` | Derives errors and global correlations from the matrix, in one place | `mnwerr.F` |

The FORTRAN scheme is not flawless. `RESTORE` forgets `ISW(4)=0`, which `RELEASE` does (`mnexcm.F:265-276` against `256-261`). `MIGRAD` raises the global strategy from 0 to 1 and leaves it there (`mnmigr.F:284-288`). `SET COV` declares any typed-in matrix "accurate" (`mnread.F:181-182`). MINOS must restore about ten items correctly. So "path X forgot field Y" existed here too. A single store does not prevent it; a single *function that invalidates* mostly does.

## 1.3 Mapping: FORTRAN state to Minuit2

| FORTRAN | Minuit2 home(s) | Who must keep it in sync |
|---|---|---|
| `U` | `MinuitParameter` values in `MnUserTransformation::fParameters`; also `fCache` (`MnUserTransformation.h:160`) | `MnUserTransformation::SetValue` |
| `X` | `MinimumParameters::Vec()`; **second copy** `MnUserParameterState::fIntParameters` (`.h:157`) | each setter in `MnUserParameterState.cxx:303-404` |
| `ALIM`, `BLIM` | `MinuitParameter` | setters; replayed parameter by parameter in `MnUserParameterState.cxx:104-135` |
| `WERR` | `MinuitParameter::Error()`; also `MinimumParameters::Dirin()` | only the converting constructor (`:120-133`). **`Fix` does not** |
| `VHMAT` | `MinimumError::fMatrix`; `MnUserParameterState::fCovariance` **and** `fIntCovariance` | constructor `:146-150`, `Fix` `:311-312`, `AddCovariance` `:277-297` |
| `ISW(2)` | `MinimumError::Status` (7 values, `MinimumError.h:30-38`); `MnUserParameterState::fCovStatus` (int, -1..3, `.h:149`) and `fCovarianceValid` (`.h:148`); computed again in `Minuit2Minimizer::CovMatrixStatus` (`Minuit2Minimizer.cxx:1334`) | separate mappings, see 1.5 |
| `DCOVAR` | `MinimumError::fDCovar`. **Not in the user state** | lost on conversion; set to 0 again in `MnSeedGenerator.cxx:85` |
| `ISW(4)` | `FunctionMinimum::fAboveMaxEdm` plus `State().IsValid()` (`FunctionMinimum.h:96,119`) | every caller of `Add`, whose default is "valid" (`:63`) |
| `ISW(1)` | `FunctionMinimum::fReachedCallLimit` (`:120`); separately `MinimumError::MnReachedCallLimit` for HESSE | as above; translated by hand in `VariableMetricBuilder.cxx:189` |
| `AMIN` | `MinimumParameters::Fval()`; `MnUserParameterState::fFVal` | constructor only; **no setter resets it** |
| `EDM` | `MinimumState::fEDM`; `MnUserParameterState::fEDM` | as `AMIN` |
| `NFCN` | `MnFcn::fNumCall`; `MinimumState::fNFcn`; `MnUserParameterState::fNFcn`; `MnApplication::fNumCall` | every function that builds a `MinimumState` |
| `UP` | `FCNBase::Up()` **and** `FunctionMinimum::fErrorDef` | the caller; `MnMinos` only warns on a mismatch (`MnMinos.cxx:29,41`) |
| `EPSMAC` | `MnUserTransformation::fPrecision` | lost in the converting constructor (**ran**: 1e-6 in, 8.9e-16 out after MIGRAD; submitted as [ROOT #24774](https://github.com/root-project/root/pull/24774)) |
| `ISTRAT` | `MnStrategy`, passed by value | nobody; an improvement |
| `ERP`, `ERN` | `MinosError`, a free-standing value | nobody; the user must notice it is stale |
| `CSTATU`, `CFROM` | none | |

One FORTRAN variable typically became two to four. That is the price of the layers, and it is where the omissions come from.

## 1.4 The lost rules, checked by running both

Test function `(x-1)^2 + (y-2)^2 + 1.8(x-1)(y-2)`, MIGRAD then HESSE: both codes need 42 calls and give errors of 2.294.

| Then do | FORTRAN (**ran**) | Minuit2 user state (**ran**) | Rule |
|---|---|---|---|
| set x to another value | `FMIN` undefined, covariance demoted | fval, EDM and covariance unchanged, `CovarianceStatus()=3` | **lost** |
| set limits on x | all undefined | `HasCovariance()=false` but `CovarianceStatus()=3`; old fval, EDM | **half lost**, contradictory |
| release x | status 0, converged 0, EDM undefined | `HasCovariance()=false`, status still 3, old EDM | **half lost**, contradictory |
| fix x | status 1, error of y **1.000** | covariance reduced correctly (1.0), but `Error(y)` still **2.294**, status 3 | **lost**: error and matrix disagree |
| HESSE after MIGRAD hit its call limit (Rosenbrock, 40 calls) | `ISW(4)` stays -1 | `IsValid()` goes from false to **true**, with EDM 0.34 | **lost** |
| MINOS right after SIMPLEX | runs HESSE first, then finds both crossings | no covariance: result invalid, but `Lower()`/`Upper()` still return -0.768/+0.768 (HESSE says 2.294) | **lost** |

Two of these deserve detail.

**Stale covariance is reused as "accurate".** After `SetValue`, the next MIGRAD seeds from the old covariance with `dcovar = 0` (`MnSeedGenerator.cxx:77-85`, and `:198-207` for analytical gradients). FORTRAN uses the same matrix but with `DCOVAR = 1`, so strategy 1 verifies it with HESSE and strategy 0 reports "approximate". Example with two minima of different curvature, `(x^2-1)^2 exp(x/2) + y^2`: fit at x=+1, set x to the start value below, run MIGRAD again. The correct error is 0.642.

| **Ran** | Start | FORTRAN | iminuit 2.33.0 |
|---|---|---|---|
| strategy 0 | -1 | 0.389, *approximate* | 0.389, `accurate=True` |
| strategy 0 | -1.001 | 0.642, *approximate* | 0.420, `accurate=True` |
| strategy 1 | -1 | 0.642, accurate | **0.389, `accurate=True`** |
| strategy 1 | -1.001 | 0.642, accurate | 0.642, accurate |

Direct Minuit2 C++ gives the same 0.389 with status 3 for strategies 0 and 1; strategy 2 is correct (0.642). The conditions are narrow: with strategy 1 the new start must be practically at the minimum, otherwise the updates raise `dcovar` and trigger HESSE. It is still a silent wrong error under the default strategy, through `m.values[...] = ...; m.migrad()`. The rule to restore: a covariance carried across a user change is approximate. `MnUserParameterState` cannot express that today, because `DCOVAR` did not survive the split.

**`FunctionMinimum::Add` defaults to "valid".** `Add(state, status = MnValid)` overwrites both failure flags (`FunctionMinimum.h:63-71`), and `MnHesse` calls it without a status (`MnHesse.cxx:81`). iminuit does not use this overload; it derives the status itself (`src/hesse.cpp:21-30`). `Minuit2Minimizer::Hesse` does use it (`Minuit2Minimizer.cxx:1276`).

Partly compensated elsewhere: iminuit runs `hesse()` before `minos()` if the state was modified (`minuit.py:1670-1671`), which is part of `MNCUVE` rewritten in Python.

## 1.5 Duplicated: the covariance status scale

The FORTRAN 0..3 scale is computed in two places in Minuit2, and interpreted in RooFit with other meanings:

| Code | `MnUserParameterState` | `Minuit2Minimizer::CovMatrixStatus` | `RooFitResult` prints |
|---|---|---|---|
| -1 | not available (`.cxx:140`); undocumented in the header (`.h:68`) | not available | "Unknown, matrix was externally provided" |
| 0 | available but invalid, **or** not positive-definite, **or** set by the user (`.cxx:143,154,298`) | available but not *valid* | "Not calculated at all" |
| 1 | valid, not accurate | valid, not accurate, **including not positive-definite** | approximate |
| 2, 3 | same | same | same |

- A valid but not positive-definite matrix (possible if HESSE does not force it, `MnHesse.cxx:417`) is 0 in one mapping and 1 in the other (`MinimumError::IsValid` accepts it, `MinimumError.h:82`; `Minuit2Minimizer.cxx:1349`). From reading; not run.
- `RooMinimizer` passes the integer straight through (`RooMinimizer.cxx:582`), and `RooFitResult.cxx:485-491` prints -1 as "externally provided". So a Minuit2 result without covariance would be described wrongly in RooFit. From reading; not run.
- After a failed inversion FORTRAN returns a diagonal matrix with status 1 (`mnhess.F:208`). Minuit2 also returns one, but marks it invalid.

## 1.6 What FORTRAN exposes and Minuit2 does not

- `MNSTAT`: one call for value, EDM, error definition and covariance status. In Minuit2, validity is on `FunctionMinimum` and the covariance status on the user state.
- The name and outcome of the last command (`CFROM`, `CSTATU`).
- Suppressed warnings are kept in a ring buffer **with the call number** (`mnwarn.F:46-53`), so they can be read afterwards. Minuit2 only prints.
- `IMPROVE` (search for another local minimum, `mnimpr.F`) and `SEEK` (Monte Carlo, `mnseek.F`). I found no equivalent. SciPy's global optimisers cover this for iminuit users; I see no need to port them.
- `SAVE` and `SET COV`: a text format to store and restore the fit (`mnsave.F`). Minuit2 has none, and iminuit has to write private members through a `reinterpret_cast` to unpickle (`src/userparameterstate.cpp:117-150`).

Out of scope: page layout, units, the command interpreter.

## 1.7 What the authors intended

From the [MINUIT User's Guide by James and Winkler](https://seal.web.cern.ch/seal/documents/minuit/mnusersguide.pdf) (a version is in `m2/doc/Minuit2.md`) and their [slides of April 2003](https://indico.cern.ch/event/416229/contributions/1876944/attachments/855567/1194656/minuit_09_april_2003.pdf):

- Goals: accuracy and speed equal to FORTRAN, extensibility, and a kernel "clearly separated from the user" (`Minuit2.md:117-167`).
- Minimisers are stateless engines. `MnMigrad` is the stateful application on top and keeps the last result for the next step (guide 3.4.1-3.4.3).
- `MnUserParameterState` has two purposes: input to a minimisation, and the user-readable form of the result (guide 3.2.4).
- The guide *promises* correct handling of parameter changes between two minimisations (3.4.3). Section 1.4 shows where this is not kept, so fixing it restores documented behaviour.

I found **no** written rationale for the immutable, reference-counted `MinimumState`. The [slides of June 2004](https://indico.cern.ch/event/418052/contributions/1891196/attachments/865949/1211993/aam_16_06_2004.pdf) stress avoiding allocations and temporaries, which suggests performance, but that is my inference.

The dual role of `MnUserParameterState` is the root of the problem. As a result it should be frozen; as an input it should be editable. It is both, so after an edit it is a result that no longer describes anything.

A contemporary comparison: [Fischler and Sachs, CHEP03](https://arxiv.org/abs/hep-ph/0306054) designed a competing C++ package with `Problem`, `Algorithm`, `Domain`, `Termination` and `ProblemState`. They warned that `ProblemState` could become a big global common area again (section 4.2), and wanted geometric concepts such as points and gradients to be distinct types (4.8).

---

# Half 2: Peers

Web sources are the default branches on 2026-12-22 (IPOPT: `stable/3.14`).

## Ceres Solver

[`solver.h`](https://github.com/ceres-solver/ceres-solver/blob/master/include/ceres/solver.h), [`types.h`](https://github.com/ceres-solver/ceres-solver/blob/master/include/ceres/types.h), [`covariance.h`](https://github.com/ceres-solver/ceres-solver/blob/master/include/ceres/covariance.h), [`problem.h`](https://github.com/ceres-solver/ceres-solver/blob/master/include/ceres/problem.h), [`iteration_callback.h`](https://github.com/ceres-solver/ceres-solver/blob/master/include/ceres/iteration_callback.h), [`manifold.h`](https://github.com/ceres-solver/ceres-solver/blob/master/include/ceres/manifold.h)

- `Problem`, `Solver::Options`, `Solver::Summary` are separate. `Problem` takes ownership by default (`problem.h:122-124`). Parameter values live in *user arrays* and are overwritten.
- `TerminationType`: `CONVERGENCE, NO_CONVERGENCE, FAILURE, USER_SUCCESS, USER_FAILURE` (`types.h:374`), plus `message` and `IsSolutionUsable()` (`solver.h:823-831`). The defaults are pessimistic: `FAILURE` and "ceres::Solve was not called."
- Counts and times are split by phase (`solver.h:875-930`), with -1 for "not set".
- `Options::IsValid(std::string* error)` (`solver.h:63`).
- `Covariance` is a separate object with its own options. `Compute` returns false for a rank-deficient Jacobian (`covariance.h:275`); dropping small eigenvalues must be requested through `null_space_rank`. It does not silently repair a matrix.
- `Manifold` distinguishes ambient and tangent space by *method and size*, but both are `double*`, so not by type.
- `IterationCallback` receives a plain `IterationSummary` and returns continue, abort or terminate successfully (`types.h:416`).

## NLopt

[`nlopt.h`](https://github.com/stevengj/nlopt/blob/master/src/api/nlopt.h), [`nlopt-in.hpp`](https://github.com/stevengj/nlopt/blob/master/src/api/nlopt-in.hpp)

- One `nlopt_opt` holds problem, options and counter; no result object.
- One enum, sign = success (`nlopt.h:163-174`). `MAXEVAL_REACHED` is *positive*, so an exhausted budget counts as success, the opposite of MINUIT.
- `nlopt_result_to_string`, `nlopt_get_errmsg`, `nlopt_get_numevals`.
- The C++ wrapper throws for negative codes (`nlopt-in.hpp:87-93`), which can be switched off (`:620`); the last code stays available (`:327`).
- No covariance, and I saw no per-iteration callback in the header.

## GSL

[`gsl_multimin.h`](https://github.com/ampl/gsl/blob/master/multimin/gsl_multimin.h), [`gsl_multifit_nlinear.h`](https://github.com/ampl/gsl/blob/master/multifit_nlinear/gsl_multifit_nlinear.h), [`fdf.c`](https://github.com/ampl/gsl/blob/master/multifit_nlinear/fdf.c), [`convergence.c`](https://github.com/ampl/gsl/blob/master/multifit_nlinear/convergence.c)

- The workspace *is* the state, mutable and owned by the user. The user (or a `driver`) loops over `iterate` and calls a separate `test` function.
- `info` says which criterion stopped the fit (1 step, 2 gradient, 3 residual); the return code says success or failure. Two separate channels.
- `covar(J, epsrel, covar)` is a free function on the Jacobian.
- Evaluation counts live in the function struct (`nevalf`, `nevaldf`, `nevalfvv`).
- The driver's callback sees the whole workspace read-only, but returns nothing and so cannot stop the fit.

## SciPy and lmfit

[`_optimize.py`](https://github.com/scipy/scipy/blob/main/scipy/optimize/_optimize.py), [`minimizer.py`](https://github.com/lmfit/lmfit-py/blob/master/lmfit/minimizer.py), [`parameter.py`](https://github.com/lmfit/lmfit-py/blob/master/lmfit/parameter.py)

- `OptimizeResult`: `success`, `status`, `message`, `nfev`, `njev`, `nhev`, `nit`. It is a dict, and the meaning of `status` depends on the solver (`_optimize.py:114-156`). Good names, weak contract.
- A callback can receive an `OptimizeResult` as `intermediate_result` (`:90-99`): the same type during and after the fit.
- lmfit separates `success` from `errorbars` (`minimizer.py:210-214`): "the fit worked" and "the uncertainties exist" are independent. If there is no covariance, `message` is extended by "Could not estimate error-bars." It has no level for "approximate".
- `setup_bounds` (`parameter.py:936`) uses the MINUIT sine and square-root formulas. Internal values are plain floats.
- lmfit has a similar state problem: `Parameter.stderr` is a mutable field on the parameter.

## Optim.jl and IPOPT (short)

- [Optim.jl](https://github.com/JuliaNLSolvers/Optim.jl/blob/master/src/types.jl): separate `Options`, algorithm state and `MultivariateOptimizationResults`. The result stores, for each criterion, the **achieved value and the tolerance** (`f_abschange` with `f_abstol`), the call counts by kind, and one documented `TerminationCode`.
- [IPOPT](https://github.com/coin-or/Ipopt/blob/stable/3.14/src/Interfaces/IpReturnCodes_inc.h): `Solve_Succeeded` and `Solved_To_Acceptable_Level` are different codes. Minuit2 has the same distinction internally (EDM within 10 times the goal is accepted, `VariableMetricBuilder.cxx:186`) but does not report it.

## RooFitResult

- An independent snapshot: initial, final and constant parameters, matrix, `status`, `covQual`, EDM, minimum, number of invalid likelihood evaluations (`RooFitResult.h:178-198`). Built by `RooMinimizer::save` (`RooMinimizer.cxx:566`). Persistent through ROOT I/O.
- `statusHistory`: a list of (command, status) pairs, appended after each step (`RooMinimizer.h:178`). This is `CFROM`/`CSTATU` again, as a log.
- It reads through `ROOT::Math::Minimizer`, so it only gets integers. `Minuit2Minimizer` packs several steps into one (`fStatus += 10 * mstatus`, `+= 100 * hstatus`; `Minuit2Minimizer.cxx:944,1325`).

RooFit had to build a snapshot, a step log and initial values on top of Minuit2. That is the best evidence of what is missing.

## Comparison

| | Ceres | NLopt | GSL | SciPy / lmfit | RooFitResult | **Minuit2** |
|---|---|---|---|---|---|---|
| (a) Structure | Problem, Options, Summary | one object | workspace | function plus result | snapshot | FCN, `MnStrategy`, `MnApplication`, `FunctionMinimum`. Tolerance and budget are call arguments, outside the strategy |
| (b) Status | enum, message, `IsSolutionUsable` | signed enum | code plus `info` | bool, int, text; `errorbars` | int, `covQual`, history | about 10 booleans, two enums, one int. **No message** |
| (b) Partial success | covariance fails explicitly | `ROUNDOFF_LIMITED` | `rcond` | `errorbars=False` | `covQual` 0..3 | **richest**: made positive-definite, not positive-definite, HESSE failed, inversion failed |
| (c) Counts | by phase, with times | total | by kind | by kind | invalid evaluations only | total only |
| (d) Coordinates by type | no | n/a | n/a | no | user only | between layers yes, for single values no |
| (e) Uncertainty step | `Covariance` | none | `covar` | inside the fit | stored | `MnHesse`, `MnMinos`, `MnContours`. **Best** |
| (f) Validation | `IsValid(std::string*)` | exceptions with text | error codes | exceptions | log messages | mostly `assert`, so nothing in release builds |
| (g) Callback | can stop, plain summary | stop flag only | read-only | can stop | none | `MnTraceObject`: internal state, cannot stop |
| (h) Serialisation | text report | none | none | lmfit parameters as JSON | ROOT I/O | none |

---

# Transfer to Minuit2

Ranked by value for the effort. "Additive" means no existing signature changes.

**1. Give the user state one invalidation function.** Not a peer pattern but the ancestor's: port `MNRSET`. A private `MnUserParameterState::Invalidate(level)` called by all setters.

- `SetValue`: fval and EDM undefined, covariance kept but approximate.
- `SetLimits`, `RemoveLimits`, `Release`: covariance status -1 together with `fCovarianceValid = false`.
- `Fix`: recompute the errors from the reduced matrix, as `MNWERR` did.
- Seed with `dcovar = 1` if the covariance is not accurate.

*Risk: medium.* No API change, but changed numbers. MINOS and contours set values on a state on purpose (`MnMinos.cxx:174`, `MnFunctionCross.cxx:101,151`), and a higher `dcovar` there costs extra HESSE calls. Submit in small steps: the contradictory status first (no numerical effect expected), the seed separately and with benchmarks.

**2. Make the result status one question.** (Ceres, Optim.jl, IPOPT.)

```cpp
enum class MnTermination { Converged, CallLimit, AboveMaxEdm, InvalidState /* ... */ };
MnTermination FunctionMinimum::Termination() const;   // derived from existing flags
std::string   FunctionMinimum::Message() const;
```

Purely computed, so nothing new to synchronise. It would replace the priority chain in `Minuit2Minimizer.cxx:640-664`. `FunctionMinimum::Status` already exists as an enum but has no getter. *Risk: low.*

**3. One covariance quality enum with one conversion.** `enum class MnCovStatus : int { NotAvailable = -1, NotPosDef = 0, Approximate = 1, MadePosDef = 2, Accurate = 3 }`, computed in `MinimumError` and used by the user state and `Minuit2Minimizer`. `CovarianceStatus()` keeps returning `int`. *Risk: low, but the two mappings disagree today, so one must change.* RooFit's text for -1 needs a separate fix.

**4. HESSE must not erase failures.** Let `MnHesse(fcn, FunctionMinimum&, ...)` pass the correct status to `Add`. A convergence check needs the EDM goal, which `FunctionMinimum` does not store. Storing it (like Optim.jl, which keeps tolerance and achieved value side by side) would let `MnHesse` do what iminuit's `hesse.cpp` does by hand, and would allow a "converged loosely" status. *Risk: medium*: some fits that ROOT users see as valid would become invalid.

**5. Public construction and a snapshot format.** A constructor of `MnUserParameterState` that takes all fields, or a plain struct that converts both ways. It removes iminuit's `reinterpret_cast` and gives others a way to store results. FORTRAN had `SAVE`. *Risk: low.*

**6. A step log.** (`statusHistory` in RooFit, `CFROM`/`CSTATU` in FORTRAN.) Each step appends algorithm, termination and calls. This also answers "calls by phase". It fits in `FunctionMinimum`, next to `States()`. *Risk: low; benefit moderate.*

**7. A trace that can stop.** (Ceres, SciPy.) `MnTraceObject::operator()` returns `void`, and changing that would break overrides. A new virtual `bool StopRequested() const { return false; }` can be added. *Risk: low at source level; a new virtual breaks binary compatibility.*

**8. Validation with a reason.** (Ceres `IsValid(std::string*)`, NLopt exceptions.) Preconditions are mostly checked by `assert` (about 67 lines in `m2/src`). In release builds MINOS on an invalid minimum just runs (`MnMinos.cxx:108`). `MnStrategy::IsValid(std::string*)` is easy but catches little; the preconditions of `MnMinos` and `AddCovariance` matter more. *Risk: low if reported through `MnPrint` and an invalid result; exceptions would be a behaviour change.*

**Bigger idea.** Separate the two roles of `MnUserParameterState`: an editable *start* and a frozen *result*. `result.ToStart()` would be the only way to continue, and the one place that decides what is carried over (precision, covariance as approximate, call count). It can be added next to the existing class, but `MnApplication::State()` returns a mutable reference (`MnApplication.h:59`), so the old route must stay.

**Not worth copying:** NLopt's one object for everything, GSL's manual iteration loop, separate coordinate types throughout the code (correct in principle, but it would touch everything), and FORTRAN's automatic restarts in MINOS.

# Where Minuit2 is already as good or better

- **Immutable `MinimumState`.** MINOS cannot damage the minimum. FORTRAN had to save and restore by hand; GSL's workspace and lmfit's parameters are changed in place.
- **Uncertainties as consumers of a result.** `MnHesse`, `MnMinos` and `MnContours` take a minimum. Among these peers only Ceres' `Covariance` is comparable, and it has no profile likelihood.
- **Reasons for a bad covariance.** `MinimumError::Status` tells more than any peer here. The detail is lost in the layers above.
- **History of states** (`FunctionMinimum::States()`), with the full internal state, not just a summary.
- **Strategy passed by value.** A changed strategy does not leak, as it does in FORTRAN.
- **Print level is `thread_local`** (`MnPrint.cxx:81`).

One exception: `FunctionMinimum` looks like a value, but copies share data. After `auto b = a; b.SetErrorDef(9)`, `a.Up()` is 9 (**ran**). By reading, `Add` behaves the same way.

# Honest assessment

The kernel design is sound and needs no rethinking. The peers contribute mainly presentation: one status, a message, counts by phase. These are cheap and useful, but they would not have prevented the bugs in section 1.4. Those come from one class with two roles and setters that do not invalidate, and the best model for the repair is Minuit's own FORTRAN `MNRSET`.

# Not accessed or not verified

- No design paper by Winkler and James beyond the guide and slides was found.
- `TMinuit` was read, not run. Its resets match the FORTRAN at the places compared (`mnrset`, fix/release in `mnexcm`, `mnlims`).
- The RooFit text for covariance quality -1 and the 0/1 disagreement follow from the code; neither was run.
- Eigen's Levenberg-Marquardt and dlib were not examined.
- The proposals have not been prototyped.
