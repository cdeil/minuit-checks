# Fifteen trials and a misplaced center

[Run the example](binomial.py) with just NumPy and iminuit. There are three binomial groups. Each has five trials, with two, three and one successes. Their logits are `a`, `a + sinh(beta)` and `a − sinh(beta) + g`. Start at `(−0.70, 0.45, −0.60)` with steps of 0.25.

The maximum likelihood estimate of `beta` is `asinh(2 log(3/2))`. At fixed `beta` the third group fits exactly. The first two fitted logits are opposites since the successes sum to five. With `u = sinh(beta)/2`, the profile is `2 (5 log(1 + exp(u)) − 3 u)` plus a constant. A scalar bisection locates the upper endpoint at a rise of 0.5.

| Method | Center | Upper endpoint | Upper error | Relative error in displacement |
|---|---:|---:|---:|---:|
| Independent | 0.74118059 | 1.50512956 | 0.76394897 | — |
| iminuit 2.34.0, double | 0.74138428 | 1.50512851 | 0.76374423 | −0.027% |
| iminuit 2.34.0, float | 0.71297284 | 1.50538334 | 0.79241050 | **+3.726%** |
| ROOT `5a24534344`, float | 0.71297284 | 1.50538173 | 0.79240889 | **+3.725%** |
| ROOT, float with centered contributions | 0.74040904 | 1.50512636 | 0.76471732 | +0.101% |

The iminuit fits on macOS arm64 and Linux x86-64 used 59 and 71 calls for MIGRAD in double and single precision, respectively. Including the two MINOS sides for `beta`, they used 168 and 252 calls, with zero gradient calls. Both upper sides are valid. The endpoint coordinate in the float run is off by just 0.033% of the exact displacement. The fitted center accounts for nearly all the error. The [experimental parent check](../parent/README.md) declines the original fit on curvature grounds and retains this error. The last row shows macOS. On Linux the endpoint is 1.50512622 and the relative error also rounds to +0.101%.

```sh
uv run --python 3.14 --with iminuit==2.34.0 --with numpy==2.5.5 \
  patches/root/profile-precision/scaled-path/shapes/binomial.py
```

## How often does it happen?

The [panel](panel.py) adds two other models. A one-parameter binomial logit has a known optimum. The two-parameter Poisson trend has log means `a + b x` at `x = −1, 0, 1`. At fixed slope the profiled intercept is `log(total) − log(1 + 2 cosh(b))`. At fixed intercept the slope is `asinh((right − left) / (2 exp(a)))`. For the grouped binomial, any single fixed parameter imposes a linear constraint on the three logits. A scalar multiplier enforces that constraint. Each problem has a unique optimum in the interior.

[Independent profiles](oracles.py) calculate both crossings. A [second calculation](verify.py) solves the score equations in the original coordinates and evaluates likelihoods with 60 decimal digits. Across 28 centers, 114 endpoints and 57 contour rays the two methods agree to within 4e−13 on centers and 7e−12 on objective rises. The 15-trial example is the smallest observed failure on this grid by number of observations. Its upper error agrees between the two independent calculations to within 4e−15 in relative units.

The grid has 2,172 fits at three starts, including all interior count combinations for one binomial with 2–16 trials, Poisson totals of 1–12, and grouped binomials with 2–5 trials per group. Additional examples reach 384 observations. A separate set draws 48 samples per model with different starts from seed 56241. Only draws with finite interior optima enter. These are new model families relative to the [first likelihood comparison](../parent/README.md).

Each row below uses one MIGRAD attempt at strategy 1. The original columns use the pinned, unmodified Minuit2. The trial combines parent refinement, scaled MINOS continuation and rechecked contours. Single-precision inputs use precision `1e-7` throughout. A complete interval has two valid sides. A full contour has eight points at 68%. The 3% test uses the reported signed displacement divided by the independent displacement. Calls include all parameters' MINOS scans and both successful and unsuccessful work.

| Data and platform | Method | Valid initial fits | Complete intervals | Valid sides | Sides off by >3% | Full contours | FCN calls |
|---|---|---:|---:|---:|---:|---:|---:|
| Grid, macOS | Double | 2,172 | 4,281 | 8,562 | 0 | 1,733 | 798,861 |
| | Float | 2,149 | 4,152 | 8,342 | 18 | 1,658 | 820,175 |
| | Trial | 2,149 | 4,214 | 8,430 | 2 | 1,704 | 922,485 |
| Grid, Linux | Double | 2,172 | 4,281 | 8,562 | 0 | 1,734 | 799,007 |
| | Float | 2,151 | 4,154 | 8,345 | 17 | 1,658 | 819,994 |
| | Trial | 2,151 | 4,218 | 8,439 | 2 | 1,706 | 923,497 |
| Held out, macOS | Double | 144 | 288 | 576 | 0 | 96 | 46,492 |
| | Float | 127 | 191 | 405 | 32 | 60 | 41,609 |
| | Trial | 127 | 239 | 478 | 0 | 79 | 52,596 |
| Held out, Linux | Double | 144 | 288 | 576 | 0 | 96 | 46,492 |
| | Float | 127 | 191 | 403 | 28 | 61 | 41,412 |
| | Trial | 127 | 238 | 476 | 0 | 79 | 52,201 |

The grid allows 1,737 contours, since the one-parameter model has none. The trial recovers 161 / 167 sides and 65 / 66 contours over both sets on macOS / Linux. It loses none. Both inaccurate sides were already inaccurate. Every valid endpoint and every vertex of a complete contour is within 3% of its target rise. Each complete contour winds once around the independent center. On the simulated samples every complete interval agrees with the independent interval about whether it contains the generating parameter. This small, selected sample is unsuitable for estimating frequentist coverage.

Three details matter for deciding what to adopt.

- Omitting parent refinement recovers **the same sides and contours** case by case. But 22 signed errors on the grid and 42 / 40 on the held-out examples then miss the 3% target.
- Allowing both methods a shared retry after failed MIGRAD recovers all 144 initial fits per platform in the held-out set. The trial then returns 288 complete intervals and 96 full contours. The original float method gives 212 / 214 and 63 / 65. Both inherited failures persist on the grid.
- All reported call counts match observed calls in this study. On the grid, nonfinite parameter vectors increase from 386 to 521 on macOS and from 417 to 492 on Linux with parent refinement. On held-out examples they drop from 15 to zero on each machine.

## Change the arithmetic

[Centered contributions](centered.py) use the ordinary minimizer. Compute the difference from each group's saturated log likelihood before summing. The constant depends only on the data. In the Poisson problem the three saturated means need not lie on a fitted line. The code checks the change of offset in double precision before running any pair.

- For binomial count `k` of `n`, let `p = k/n` and subtract the empirical logit from the proposed logit to obtain `d`. Evaluate `n log1p(p expm1(d)) − k d` for small shifts and use a log-sum form for larger shifts. This panel has no zero or full binomial counts.
- For a positive Poisson count `k`, subtract `log(k)` from the proposed log mean to obtain `d` and evaluate `k (expm1(d) − d)`. A zero count contributes the mean.

| Data and platform | Complete intervals | Valid sides | Sides off by >3% | Full contours | FCN calls | Lost sides / contours vs original float |
|---|---:|---:|---:|---:|---:|---:|
| Grid, macOS | 4,280 | 8,561 | 0 | 1,726 | 776,289 | 0 / 10 |
| Grid, Linux | 4,279 | 8,560 | 0 | 1,729 | 776,520 | 1 / 6 |
| Held out, macOS | 288 | 576 | 0 | 96 | 44,345 | 0 / 0 |
| Held out, Linux | 288 | 576 | 0 | 96 | 44,330 | 0 / 0 |

All centered initial fits are valid. The one lost Linux side was accurate. The aggregate improvements make this a useful first experiment when an additive constant dominates the fit. Check the original and new profiles side by side before replacing a production likelihood.

## Full replay

Complete the [parent replay](../parent/README.md#replay) first. Use the same shell and working directory.

```sh
bash "$q/scaled-path/shapes/run.sh" "$d"
cat "$d/shapes/verification.json"
```

The [runner](run.sh) saves the small example, full sets, two controls and centered comparison in scratch. The [summary](summary.py) reads all results. No input files or external observations are needed.
