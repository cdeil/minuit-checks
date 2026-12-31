# Variable projection in least squares

Eliminating linear coefficients helped most at a tight budget. With 300 work units, more NIST starts reached the target on both sets of generated starts. With 1,500 units, projection still used less work on common passes, but it also lost five direct-fit passes on each set.

## Paired fits

Write the model as `A(z) a`, where the columns of `A` depend on the nonlinear parameters `z`, and the coefficients `a` enter linearly. Variable projection minimizes the residual sum of squares (RSS) over `a` at each `z`, then gives that minimum to MIGRAD. With the same feasible domain and an exact inner solution, the full and projected problems have the same global minimum RSS.

[The replay](replay.py) uses six [existing NIST fixtures](../nist.json) with different linear blocks and nonlinear dimensions.

| Fit | Linear coefficients | Nonlinear parameters |
|---|---|---|
| Misra1a | One amplitude | One rate |
| Gauss1 and Gauss3 | Three amplitudes | A rate, two centers and two widths |
| MGH17 | An offset and two amplitudes | Two rates |
| Lanczos3 | Three amplitudes | Three rates |
| ENSO | An offset and six Fourier coefficients | Two periods, with a third period fixed in the model |

- **Direct** fits the original coordinates and starts at the supplied point.
- **Conditioned** fits the same coordinates after solving once for `a` at the supplied `z`. It keeps the original parameter steps. This isolates the benefit of a better initial linear block.
- **Projected** fits only `z` and solves for `a` at every evaluation. Its initial nonlinear point and steps match the other two fits.

All three runs use one MIGRAD pass, strategy 1, numerical derivatives and `tol=1e-8`. The two published starts for each fit are followed by separately scored draws. Each seed produces four draws per published start, multiplying each coordinate independently by a log-uniform factor between 0.5 and 2. Draws use the supplied starts alone. The extra seed changes the starts for the same observations.

Success requires a complete Minuit result marked valid, a finite and feasible reconstructed endpoint, and an independent RSS within `max(1e-20, 1e-5 * certified_RSS)` of the NIST value. That score accepts equivalent component permutations. The independent re-evaluation uses the [original fixture model](../nist.py), and the certified value enters only the score.

## Work and results

One work unit is one design matrix evaluation. The default charges one additional unit per linear solve, including the conditioned start and projected endpoint reconstruction. Numerical derivative probes count as FCN and design evaluations. Analytical gradient calls are zero here. The budget guard can stop a call before doing any work. The native call limit is also set to the budget. The independent endpoint score is recorded as one additional model evaluation outside the fit budget. The solve charge is an accounting choice. An SVD-based solve can take more time than forming the design matrix.

Measured on macOS arm64 with Python 3.14.10, NumPy 2.5.5 and iminuit 2.34.0. Gains and losses compare the projected fit with each baseline on the same starts. Work ratios are paired medians over common passes.

| Starts | Budget | Direct | Conditioned | Projected | Gains / losses vs direct | Gains / losses vs conditioned | Work ratio vs direct / conditioned |
|---|---:|---:|---:|---:|---:|---:|---:|
| Published | 300 | 3/12 | 3/12 | 7/12 | 4 / 0 | 4 / 0 | 0.74 / 0.89 |
| Seed 401 | 300 | 5/48 | 6/48 | 15/48 | 10 / 0 | 9 / 0 | 0.34 / 0.31 |
| Seed 977 | 300 | 7/48 | 7/48 | 16/48 | 10 / 1 | 10 / 1 | 0.23 / 0.25 |
| Published | 1,500 | 9/12 | 9/12 | 10/12 | 1 / 0 | 1 / 0 | 0.56 / 0.53 |
| Seed 401 | 1,500 | 23/48 | 21/48 | 24/48 | 6 / 5 | 5 / 2 | 0.34 / 0.29 |
| Seed 977 | 1,500 | 21/48 | 19/48 | 24/48 | 8 / 5 | 6 / 1 | 0.27 / 0.24 |

At 1,500 units on macOS for seed 401, the median projected run used 141 FCN calls, 142 design evaluations and 142 linear solves across all 48 starts. The corresponding medians were 472, 472 and 0 for direct fits, and 533.5, 534.5 and 1 for conditioned fits.

On Linux x86-64 with the same package versions, the published pass counts and all 300-unit pass counts agreed. At 1,500 units on seed 401 the three methods passed 22, 21 and 25 of the 48 starts. Projection gained eight and lost five against the direct fit. The median work ratio was 0.34. Seed 977 gave 21, 19 and 24, with eight gains, five losses and a ratio of 0.27. On each system and for both seeds the individual pass sets at 1,500 and 10,000 matched. The MGH17 gain and Gauss3 loss below repeated, with 167 projected FCN evaluations on Linux for MGH17 and 470 for Gauss3. Running only the four diagnostic models reproduced the respective full-run records on both machines.

With design evaluations alone charged to the 300-unit budget, projection reached 10/12 published and 22/48 seed-401 targets. Charging two units per solve gave 5/12 and 15/48, including two published losses to direct. At `tol=0.1` with 1,500 units and the default solve charge, direct and projected both passed 6/12 published starts. On seed 401 they passed 15/48 and 17/48, with seven gains, five losses and a median work ratio of 0.79. The default tolerance weakens the cost result in this trial.

## Diagnose the endpoint

- **MGH17, published start 1.** With 1,500 units, direct and conditioned fits both report valid minima with RSS 0.047643 and 1.02286. The projected fit reaches 0.00005464895, the certified target within tolerance. It uses 157 FCN calls, 158 design evaluations and 158 linear solves, counting the endpoint reconstruction. The direct fit uses 477 FCN calls. The projected path passes through six rank-deficient inner solves.
- **Gauss3, seed 401, start 2.4.** Direct and conditioned fits reach RSS 1,244.484636. Projection reports a valid minimum with RSS 10,164.167153 and EDM about `5e-10`. Solving the amplitudes exactly changes the path through the nonlinear basins. The fit spends 942 work units in the wrong basin.
- **Bounded wave.** Fit a unit-norm sampled cosine at unknown frequency with amplitude in `[0, 1.5]`. The data are twice the unit-norm column at frequency 2.7. By the reverse triangle inequality the best feasible RSS is 0.25, reached at amplitude 1.5. The inner solve clips the one optimal coefficient to its bound. An unconstrained solve gives amplitude 2 and changes the feasible minimum to RSS zero. Starting at frequency 4.2, all three methods instead reach a valid local minimum near frequency 3.90 with RSS 3.93518.
- **Zero wave.** With zero data the full objective is amplitude squared at every frequency. The inner design has rank one. Projection returns RSS zero with invalid Minuit status at both starts, while direct runs report valid minima at tiny positive amplitudes. The frequency remains unidentified in either representation.

For regular unconstrained least squares the inner solver uses `lstsq` with its standard numerical rank threshold. A dropped singular direction can change the shape of the profile. A finite RSS, or a full-rank inner matrix, gives limited information about the nonlinear parameters. If several linear coefficients have bounds, use a constrained least-squares solve for the whole block. Clipping each coefficient independently generally changes the objective when columns are correlated.

At a regular interior solution the profile Hessian is the Schur complement of the linear block of the full Hessian. The covariance from the projected optimizer covers the nonlinear coordinates. Full covariance requires the linear block and its cross terms, or a separate full-fit uncertainty calculation. At rank loss or a change of active constraints, check the profile directly before interpreting a quadratic error. For example, the bounds reported by projected MIGRAD refer to the nonlinear parameters it sees. The reconstructed amplitude in the bounded example still reaches its upper limit.

## Replay

From the repository root, create a small environment and write the per-start records to scratch.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/projection
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
uv venv --python 3.14 "$out/env"
uv pip install --python "$out/env/bin/python" iminuit==2.34.0 numpy==2.5.5 pytest==9.2.0
PYTHONDONTWRITEBYTECODE=1 "$out/env/bin/python" -m pytest -q -p no:cacheprovider fit-cases/projection
PYTHONDONTWRITEBYTECODE=1 "$out/env/bin/python" fit-cases/projection/replay.py --output "$out/main.jsonl"
PYTHONDONTWRITEBYTECODE=1 "$out/env/bin/python" fit-cases/projection/replay.py --output "$out/seed-977.jsonl" --seed 977
```

Use `--budgets 1500 --cases MGH17 Gauss3 bounded-wave zero-wave` for the diagnostic examples. The replay consumes the same random draws when filtering cases, so the example starts match the full run. Use `--solve-weight 0`, `--solve-weight 2` or `--tol 0.1` for the sensitivity checks. Each JSON record includes the original and actual Minuit starts, status, endpoint, reference score and native and measured evaluation counts.
