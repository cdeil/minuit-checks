# When rotating nonlinear fit coordinates helps

A rotation into known mean and contrast directions gives six out of six
accurate fits with accurate HESSE covariance when those directions also
separate the nonlinear response. The same rotation reaches the call limit in
three out of five fits when the nonlinear response is applied to the original
channels. The one-parameter case is common to both models.

## Two exact regression models

Let `x` be the original channel parameters, `Q` an orthonormal Helmert basis,
and `g(t) = t + 0.03 t³` applied elementwise. The first column of `Q` is the
normalized mean. Its other columns compare the first `k` channels to channel
`k + 1`. The two models predict response vectors in that basis.

| Model | Response `h(x)` | Structure |
|---|---|---|
| Modes | `g(Qᵀ x)` | The mean and each contrast have their own nonlinear response. Their directions are fixed. |
| Channels | `Qᵀ g(x)` | Each channel has its own nonlinear response. Different channel gains change the directions of weak curvature as `x` changes. |

The observations are `y = h(x*)` for a known parameter vector `x*`. Write
`r(x) = W (h(x) − y)`, with diagonal weights 1 on the mean and 0.02 on the
contrasts. Minuit minimizes `rᵀr` with `errordef = 1`. Weak contrast data
make the original channel parameters correlated. The square residual Jacobian
`J(x)` is invertible everywhere because `g′(t) > 0`, `Q` is orthonormal
and all weights are positive. Thus the unique stationary point satisfies
`r(x) = 0`, with unique answer `x*`. The exact local covariance is
`C* = J(x*)⁻¹ J(x*)⁻ᵀ`.

[The standalone fixture](replay.py) generates the truth with independent
uniform draws on `[-0.75, 0.75]` and adds independent uniform displacements
on `[-1, 1]` for the start. It uses PCG64 seed 12 for development and seed
317 for the held-out panel. Both models in a pair share the original
parameters and start. All observations are synthetic and exact.

## Coordinates and scoring

Each fit starts at `u = 0` with `x = x₀ + T u`. The four choices for `T`
are the identity (**physical**), inverse column norms of `J(x₀)` on a
diagonal (**diagonal**), `Q` (**rotate**), and `J(x₀)⁻¹` (**whiten**).
All nominal steps have Euclidean length 0.1 in the original coordinates.
The solver receives `Tᵀ ∇f(x)` where an analytical gradient is enabled.

One work unit is an actual scalar objective callback or gradient callback.
A gradient callback evaluates its own residual and Jacobian. Diagonal
scaling and whitening pay one extra unit for their analytical setup.
MIGRAD gets `100 + 12 n` units unless the expanded budget is selected.
The callback guard rejects the next call at the cap. A cap hit leaves no
completed Minuit result. Completed stages check the wrapper counters against
Minuit's. There is one pass with `tol = 1e-8` and strategy 0 in the main
trial. Explicit HESSE uses strategy 1 and a separate cap of `600 + 6 n²`.

The endpoint passes when MIGRAD reports valid, RSS is at most `1e-8`,
and every original parameter is within `0.001` of `x*`. The covariance
check additionally requires valid HESSE with an accurate, positive-definite,
unadjusted covariance. For the returned covariance `Cᵤ`, convert to physical
units with `C = T Cᵤ Tᵀ`. Require
`‖J(x*) C J(x*)ᵀ − I‖₂ ≤ 0.02`, which checks relative errors along all
linear combinations, including the well-measured mean. The replay also
compares the exact observed information `H(x̂)/2` at each endpoint to the
true information in the same relative operator norm.

## macOS arm64 results

Python 3.14.10, NumPy 2.5.5 and iminuit 2.34.0. Two replays yielded the
same 176 records. Each entry gives endpoint passes and joint endpoint
plus HESSE passes.

| Starts | Model | Physical | Diagonal | Rotate | Whiten |
|---|---|---|---|---|---|
| Main | Modes | 3/6, 2/6 | 3/6, 2/6 | 6/6, 6/6 | 6/6, 6/6 |
| Held out | Modes | 5/6, 2/6 | 5/6, 2/6 | 6/6, 6/6 | 6/6, 6/6 |
| Main | Channels | 5/5, 1/5 | 5/5, 1/5 | 2/5, 1/5 | 2/5, 0/5 |
| Held out | Channels | 5/5, 1/5 | 5/5, 1/5 | 4/5, 1/5 | 4/5, 0/5 |

- **Start with two parameters.** With contrast weight 0.001 in the modes
  model, physical MIGRAD uses 9 FCN and 3 gradient calls and reports valid.
  Its RSS is `2.21e-10` and the largest parameter error is 0.0100. Rotation
  uses 13 FCN and 3 gradient calls and reduces that error to `2.10e-6`.
  HESSE takes a further 22 FCN calls in rotated coordinates and has 1.21%
  relative covariance error.
- **Check the 100-channel reversal.** Physical coordinates use 720 FCN and
  29 gradient calls with 1.43% HESSE covariance error. Rotation exhausts
  the 1,300-unit cap. At 5,300 units it returns a passing endpoint in
  2,802 FCN and 75 gradient calls with 4.57% HESSE covariance error. Both
  HESSE runs report accurate. Their exact endpoint information differs
  from the truth by approximately 0.06% in each case.
- **Count HESSE separately.** At 100 parameters in the modes model,
  rotation uses 420 FCN and 6 gradient calls versus 429 and 10
  in physical coordinates. The corresponding HESSE calls are 6,143
  and 5,951. The covariance errors are 0.015% and 1.05%, respectively.

In the numerical-gradient panel, rotation passes both modes fits at
3 and 20 parameters, and physical coordinates pass neither. At 10
parameters with equal weights, every method passes both checks in both
models, with the fewest calls in physical coordinates. MIGRAD strategy 1
can perform covariance work itself. Under the same budget at 100 parameters
it returns in 428 work units for the modes rotation, while the whitened
variant and physical baseline reach the cap. The covariance can be sensitive
to finite-difference probes even when the solution is accurately located.
The counts describe these deterministic cases and solver settings.

## Independent Linux run

On Linux x86-64 all 176 endpoint pass flags and all 176 covariance pass flags
match the macOS run. The two platforms generated physical starts differing
by at most `2.23e−16` and truths by at most `1.12e−16`. Each method within a
platform sees the same start. With the larger 100-channel budget, the Linux
run in physical coordinates also uses 720 FCN and 29 gradient calls. The
rotation uses 2,806 FCN and 76 gradient calls, with HESSE operator error
4.58%. These counts measure the cost of the search. The replay lists HESSE
calls separately.

## Replay

From the repository root, with `uv` and Python 3.14 available.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/coordinates
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
uv venv --python 3.14 "$out/env"
uv pip install --python "$out/env/bin/python" numpy==2.5.5 iminuit==2.34.0
PYTHONDONTWRITEBYTECODE=1 "$out/env/bin/python" fit-cases/coordinates/replay.py --output "$out/results.jsonl"
```

Add `--panel main --dimensions 2 --methods physical rotate` for four
small fits, or `--panel sensitivity --dimensions 2` for the smallest
near-singular pair. The JSON Lines include starts, endpoints, stage counts,
flags, numerical errors and software versions. The replay checks the
analytical reference, derivatives and callback accounting with assertions.
