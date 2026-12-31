# When SIMPLEX says a quadratic fit is valid

SIMPLEX reports the spread of objective values across its vertices as EDM. Even on a smooth strictly convex quadratic, that spread can be small while the whole simplex is far from the minimum.

```python
from iminuit import Minuit

m = Minuit(lambda x, y: (x - 3) ** 2 + (y - 3) ** 2, x=0, y=0)
m.errors[:] = 0.0001
m.simplex()
print(m.valid, m.fval, m.fmin.edm, m.nfcn)
# True 17.995200320000002 0.0041996899999965365 7
```

With a fresh fit from the same start, a step of 0.5 gives a gap of 0.00588 in 23 FCN calls. Changing just `tol` from 0.1 to 0.001 gives a gap of 0.03261 in 47 calls. Repeating SIMPLEX from the first fit with its returned steps gives 0.02385 in 35 total calls. Applying one MIGRAD pass instead gives a gap below `1e-14` in 31 total calls. Direct MIGRAD from the original start takes 28 calls and gives a gap of about `6e-9`.

The improvement from larger steps and a tighter tolerance depends on the objective units. Multiply both the function and `errordef` by `2**-30` and the step-0.5, tolerance-0.001 fit returns valid in seven calls with a gap of 2 `errordef` units. The audited Minuit2 code floors the tolerance in absolute FCN units. In this example direct MIGRAD still passes the independent check. [C++ investigation](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/audit-2026-12-31/solvers/README.md#what-simplex-validity-measures)

## Paired replay

Each fit uses a quadratic with normalized coordinates `r[i] = (x[i] - center[i]) / width[i]`. The objective divided by `errordef` is the sum of the squared coordinates plus `2*rho*r[i]*r[i+1]` for each neighboring pair. The smallest eigenvalue of the quadratic form is at least `1 - 2*rho` for the tested nonnegative values of `rho`. The unique minimum is zero at the center. The scorer recomputes the gap from a separate sum-of-squares expression and checks it against the returned objective.

Each width panel has 24 paired starts in each of 1, 2, 3, 10, 20 and 100 dimensions. Widths are log-uniform over one or six decades and starting displacements are uniform from −3 to 3 widths. The seed sequence pairs the normalized displacements across both panels. Half the cases at each dimension above one use diagonal curvature and half use adjacent coupling of 0.45. Pass means the selected result is valid and its gap is at most 0.01 `errordef` units. “High” counts valid results whose gap exceeds one `errordef` unit.

These counts use iminuit 2.34.0 and NumPy 2.5.5 on macOS arm64 with a total budget of `200 + 40*n` callback evaluations per fit. Each panel contains 144 cases.

| Method | One decade valid | High | Pass | Six decades valid | High | Pass |
|---|---:|---:|---:|---:|---:|---:|
| SIMPLEX with step 0.0001 | 144 | 131 | 1 | 121 | 98 | 7 |
| Tighten tolerance to 0.001 | 106 | 58 | 24 | 93 | 58 | 20 |
| Increase step to 0.5 | 98 | 17 | 52 | 94 | 44 | 31 |
| Increase step and tighten tolerance | 74 | 0 | 71 | 80 | 15 | 59 |
| Use known widths and tighten tolerance | 81 | 0 | 77 | 81 | 0 | 77 |
| Probe for widths and tighten tolerance | 79 | 0 | 76 | 79 | 0 | 76 |
| Repeat SIMPLEX with returned steps | 144 | 98 | 25 | 121 | 87 | 17 |
| Repeat SIMPLEX with steps reset to 0.5 | 144 | 64 | 52 | 119 | 71 | 29 |
| SIMPLEX then numerical-gradient MIGRAD | 144 | 24 | 120 | 119 | 4 | 115 |
| SIMPLEX then analytical-gradient MIGRAD | 144 | 24 | 120 | 126 | 1 | 125 |
| Direct numerical-gradient MIGRAD, one attempt | 120 | 0 | 120 | 125 | 0 | 125 |
| Direct analytical-gradient MIGRAD, one attempt | 120 | 0 | 120 | 125 | 0 | 125 |
| Direct analytical-gradient MIGRAD, strategy 0 | 144 | 0 | 144 | 144 | 0 | 144 |
| Direct MIGRAD with Python's default retries | 120 | 0 | 120 | 125 | 0 | 125 |

- At 3 dimensions with six decades of width variation, a step of 0.5 and tighter tolerance pass 11/24 with a median of 81 FCN calls. Supplying known half-widths passes 24/24 at a median of 55. Estimating the steps from axis probes also passes 24/24 at a median of 62, including seven probe calls. At 10 dimensions only 3/24 pass with probed steps at either width range. With a larger budget, that rises to 7/24.
- At 20 dimensions and six decades, polishing with numerical-gradient MIGRAD loses five passes relative to direct MIGRAD, which passes all 24. Across the 24 attempts, the respective median costs are 742.5 and 492.5 FCN calls. Supplying the analytical gradient brings the two-stage policy to 24 passes at medians of 613.5 FCN and 5.5 gradient calls. Running MIGRAD from the original start with that gradient also passes all 24 at medians of 433 FCN and 5.5 gradient calls.
- At 100 dimensions and one decade, all 24 small-step simplex fits return valid with high gaps after a median of 105 FCN calls. Tightening tolerance with exact widths exhausts the budget in all 24. With strategy 0 and the analytical gradient, MIGRAD passes all 24 at medians of 414 FCN and 7 gradient calls. A verbose replay of case 1 reaches the same low objective before the strategy-1 call to `MnHesse` spends the rest of the budget. The success counts score minimization only. At 100 dimensions, 11 of the 48 strategy-0 fits across both width panels report accurate covariance.
- With `200 + 120*n` calls, direct numerical-gradient MIGRAD passes all 48 hundred-dimensional starts. Polishing passes all 24 in the one-decade panel and 13/24 in the six-decade panel, where SIMPLEX often consumes most of its first-stage allocation. Known-width and probe-width SIMPLEX with tight tolerance still interrupt all 48 fits at the shared cap.

## Steps, gradient checks and call accounting

`Minuit.errors` supplies starting scales here. The width control sets them to half the model widths. The probe policy estimates the normalized quadratic coefficient along each axis using the cost at the supplied start and at ±0.5 in the corresponding coordinate. It uses half the inverse square root as the new step. Each test quadratic has diagonal coefficient `1/width[i]**2`, so this works with or without the neighboring terms. A flat, negative or nonfinite estimate keeps the 0.5 step, and the policy uses 0.5 directly if the `2*n + 1` probes would leave no room for a solver call.

The ground truth determines the pass counts. A user can still detect trouble by finding a lower objective through perturbing the endpoint at a meaningful scale or rerunning a solver with better steps. For this quadratic family, the gradient provides an additional check that uses known curvature and does not require the center. If `g[i] = width[i] * grad[i] / errordef`, the gap in `errordef` units is at most `sum(g[i]**2) / (4*(1 - 2*rho))`. The bound follows from the eigenvalue lower bound above and requires a verified gradient and curvature bound. A small vertex spread or agreement across two runs alone provides no such bound.

One scalar objective call or one analytical gradient call costs one evaluation. Probe calls use the same budget. Finite-difference work is counted at the objective callback. An explicit two-stage method requests half the budget for its first SIMPLEX call, then requests the actual remainder for its second solver. Minuit's `ncall` is a soft FCN limit. In the 100-dimensional six-decade sample, the first SIMPLEX call in each two-stage method exceeds its request in 23 of 24 runs. A shared guard refuses any evaluation beyond the total cap. When the guard interrupts the current call, an earlier completed state can still be selected. Selection prefers a finite valid candidate and then the candidate with the lower returned FCN. The independent score is computed after selection.

Explicit MIGRAD stages pass `iterate=1, use_simplex=False`. `migrad-default` leaves Python's default retry policy enabled and uses the same callback guard. In iminuit 2.34.0 the wrapper can request the supplied `ncall` again for internal SIMPLEX and MIGRAD attempts. Its pass sets are identical to the single numerical-gradient pass in these samples. The log records callback counts, iminuit's counters, returned statuses, soft-budget overruns and hard interruptions.

## Replay on Linux

The same scripts and package versions ran on Linux x86-64 with Python 3.14.8 and on macOS arm64 with Python 3.14.10. All 17 tests passed on each. All runs respected the combined FCN and gradient cap, including setup calls. The pass decision differed on five of 4,032 main runs and three of 1,152 expanded runs. All eight differences were 100-dimensional examples with six decades of widths.

At 12,200 calls the 24 direct numerical MIGRAD fits in that panel passed on both platforms. Running SIMPLEX first and then MIGRAD gave 13 passes on macOS and 12 on Linux. At 4,200 calls the direct numerical fit passed only five and six respectively. Strategy 0 with analytical gradients passed all 24 location tests at this smaller budget on both machines. Check the errors separately before using those fits for inference.

## Reproduce

From the repository root, use this script or run the same file with Python in an environment containing the pinned packages. The first command prints counts and costs for every dimension and method and writes a JSONL row for each fit.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/simplex-controls
mkdir -p "$out"
uv run --python 3.14 fit-cases/simplex/simplex_trial.py --output "$out/main.jsonl"
uv run --python 3.14 fit-cases/simplex/simplex_trial.py \
    --work-per-coordinate 120 --dimensions 10 20 100 \
    --methods simplex step-tight units-tight probe-tight polish migrad migrad-grad migrad-grad-s0 \
    --output "$out/expanded.jsonl"
uv run --python 3.14 --with iminuit==2.34.0 --with numpy==2.5.5 \
    --with pytest==9.2.0 pytest -q -p no:cacheprovider fit-cases/simplex
```
