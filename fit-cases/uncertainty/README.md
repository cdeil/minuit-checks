# Uncertainty after variable projection

Fit a decay `y[j] = a q**j + c + ε[j]`, where `q` is the retention per step,
`a` is amplitude, and `c` is an optional baseline. The errors are independent
Gaussian draws with known standard deviation `σ`. Both fit formulations use
`0.20 ≤ q ≤ 0.96` and unbounded linear coefficients. All reported minima and
interval endpoints are interior. The objective is `χ² = RSS / σ²` and
Minuit uses `errordef = 1`.

## Two examples

With `c = 0`, observations `(1, 0.78)`, and `σ = 0.10`, the minimum is
`(a, q) = (1, 0.78)`. Fixing the amplitude at 1 gives an apparent retention
error of 0.100000. Allowing it to vary gives 0.126823. The fitted amplitude
and retention have a local correlation of −0.615. The same effect goes the
other way. Fixing retention gives an apparent amplitude error of 0.078850,
while varying it gives 0.100000. Using a known `σ` makes this example possible
with two observations and two fit parameters.

The second case generates eight observations with `a = 1.5`, `q = 0.65`,
`c = 0.25`, `σ = 0.04`, and PCG64 seed 401. It estimates all three parameters.
Using the observed Hessian gives a retention error of 0.024932, compared with
0.026060 from the Gauss–Newton approximation that drops the residual-dependent
terms of the Hessian.

| Data | Minimum χ² | Fitted `q` | Local `q` error with linear block fixed | Local `q` error with linear block profiled | Profile interval for `q` |
|---|---:|---:|---:|---:|---|
| Two observations | 0 | 0.780000 | 0.100000 | 0.126823 | [0.660174, 0.915584] |
| Noisy decay with baseline | 6.991174 | 0.644798 | 0.010345 | 0.024932 | [0.619827, 0.669718] |

## Curvature and intervals

At an interior minimum, write the Hessian in blocks for the linear vector `b`
and the nonlinear scalar `q`. Differentiating the linear first-order
condition gives the sensitivity `D = −H_bb⁻¹ H_bq` of the fitted coefficients
to `q`. The profile curvature is `S = H_qq + H_qb D`, the Schur complement of
`H_bb`. The local retention variance is `C_qq = 2/S`. To recover the rest
of the covariance, use `C_bq = D C_qq` and `C_bb = 2 H_bb⁻¹ + D C_qq Dᵀ`.
The first term in `C_bb` is conditional on fixed `q`. The replay compares
the recovered matrix and full HESSE with the analytic `2 H⁻¹`, and compares
profiled HESSE with the independently differentiated profile curvature.

For two observations the exact profile is
`χ²(q) = (y[1] − q y[0])² / (σ² (1 + q²))`. Holding `a` fixed and fitting
`q` instead gives `χ²(a) = (a − y[0])² / σ²` as long as `y[1]/a` is in the
retention range. Thus the amplitude MINOS interval is `[0.90, 1.10]` in
this case.

The replay uses a rational function for the independent score in both cases.
Writing `w[j] = q**j`, the residual sum of squares at fixed `q` is
`y·y − (w·y)² / (w·w)`. For the intercept fit, center both `y` and `w` first.
Polynomial roots identify the minimum within the common limits and the
adjacent crossings at `χ²_min + 1`. The retention MINOS endpoints from both
fit formulations agree with these crossings within `3.8e-6` in the replay,
and the reference `Δχ²` at those endpoints is within `6.6e-5` of 1.

These are nominal one-standard-deviation likelihood-ratio intervals. The
replay checks the profile and threshold for the chosen observations. In
other fits, active bounds, rank loss, or flat directions can invalidate the
local covariance calculation. See the [bounded and flat examples](../projection/README.md).

## Replay

Run this from the repository root with Python 3.14 and `uv` available.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/uncertainty
mkdir -p "$out"
uv venv --python 3.14 "$out/env"
uv pip install --python "$out/env/bin/python" iminuit==2.34.0 numpy==2.5.5
PYTHONDONTWRITEBYTECODE=1 "$out/env/bin/python" fit-cases/uncertainty/replay.py
```

Assertions verify the analytical gradients by finite differences, then reset
the counters. The replay reports actual objective evaluations, gradient
evaluations and linear solves for each Minuit stage. It checks the first two
against Minuit's counters and verifies one solve per projected objective or
gradient evaluation. The full two-observation fit runs MINOS for both `a`
and `q`. The other fits run it for `q`. The reference calculations are outside
the reported fit counts.
