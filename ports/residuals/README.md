# Residual-based fitting on the 27 NIST regressions

On macOS arm64, SciPy TRF reached the independent RSS target from all 54 published starts with
both numerical and analytic Jacobians. Rust `MnLeastSquares` reached it from
53 starts using residuals alone. ROOT FUMILI reached it from 44 and used fewer
residual evaluations on the 35 starts that all methods passed. Single-pass
iminuit MIGRAD reached it from 38 with either derivative mode.

## Reproduce

Run from the repository root on macOS arm64 or Linux x86-64 with a Python environment containing
NumPy, SciPy, and iminuit. The two source clones only need to contain the pinned
Git objects. Override the clone paths with `MINUIT2_RS_REPO` and `ROOT_REPO`.
Each can also point to a tar file from `git archive` of the pinned revision.
For ROOT include `LGPL2_1.txt LICENSE core/foundation math/mathcore math/minuit2`.
Use a fresh output directory for each change of revision.

```sh
export PYTHON=/path/to/python
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/residuals-1231
ports/residuals/replay.sh "$out"
```

The primary measurement used macOS 27.3.1 arm64, Python 3.14.10, NumPy 2.5.5,
SciPy 1.18.1, iminuit 2.34.0, Rust and Cargo 1.101.0, Apple Clang 21.0.0, and CMake
4.5.2. The native builds use minuit2-rs 0.8.1 at
`a9a64ab3376a0824dce159162dd6049f1d74530f` and standalone ROOT Minuit2 6.43.1
at `5a24534344ecfc010308504c07caa97495aa58d6`. [Rust source](https://github.com/machine-made/minuit2-rs/tree/a9a64ab3376a0824dce159162dd6049f1d74530f) · [ROOT source](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6)

The replay archives both revisions into the output directory, builds with
three compile jobs, runs the checks, and executes the comparison and profile
probe twice with single-threaded numerical libraries. It checks that both
JSONL outputs and the summaries match byte for byte. The recorded replay
matched. The four JSONL files contain the 324 fits and 16 profile attempts
per run. [Data and models](../../fit-cases/nist.py) · [Corpus scoring](../../fit-cases/cases.py)

## Fit results and work

Each method receives the same unweighted residuals and published start.
MINUIT methods use the corpus's initial steps, strategy 1, `UP=1`, and
`tol=1e-5`. MIGRAD runs once with Simplex retries disabled. The Rust path
includes its numerical Jacobian, curvature checks, and any internal MIGRAD
fallbacks. FUMILI uses its default trust region with the shared analytic
Jacobian and uses `2 Jᵀr` and `2 JᵀJ` in its fit callback. SciPy uses
unbounded TRF with linear loss, `x_scale=1`, and `ftol=xtol=gtol=1e-10`.
Those tolerance settings express different stopping rules. The scores use a
fresh evaluation at the returned point and require both the solver's valid
status and the corpus RSS tolerance `max(1e-20, 1e-5 * NIST_RSS)`.

| Method | Valid | RSS target | Both | Within 100 calls | Within 500 | Within 2,000 | Within 10,000 | Paired median residual / Jacobian calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rust MnLeastSquares | 53 | 53 | 53 | 21 | 48 | 52 | 53 | 87 / 0 |
| ROOT FUMILI, analytic | 50 | 44 | 44 | 40 | 44 | 44 | 44 | 23 / 7 |
| iminuit MIGRAD, numerical | 53 | 39 | 38 | 10 | 34 | 38 | 38 | 139 / 0 |
| iminuit MIGRAD, analytic | 54 | 38 | 38 | 16 | 35 | 38 | 38 | 92 / 11 |
| SciPy TRF, numerical | 54 | 54 | 54 | 34 | 44 | 53 | 54 | 38 / 0 |
| SciPy TRF, analytic | 54 | 54 | 54 | 44 | 52 | 54 | 54 | 8 / 7 |

Callback counters measure calls for a whole residual vector and a whole analytic
Jacobian matrix. A numerical Jacobian uses residual calls. Analytic MIGRAD also
evaluates a residual vector to form each gradient. The paired medians use the 35
starts that all six methods passed. The budget columns count completed successes
whose actual residual-plus-Jacobian total fits within the threshold. The totals
give both callback types equal weight. Actual computational cost depends on the
model and Jacobian implementation.

Each native API receives 10,000 as its call-limit argument. SciPy's `nfev`
excludes its finite-difference probes, Rust's limit applies per stage, and
FUMILI's `NFcn` misses residual work inside the combined evaluation. On
MGH10/1, Rust uses 13,148 residual calls and marks the result unproven.
FUMILI reports a call limit of 10,000 on Rat43/1 after 12,445 residual and
2,445 Jacobian calls. The budget columns use those actual totals at the final
return. Measuring the first successful iterate would require an iteration trace.

MGH10/1 is the only Rust miss. The certified RSS is 87.9459. The Rust endpoint
has RSS about 1.47 million, and both MIGRAD variants mark endpoints valid
with RSS above 200 million. Numerical and analytic TRF reach the target in,
respectively, 842 residual calls and 239 residual plus 200 Jacobian calls.
On MGH10/2 numerical MIGRAD reaches the RSS target while reporting an invalid
minimum. All starts use the published parameter scales, so these results
describe the stated solver settings and starts.

### Replaying on Linux

With the same native source pins, Linux x86-64 used GCC 16.2, CMake 4.5.1,
Python 3.14.8 and the same Rust and Python package versions. The two Linux
runs also produced byte-identical fits, profile tables and summaries.
Of all 324 paired results only one changed the combined status and RSS
decision between platforms. On MGH10/2 numerical MIGRAD reached the reference
RSS on both machines. It also reported valid on Linux. That made 36 shared
passes on Linux, so the two sets of paired medians cover slightly different
samples.

| Linux method | Valid | RSS target | Both | Within 100 calls | Within 500 | Within 2,000 | Within 10,000 | Paired median residual / Jacobian calls |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rust MnLeastSquares | 53 | 53 | 53 | 21 | 48 | 53 | 53 | 87 / 0 |
| ROOT FUMILI | 50 | 44 | 44 | 40 | 44 | 44 | 44 | 23 / 7 |
| iminuit MIGRAD, numerical | 53 | 39 | 39 | 10 | 34 | 38 | 39 | 140.5 / 0 |
| iminuit MIGRAD, analytic | 52 | 38 | 38 | 16 | 35 | 38 | 38 | 95.5 / 11 |
| SciPy TRF, numerical | 54 | 54 | 54 | 34 | 44 | 53 | 54 | 41.5 / 0 |
| SciPy TRF, analytic | 54 | 54 | 54 | 44 | 52 | 54 | 54 | 8 / 7 |

On Linux the first MGH10 start took Rust 15,612 residual calls. Both
MIGRAD modes missed the target again and reported invalid. Rat43/1 used
12,408 residuals and 2,408 Jacobians in FUMILI. The 15 completed native
MINOS intervals had the same maximum independent discrepancy to four
significant digits. Detailed error and callback comparisons below use macOS.

## Parameter and error accuracy

Compare the maximum coordinate difference within each passed fit, measured
in published NIST standard deviations. Its median ranges from `2.30e-7`
for analytic TRF to `2.09e-5` for numerical MIGRAD. On Lanczos1 the NIST RSS
is about `1.43e-25` and the RSS tolerance uses the absolute floor. Both TRF
and Rust meet that target with all coordinates within 0.23 published standard
deviations. On the first Lanczos1 start the two TRF fits' RSS values are
roughly 41% and 46% above the certified value. Rust's is 0.56% above it.

For the errors, the same analytic Jacobian gives independent Gauss–Newton
standard deviations at each returned point. We use a column-scaled SVD of
`J` and multiply by `sqrt(RSS/(n-p))` to match the NIST residual-variance
convention. The tests verify the derivatives with finite differences at all
starts and certified parameter vectors and verify this error calculation
at the certified vectors. The same variance factor scales the native
MINUIT errors from `UP=1`.

| Method | Independent GN error, median / worst | Native error, median / worst |
|---|---:|---:|
| Rust MnLeastSquares | 0.0000066% / 0.278% | 0.0000096% / 0.278% |
| ROOT FUMILI, analytic | 0.000026% / 0.197% | 0.000095% / 99.7% |
| iminuit MIGRAD, numerical | 0.000062% / 0.034% | 1.45% / 30.8% |
| iminuit MIGRAD, analytic | 0.000064% / 0.029% | 1.66% / 98.9% |
| SciPy TRF, numerical | 0.000012% / 18.9% | — |
| SciPy TRF, analytic | 0.0000012% / 20.7% | — |

Each cell summarizes the largest relative error across coordinates in
each passed fit. The SciPy independent-error outliers are Lanczos1/1,
where the residual-variance factor is especially sensitive to the achieved
RSS. For FUMILI, Lanczos3/2 has a forced positive-definite covariance and a
native error about 99.7% away from the NIST value despite a passing RSS.
The comparison measures agreement with NIST's linearized errors. Native
covariances can also reflect the observed Hessian or metric updates. SciPy
TRF exposes a Jacobian at the fit and leaves covariance estimation to the caller.

## Profile check

Run native MINOS on DanWood's second parameter and Rat43's fourth parameter,
from both starts. After the fit set the raw-RSS increment to
`NIST_RSS/(n-p)`. Check the reported endpoints by independently minimizing
over nuisance parameters with analytic TRF, seeded at the certified solution,
and use Brent root finding to compute reference crossings. Error magnitudes
here are local profile results for the same fixed variance increment.

| Case and parameter | Independent crossing pair | Native results | MINOS callback work |
|---|---|---|---|
| DanWood, b2 | 3.808973684 / 3.912023069 | 8 of 8 complete | 24 residuals per numerical profile, 21 residuals and 3 Jacobians per analytic MIGRAD profile |
| Rat43, b4 | 0.671080050 / 2.127985193 | 7 of 8 complete | Rust and FUMILI 197 residuals, numerical MIGRAD 195, analytic MIGRAD 119–120 residuals and 15 Jacobians |

All 30 returned endpoints reproduce the requested normalized RSS rise
to within `5.48e-5` in the independent refits. The Rat43/1 FUMILI fit stopped
at its call limit before MINOS. These checks cover two unconstrained
parameters in the basin of the certified solution.

A residual-vector interface and a shared Jacobian are enough to compare the
search and then check the covariance against a separately defined statistical
target. The experiment also shows why to retain the raw fit status, objective
check, covariance status, and both callback counts when comparing engines.
