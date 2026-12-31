# Small fits that are easy to get wrong

**Added 31 December:** [122 fits with 1 to 100 parameters](dimensions/README.md) with reference covariances and MINOS intervals, and the protocol for a [second blinded trial](diagnosis-2/TRIAL.md).
Use this collection to compare changes to Minuit2, wrappers and advice about recovering a fit. The unit of work is a model or gradient evaluation. A method has to return a valid result **and** reach an independent target. A locally valid fit in the wrong basin is a miss. The suite does not measure elapsed time or certify confidence intervals.

[Explore 449 fits](https://christophdeil.com/minuit-checks/fit-cases/) · [Measured results](results.md) · [Per-case counts](results.csv) · [Julia and Python on the same starts](restarts.md) · [Problem definitions](cases.py) · [Scoring rules](run.py)

The [extended trial](generalization/README.md) adds [141 standard nonlinear problems](classic/README.md) and [69 fits with limits](bounded/README.md). Compare 15 ways to drive each fit at three shared call budgets. On one platform 128 otherwise successful fits ended just outside their domain. The [controlled replay](generalization/README.md#which-limits-fail) isolates the effect of the newer Minuit2 transformations.

The [policy experiment](experiments/README.md) pairs 150 cases with [89 independent examples](holdout/README.md) at three budgets. On a sinusoid, a successful least-squares warm start puts MIGRAD in the wrong basin. The analysis reports the originally successful fits lost by each policy.

For least squares, the [comparison across six solver settings](../ports/residuals/README.md) reuses both NIST starts and separately checks fitted parameters, covariance errors and a subset of MINOS intervals. The [Julia and Python comparison](../ports/cost-fits/README.md) checks model normalization and counts native model, FCN and gradient calls.

[Fitting fewer parameters with variable projection](projection/README.md) compares a direct fit, a better linear starting point and a fresh linear solve at each step. With a 300-unit budget it improves six NIST problems from three to seven passing starts out of twelve. Try MGH17 and Gauss3 together. The former shows how to rescue a fit. The latter shows how projection can strand a valid fit in the wrong basin.

[Uncertainty after projection](uncertainty/README.md) follows two small decay fits through HESSE and MINOS. With just two observations, fixing the amplitude gives a retention error of 0.100. Profiling it gives 0.127. The examples compare the full and reduced fits with independent equations for the covariance and endpoints.

[Checking an analytic gradient](gradients/README.md) uses at most eight objective calls and one gradient call, even for 100 parameters. A two-parameter example gives a valid fit with EDM zero when the gradient is identically zero. The controls include active bounds, a missing normalization, fixed parameters and cancellation.

[HESSE at the exact minimum](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/audit-2026-12-31/hesse-pairs/README.md) needs just one parameter. Changing the input step or adding a constant moves the reported error from 1 to 0.707107 or 0.0099995. All three covariance estimates carry the accurate flag. The controls include a three-bin likelihood and rounded costs.

[Two one-dimensional costs](../checks/rounding/README.md) round to identical values everywhere. The true endpoints coincide, yet no common signed error is within 3% of both. [Move a probe across the minima](https://christophdeil.com/minuit-checks/fit-cases/rounding.html).

[Six counts and two double wells](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/finite-inputs/README.md) catch nonfinite calls in MINOS, missed lower minima and the failure of an automatic refit. The [Python script](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/finite-inputs/small.py) has no data files.

[Fifteen binomial trials](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/scaled-path/shapes/README.md) produce a valid MINOS displacement off by 3.73%. Run [the three-parameter example](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/scaled-path/shapes/binomial.py) with NumPy and iminuit. A grid of 2,172 small fits and 144 further simulated fits compares three ways of recovering intervals.

[Changing coordinates](coordinates/README.md) compares 1, 2, 3, 10, 20 and 100 parameter fits. A known rotation recovers accurate estimates and covariance on one family, then exhausts the same call budget on three members of a closely related family.

[When SIMPLEX says a quadratic fit is valid](simplex/README.md) starts with a two-parameter example where the solver reports success almost 18 error-definition units above the minimum. The replay compares 14 ways of setting scales and following up with MIGRAD through 100 dimensions. It charges preliminary probes to the same budget.

[Diagnosing a valid fit](diagnosis/README.md) starts with twelve small workflows that all report success. Seven answer the wrong statistical question or supply a faulty derivative. A [paired trial](https://github.com/cdeil/minuit-checks/blob/8275e11/fit-cases/diagnosis/TRIAL.md) scores twenty-four independent answers for diagnosis, uncertainty, calls and changes to sound workflows.

## Start small

From this directory, the following commands run two fits with and without restarts, then compare local methods on the two published starts of one nonlinear regression. All numerical data needed for these runs are included.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-cases
mkdir -p "$out"
uv run --python 3.14 run.py --cases well blocked_well --policies once starts --output "$out/wells.jsonl"
uv run --python 3.14 run.py --cases 'nist/MGH17/*' --policies once tight ls-seed --output "$out/regression.jsonl"
```

Each JSON line records every start, solver status, endpoint and actual call count, the selected attempt, the reference, the independent score and any intercepted warnings. Prefer `--output` to shell redirection because native diagnostics can go to standard output. Change the budget with `--budget`. Change problem instances with `--seeds` and restart locations with `--seed`.

For a different recovery rule, write a short policy using the [blind evaluation interface](../skills/evaluation/policy.md). The [driver](drive.py) supplies the same solvers and enforces the budget. The [first six policies](../skills/evaluation/results.md) were frozen before their authors saw the cases. Only a Minuit result can pass that trial.

## What to try first

On macOS arm64 with iminuit 2.34.0 and 10,000 calls available per case, one MIGRAD pass returned 101 valid fits in 110 attempts. **62 reached the target**. Many of the remaining 39 are valid local or lower-accuracy solutions. The NIST criterion is deliberately strict.

| Intervention | Observed result | Implication |
|---|---|---|
| Allow the ordinary Python retry sequence | 63 passes, one gain | A cheap baseline for the next experiment. |
| Retry only after an invalid first pass, using a residual solver if available | 67 passes, five gains, no losses | Keeps the successful first passes. Cannot detect a wrong valid solution. |
| Run SIMPLEX first | Ten gains and ten losses. Median 1.53 times the calls on common passes | Inspect a failed start before applying this to every fit. |
| Try four more stratified starts | 72 passes. Median 5.41 times the calls on common passes | Helps with some basins. Keep a total budget and vary the random seed. |
| Tighten MIGRAD's stopping test | 22 gains, five losses | The five losses involve a very wide limit, rounding, an offset, a float32 likelihood and a boundary problem. Tighter stopping can demand more precision than the objective has. |
| Fit a residual vector first, then initialize MIGRAD at that point | 83 of 87 eligible fits passed, including 52 of 54 NIST starts | Check the least-squares structure. The residual solver alone passed 83 here, with fewer calls. An additional Minuit fit can be useful for subsequent error analysis. |
| Supply the exact gradient on the 80 new generated cases | 77 passes versus 60 with numerical derivatives, no losses. Median 0.70 times the calls on common passes | Check derivatives before adding recovery logic. Count actual model invocations too if a derivative is expensive. |

The rerun budgets and seeds are specified in [replay.sh](replay.sh). On Linux x86-64, a single MIGRAD pass, default retries and the residual warm start gave the same pass sets. Some other methods changed outcomes. The macOS run with iminuit `27c13b6c` built against ROOT `5a24534344` changed no pass sets in this sample. This compares the minimization stage. MINOS and contour checks are separate.

The points below are useful for testing selection rules.

- `well` has an attractive local minimum. Its fixed third coordinate makes a start that changes every parameter invalid. `blocked_well` changes the lower bound so the alternative solution is infeasible.
- `rounded` has a whole interval of indistinguishable objective values. An objective-only score can declare success at a wrong parameter. `offset` also checks the coordinate.
- In `zero-amplitude`, the rate disappears on the boundary. In `redundant`, only a sum is determined. A good objective does not demonstrate identifiability.
- No tested policy reached the strict target for `nist/Bennett5/1`, `nist/MGH17/1`, `minpack/freudenstein-roth` or `coupled_rastrigin` in the main run. These are useful challenges, with no promise that an arbitrary solver should pass them all.

## Small C++ regressions

[Coupled convex fits](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/audit-2026-12-31/mutations/synthetic.cxx) have a known minimum and 1, 2, 5, 12, 30 or 100 parameters. Each coordinate has a different scale. The [48 reference results](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/audit-2026-12-31/mutations/fits.tsv) include four starts with both analytical and numerical derivatives. To see why the objective check matters, compare `n30_s2_numeric` to the [deliberately perturbed gradient](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/mutations). Both runs reported a valid minimum. The perturbed build used 4,028 calls instead of 682 and missed the minimum by 160 objective units.

[Two competing nuisance minima](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/curvature/README.md#a-short-counterexample) give an exact interval of [−2, 2] with two parameters and no input data. A local fit can give the wrong lower end even in double precision. For a convex control, try the [three-parameter calibration example](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/smooth/README.md).

[HESSE after SIMPLEX](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/hesse-missing-gradient) starts at the known solution of a one-parameter quadratic. A constant offset makes the covariance calculation fail. A second family combines two smooth scales to check for a plausible but inaccurate recovery. The tests score errors and actual evaluations separately from the location of the minimum.

## Cases and targets

| Family | Main cases | Reference |
|---|---:|---|
| Small objectives, basins and likelihoods | 19 | Closed-form minima, polynomial stationary points, a known zero residual or the constrained maximum likelihood estimate. |
| Standard MINPACK problems | 17 | Five small problems plus almost-linear, tridiagonal and variably dimensioned problems at 3, 10, 20 and 100 coordinates. Each has a zero residual. |
| Generated families | 20 | Four objectives in 2, 3, 10, 20 and 100 dimensions. A rotated quadratic has Hessian condition number one million. A change of units spans eight powers of ten. A chained curved valley has an exact zero. A count model includes an empty bin and a constrained solution. |
| NIST StRD | 54 | All 27 nonlinear least-squares problems, both published starts, published residual sum of squares. |

The main problem seed is 42. The held-out group consists of the same four generators with seeds 7, 17, 73 and 123. Cases are selected examples. Counts are descriptive and depend on chosen starts, tolerances, solver versions and budgets.

The default target tolerance is an absolute `1e-4` in objective units. The small likelihoods, scaled and rounded cases specify their own values in [cases.py](cases.py). For NIST the criterion is `abs(RSS - certified_RSS) <= max(1e-20, 1e-5 * certified_RSS)`. This threshold was chosen for this comparison. RSS avoids penalizing equivalent permutations of model components. Only cases with an explicit coordinate tolerance also require a parameter match. The `identifiable` flag marks known degeneracies, including a singular local information matrix. It is advisory.

[The NIST data source](https://www.itl.nist.gov/div898/strd/nls/nls_main.shtml) supplies the observations and reference values. The [43,113-byte numerical fixture](nist.json) includes the byte length and SHA-256 of each original ASCII file. See [NIST copyright and disclaimer information](https://www.nist.gov/copyrights-disclaimers). The parser retains numbers, excluding narrative text. [nist.py](nist.py) checks residuals at the printed certified solutions and verifies both starts. Its optional restore command checks every original against the recorded digest and fixture. The MINPACK objectives are short mathematical expressions written here from the [nonlinear equations](https://www.netlib.org/minpack/ex/file15) and [least-squares](https://www.netlib.org/minpack/ex/file17) test drivers.

## Policies and accounting

- `once` runs `m.migrad(iterate=1, use_simplex=False)`. `default` runs `m.migrad()`. `tight` changes the single-pass tolerance to `1e-8`. `gradient` and `tight-gradient` pass an analytical gradient when supplied.
- `simplex-only` stops after SIMPLEX. `simplex` follows it with one MIGRAD pass. `starts` keeps the supplied start and tries four more with one pass each. It stratifies each free coordinate independently over its limits or a scale based on its start and step.
- `least-squares` uses SciPy's residual solver and scores twice its cost. `lbfgsb` minimizes the scalar function. Both work in the free coordinates. `ls-seed` warm-starts a new Minuit fit from the residual solver. A seed alone never passes this policy.
- `repair` first tries `once`. On an invalid result it tries `ls-seed` where available, otherwise `simplex`. Across attempts the selector prefers finite valid results, then the lower objective. It never consults the answer key.

One FCN call is a scalar objective or full residual-vector evaluation. Separate analytical gradient calls also use the budget. Finite-difference probes are counted at the callback, including evaluations omitted from SciPy's native counter. A shared guard refuses further evaluations at the cap, even mid-attempt. An earlier completed fit may still win. The independent re-evaluation after selection costs one more call per feasible returned point, recorded separately. No checks, errors, or uncertainty estimates are silently added to the scoring call count. `outside` counts nonfinite inputs, changed fixed values or points beyond declared limits. `nonfinite` counts nonfinite outputs. These diagnostic counts can be nonzero during exploration, including on unconstrained NIST starts. A selected point must be finite and feasible to pass.

## Replay and extend

Python 3.14.10 on macOS and 3.14.8 on Linux were used with NumPy 2.5.5, SciPy 1.18.1 and iminuit 2.34.0. Use a separate environment for each implementation. No ROOT installation, Julia installation, browser build or astronomy data is needed for the main suite.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-cases
uv venv --python 3.14 "$out/env"
. "$out/env/bin/activate"
uv pip install iminuit==2.34.0 numpy==2.5.5 scipy==1.18.1 pytest==9.2.0
python nist.py
bash replay.sh "$out"
# Optional source verification and restoration
python nist.py --restore "$out/nist"
```

For the cross-platform table, copy the second machine's `main.jsonl` to a separate directory. Produce the comparison file by running `run.py --output "$out/upstream.jsonl"` in the ROOT master trial environment with the unmodified Python package from `27c13b6c` and the same NumPy and SciPy versions. Then run

```sh
python summarize.py "$out" --linux "$out/linux" --upstream "$out/upstream.jsonl" --csv "$out/results.csv" > "$out/results.md"
```

To add a case, prefer a short expression or a seeded generator in [cases.py](cases.py). Specify the start, steps, bounds, fixed values, error definition, precision, target and tolerance. Show how to independently check the optimum. Add a test proving the objective and any derivative or residual representation agree. Retain the smallest example that reproduces the problem, including a control where the proposed remedy should do nothing. Keep large logs and trajectories in scratch.
