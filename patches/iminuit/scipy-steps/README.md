# Post-SciPy HESSE with narrow limits

Keep the unconditional seed change on hold. The scalar correction is an experiment. An explicit HESSE reseed is available with the existing API.

[The reproducer](probe.py) starts L-BFGS-B at the minimum of `((x - 0.004) / 0.0002)**2` with limits `(0, 0.01)`. Both validity flags are true. The reported error is 34.8585 times the analytical standard deviation. The square root of the covariance is 491.573 times that standard deviation. The optimizer returns an identity inverse Hessian at this stationary starting point. Its conversion to internal coordinates gives HESSE a first step of about 204 radians. A pair of symmetric probes at that step spans many periods of Minuit2's two-sided transformation. Later HESSE cycles can reduce their step by at most a factor of ten per cycle and can accept the current curvature before the probes are local.

## Explicit reseed

With a known useful parameter step `step`, use the existing setters after SciPy and before HESSE.

```python
m.strategy = 0
m.scipy(method="L-BFGS-B")
m.errors["x"] = step
m.strategy = 1
m.hesse()
```

Set each free parameter's step for a multi-parameter fit. Assigning the step creates a new Minuit2 seed at the SciPy point when HESSE runs. The resulting fit reports the algorithm as `External`. Run `python probe.py --reseed` to check the example. With the analytical step, all three cases pass on the baseline. The largest relative error in the covariance-derived standard deviation is `3.0e-8`. The width-0.01 case uses 13 objective calls.

## Why simple alternatives are held

- The [unconditional user-step seed](../dec31/scipy-hesse-step.patch) gains 18 and loses zero in the original 2,016 cases. In the 1,728-case independent grid it gains 216 and loses 186. [Original and independent evidence](../independent/results.md#scipy-hesse-candidate)
- A 0.5-radian cap for two-sided seeds spanning a full sine period gains six and loses zero on the original grid, and gains 32 and loses zero on the independent grid. The first 3,000 correlated quadratic and quartic fits produce two losses. A stricter 10,000-radian cutoff still loses a search fit whose relative covariance error rises from 1.86% to 84.55%.
- Applying the user-step seed only when the old step spans a full sine period and the supplied step fits on both sides passes the original grids and the ordinary narrow-box grid. A 16,000-case strongly nonlinear grid exposes six losses in 5,029 gains. In one convex quartic with additive offset `1e6`, the relative covariance-derived standard deviation error rises from 0.36% to 82.56%.
- Checking local diagonal curvature at two scales can fix the narrow-box example. It still loses two of 24,000 strongly correlated fits. A scalar objective combining pseudo-Huber, quadratic and quartic terms also defeats this check. The relative covariance-derived error in one such fit rises from 0.09% to 46.14%. Agreement on an intermediate range of steps can conceal curvature on a finer range.

## Scalar experiment

First run HESSE as before. Consider a retry for an approximate SciPy seed with one free parameter, two limits and symmetric probes spanning a whole sine period. Compare positive curvature at a geometrically local step and at two finer steps selected from objective resolution. Require curvature agreement within 0.5% and keep the original HESSE result when its accurate inverse curvature agrees with the local estimate to within 10%. Accept a retry when it is valid, accurate and its inverse curvature agrees with the finer estimate to within 1%.

The width-0.01 example has relative standard-deviation error `8.0e-11`, with 22 objective calls compared with 8 before. Each qualifying scalar check can make up to seven extra objective calls before a retry. Among affected cases in the width grid, the median increase is seven calls and the maximum is 20. The explicit `hesse(ncall=N)` path for positive `N` uses the existing code. `scipy(ncall=N)` continues to budget the SciPy optimizer separately from automatic HESSE. The extra cost calls stay inside the parameter limits.

Local branch `scipy-hesse-scalar` at `bf4bb170` contains the [experimental patch](experimental.patch). It adds 123 lines and removes 8, including six regression test variants. The extra work and the single-parameter scope weigh against making it the default today.

## Measurements

On macOS arm64, Python 3.14.10, NumPy 2.5.5 and SciPy 1.18.1, the baseline is iminuit `27c13b6c` with Minuit2 `035820a7` (6.42.00). The experiment passed 1,061 pytest cases, with two skips. All six regression variants fail on the baseline. The fit comparisons use the scripts below. The experimental branch loses zero baseline passes. It also loses zero cases from below 0.5% relative error to at least 0.5% among fits passing the 2% criterion on both builds.

| Grid | Fits | Baseline passes | Experiment passes |
|---|---:|---:|---:|
| Original | 2,016 | 600 | 603 |
| Independent | 1,728 | 912 | 1,120 |
| Width, offset, gradient and near-limit cases | 4,800 | 2,172 | 2,829 |
| Correlated quadratics and quartics | 3,000 | 396 | 472 |
| Convex quartic and pseudo-Huber functions | 16,000 | 1,311 | 4,334 |
| Convex functions with multiple scales | 24,000 | 1,014 | 2,969 |
| Ill-conditioned covariance | 24,000 | 2,868 | 3,533 |
| Mixed callbacks at the starting minimum | 12,000 | 1,632 | 1,983 |
| Mixed callbacks, explicit HESSE | 12,000 | 1,632 | 1,983 |
| Mixed callbacks, search | 12,000 | 356 | 403 |

Linux x86-64 with GCC 16.2.1, the same Python, NumPy and SciPy versions, and the same two source pins passed 1,062 tests with one skip. All six regression variants fail on the Linux baseline. The original, independent, width, multiscale and ill-conditioned grids repeat the same pass transitions on Linux (3,488 gains, zero losses across 56,544 cases). The macOS repository hooks pass.

A separate build from the published patch reconstructed the same source tree. Its wheel passed 1,061 tests with two skips and a Matplotlib open-figure warning. The 4,800 width comparisons reproduced 657 gains and zero losses. The three explicit-reseed cases were checked independently on both versions. The extra cost of a default retry should be weighed against this opt-in approach.

Run each command with the baseline and with the experimental extension installed. Save both outputs and run `python compare.py baseline.txt candidate.txt --details`. The comparison checks the case keys before scoring.

```shell
python ../scipy/grid.py
python ../independent/scipy-hesse-grid.py --grid
python width-grid.py
python random-grid.py
python nonlinear-grid.py
python nonlinear-grid.py --combined --count 24000 --seed 48623202
python random-grid.py --count 24000 --seed 45782 --correlated --mixed
python random-grid.py --count 12000 --seed 478093 --mixed
python random-grid.py --count 12000 --seed 478093 --mixed --explicit
python random-grid.py --count 12000 --seed 478093 --mixed --search
```
