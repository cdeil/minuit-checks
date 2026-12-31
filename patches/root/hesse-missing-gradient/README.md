# HESSE after SIMPLEX at a stationary point

**Hold all four step changes.** A constant offset can make HESSE fail at the exact minimum. Initializing a missing derivative step is tempting. The proposed scales also make HESSE return inaccurate errors with an accurate status on simple, smooth functions.

[The small case](offset.cxx) starts SIMPLEX at zero on `10000 + x²`, with error definition 1 and step 0.2. SIMPLEX returns a valid minimum at zero after five objective calls. It supplies no gradient and a zero gradient step. In the numerical HESSE path, the displacement starts at the precision floor. The next five symmetric pairs all round to 10,000. HESSE returns an invalid minimum after 11 more calls. The old parameter error is still near 1. Check the status before using that number.

## First check

[The 51,840-fit grid](simplex.cxx) varies a quadratic, an asymmetric quartic and a pseudo-Huber loss, their scale, objective offset, parameter units, position, starting point, initial step, bounds and HESSE strategy. The reference is the local curvature at the actual SIMPLEX endpoint. With two limits the reference includes the second derivative of the internal transformation. The 1,620 points without a finite local reference are excluded from accuracy counts. The control passes 28,071 cases.

A pass requires validity, covariance status 3, and a standard deviation from the covariance within 2% of the reference. The last column counts formerly invalid results that became valid with status 3 and missed that target. The scale changes below are separately applied experiments against ROOT `5a24534344`.

| Change | Passes | Gained | Lost | Newly wrong |
|---|---:|---:|---:|---:|
| [Initialize with numerical derivatives](hesse-gradient.patch) | 21,095 | 3,272 | 10,248 | 12,391 |
| [Estimate the displacement from the parameter error](hesse-estimate.patch) | 23,855 | 5,838 | 10,054 | 9,664 |
| [Retry on zero second differences](hesse-missing.patch) | 33,316 | 5,245 | 0 | 9,661 |
| [Check the curvature on two scales after a failure](hesse-scale.patch) | 36,711 | 8,640 | 0 | 0 |

All four recover the small example. The last estimate is 1.000049999. It misses a stricter absolute tolerance of `1e-5`. On the grid, that variant needs 72,538 additional calls. Its zero in the last column rises to 873 at a 0.1% tolerance.

## Independent change of model

[The second check](narrow.cxx) mixes a quadratic with a narrow pseudo-Huber contribution and an optional quartic. It has a unique minimum at zero. Its normalized second derivative there is exactly 2. Wider probes can agree while missing the contribution of the narrow term. The control passes 1,449 of 24,000 fits at 2% tolerance. The two-scale variant passes 11,056, with 9,607 gains, zero losses and **5,977 newly wrong**. The simpler retry has 17,767 newly wrong. Both campaigns record actual callback counts separately from the reported counts.

Many narrow features are below function-value resolution at the central point. A specific counterexample with a resolvable term is case 20025. The pseudo-Huber fraction times the squared transition radius is about 136 rounding units of the offset. SIMPLEX stops at zero. The two-scale result carries status 3 and reports 3.661085 for an exact standard deviation of 3.559006. The discrepancy is 2.87%.

## Replay

First build the [standalone baseline](../validation-1231/README.md). Run inside its disposable scratch directory with the path to this directory in `examples`. The [driver](replay.sh) links each replacement `MnHesse.cxx` against the same static library. [The scorer](score.py) checks that the simplex point, initial error and objective count agree row by row. It prints results at three tolerances.

```sh
bash "$examples/replay.sh"
missing-gradient/base-narrow 24000 1931 20025
missing-gradient/hesse-scale-narrow 24000 1931 20025
```

The tables use Apple Clang 21 on macOS arm64, C++17 and optimized Release objects. These are isolated numerical experiments. None is proposed as an upstream patch.

A Linux x86-64 replay with GCC 16.2.1 gives 28,068 baseline passes on the first grid. The two-scale variant gains the same 8,640 with no losses. All four variants reproduce the macOS 2% counts on the narrow-feature grid. Altering the numerical gradient globally remains out of scope for this experiment.
