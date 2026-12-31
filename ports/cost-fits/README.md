# NativeMinuit and iminuit on matched cost-function fits

Seven objectives that represent the same statistical model reached the same minima in both engines. Numerical MIGRAD used identical FCN counts on all seven. Analytic gradients changed the call counts and the cost of each callback. A separate one-bin Poisson fit showed that cancellation in both built-in costs can corrupt HESSE errors even in a well-scaled parameter. The existing iminuit deviance patch repaired the failure in the release build.

## Replay

Run from the repository root with Git, uv, Julia 1.13.5 and a local [NativeMinuit 0.8.1 checkout](https://github.com/fkguo/NativeMinuit.jl/tree/af707a511454d7b9b5161fc8c7aa7c207cdbd9aa). Only the pinned Git object is read. The setup step uses a fresh directory, fetches the locked Julia dependencies, including ForwardDiff 1.5.1, and installs the Python wheels. Reuse an existing depot by exporting its path before setup.

```sh
d=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/matched-costs
export JULIA_DEPOT_PATH=${JULIA_DEPOT_PATH:-$d/depot}
ports/cost-fits/prepare.sh "$HOME/code/oss/NativeMinuit.jl" "$d"
export COST_FIT_JULIA_PROJECT=$d COST_FIT_PYTHON=$d/venv/bin/python
ports/cost-fits/run.sh > "$d/results.csv"
```

The replay works offline after setup. It used Python 3.14.10 with iminuit 2.34.0, NumPy 2.5.5 and SciPy 1.18.1. The release tag resolves to `08f07d802dd683b9ff62df66a138c8dfa1dc82bc` and bundles Minuit2 at `035820a70b41c3e29dafa1ea564b884b56ef0599`. The replay applies the existing Poisson patch to a temporary copy of the installed Python package and uses the same compiled extension. It reports per-phase counters and reference errors in two CSV tables and removes its temporary files. Repeating the measurements with the minimal [Julia environment](Manifest.toml) reproduced the original output byte for byte.

The measurements were made on macOS arm64, single-threaded, with the NumPy cost backend. The programs use deterministic formulas and share one set of initial values, steps, bounds and data. Each library's cost is divided by its native error definition so both minimizers actually receive an error definition of 1. Both use strategy 1, tolerance 0.001 and a single MIGRAD attempt with a 4,000-call budget, then explicit HESSE and, where specified, MINOS. For gradient runs, Julia differentiates its whole cost with ForwardDiff and iminuit takes an analytic model Jacobian through the official cost. Julia's optional seed check is measured in a third run. Setup evaluations and reference computations are outside the solver counts.

## Ordinary-scale fits

| Fixture | Official cost | Model and input |
|---|---|---|
| `decay` | `LeastSquares` | Exponential decay with 25 observations and a 17-fold range of measurement errors |
| `narrow` | `UnbinnedNLL` | Gaussian log density with 37 observations clustered near 1 and fitted width about \(7.54\times10^{-5}\) |
| `unbinned-rate` | `ExtendedUnbinnedNLL` | Power density on [0, 1] with 40 observations and a separately fitted log yield |
| `binned-empty` | `BinnedNLL` | Power CDF on nonuniform bins, with a retained empty bin, a masked bin and 120 of 200 counts in the last bin |
| `binned-window` | `BinnedNLL` | Power CDF normalized over [0.25, 0.985], with counts [1, 0, 18, 98] |
| `binned-raw` | `BinnedNLL` | The same counts with a CDF normalized on [0, 1] to demonstrate the different normalization contract |
| `binned-rate` | `ExtendedBinnedNLL` | The same truncated histogram with a fitted log yield extrapolated to [0, 1] |
| `binned-accepted` | `ExtendedBinnedNLL` | The same truncated histogram with a fitted log yield for the observed window |

The reference uses analytic Gaussian and extended-unbinned optima and curvatures, a one-variable least-squares profile with the amplitude eliminated analytically, and a scalar score root for the binned shape. The binned Poisson rate is eliminated analytically at each shape. The starting FCNs and gradients agree with the reference, which checks the gradients by fourth-order finite differences. All 40 fit configurations had valid MIGRAD and HESSE results and ended within \(8.7\times10^{-7}\) of its reference minimum in FCN units. The largest parameter error was below 0.00090 reference standard deviations. The largest relative HESSE standard-error discrepancy was below 0.048%. Across the 48 returned MINOS endpoints the exact profiled FCN differed from its target increment of 1 by less than \(2.0\times10^{-5}\).

**Calls by phase.** Each entry is FCN calls, gradient calls. The left entry in each pair is Julia and the right entry is iminuit. A dash means no interval was returned or requested. Gradient rows use Julia's seed check disabled. HESSE and MINOS show additional calls beyond the preceding phase.

| Fixture | Numerical MIGRAD | Gradient MIGRAD | Numerical HESSE | Gradient HESSE | Numerical MINOS | Gradient MINOS |
|---|---:|---:|---:|---:|---:|---:|
| `decay` | 56,0 / 56,0 | 41,6 / 40,6 | 10,0 / 10,0 | 14,0 / 10,0 | 20,0 / 16,0 | 4,4 / 12,2 |
| `narrow` | 52,0 / 52,0 | 33,8 / 38,5 | 10,0 / 10,0 | 16,0 / 10,0 | 38,0 / 30,0 | 10,10 / 18,6 |
| `unbinned-rate` | 41,0 / 41,0 | 23,5 / 31,4 | 10,0 / 10,0 | 14,0 / 10,0 | 12,0 / 20,0 | 4,4 / 16,2 |
| `binned-empty` | 23,0 / 23,0 | 16,4 / 19,3 | 5,0 / 5,0 | 7,0 / 5,0 | — / 4,0 | — / 4,0 |
| `binned-window` | 28,0 / 28,0 | 25,4 / 28,2 | 5,0 / 5,0 | 7,0 / 5,0 | — / 4,0 | — / 4,0 |
| `binned-raw` | 28,0 / 21,0 | 25,4 / 17,3 | 5,0 / 5,0 | 7,0 / 5,0 | — | — |
| `binned-rate` | 79,0 / 79,0 | 27,5 / 59,7 | 10,0 / 10,0 | 14,0 / 10,0 | 95,0 / 32,0 | 8,8 / 24,4 |
| `binned-accepted` | 52,0 / 52,0 | 38,6 / 46,3 | 10,0 / 10,0 | 14,0 / 10,0 | 20,0 / 28,0 | 4,4 / 24,2 |

The public counters matched the invocations of each supplied FCN and gradient throughout. Julia's seed check added two numerical FCN calls for one parameter and four for two, with the same gradient counts and fitted values. The explicit HESSE step used zero gradient callbacks in these runs. Each Julia gradient callback performed one additional whole cost evaluation on Dual numbers. In iminuit, the least-squares and binned costs called the primal model and model Jacobian once per gradient callback. Each log-density gradient needed only its model Jacobian. These callback counts use different units internally because Julia calls the model per scalar and iminuit passes an array. They do not measure execution time.

For `binned-rate`, a supplied gradient cut Julia's MIGRAD from 79 ordinary FCNs to 27 ordinary and five Dual FCNs, and its MINOS from 95 ordinary FCNs to eight ordinary and eight Dual FCNs. Iminuit used 59 FCNs and seven gradients in gradient MIGRAD. Its binned cost evaluated the vectorized CDF 66 times plus seven CDF Jacobians. Five of those gradients immediately followed an FCN at the same parameters.

### Normalization, yield and the bounded MINOS exception

- `binned-raw` reaches log shape 3.5839 in Julia and 3.0668 in iminuit. Julia conditions on the sum of the bin probabilities. Iminuit's unmasked `BinnedNLL` expects the CDF to put total probability 1 in the histogram range. Using the window-normalized CDF restores the common optimum. The raw iminuit fit agrees with the independent objective for its supplied unnormalized bin probabilities.
- The two extended binned parameterizations give the same conditional shape and minimum. They estimate about 201.64 counts on the full support and 117 in the observed window respectively. The full-support yield depends on shape through the parameter-dependent acceptance and its reference log-yield error is 0.10939. The accepted yield is independent of shape and its reference log-yield error is 0.09245.
- Julia throws an `ArgumentError` with the message `function_cross_external requires n_free > 1` for both one-parameter bounded fits for which MINOS was requested, with zero callbacks before the exception. Iminuit returns both endpoints for all four corresponding runs. The Julia bounded crossing driver rejects the case before it can evaluate an FCN with no free nuisance parameters. A separate generic quadratic reproduces the one-parameter failure with and without bounds, through different guards.

## Large-count Poisson fit

The expected count is \(n+\sqrt n\,q\) in one bin and the start is \(q=3.2\). The exact minimum is \(q=0\) and the HESSE error is 1. A 70-digit decimal calculation checks the deviance at \(q=1\). A direct expansion of \(2n[r-\log(1+r)]\), with \(r=q/\sqrt n\), supplies a numerically stable FCN to the same solvers. All eight fits with the series passed the validity and curvature checks.

| Count | NativeMinuit cost HESSE error | iminuit release cost HESSE error | iminuit with deviance patch HESSE error |
|---:|---:|---:|---:|
| \(10^6\) | 0.999721, valid | 1.000009, valid | 1.00000004, valid |
| \(10^8\) | 0.956278, valid | 0.999843, valid | 1.00000000, valid |
| \(10^{10}\) | 0.003365, valid | 0.378555, invalid | 1.00000003, valid |
| \(10^{14}\) | \(1.08\times10^{-7}\), invalid | \(1.82\times10^{-6}\), invalid | 0.99999984, valid |

At \(n=10^{14}\), the exact deviance at \(q=1\) is approximately 0.99999993. NativeMinuit reports 1.00893 and the unpatched iminuit cost reports 1.1875. Unpatched iminuit stays at \(q=3.199948\) and uses 91 FCNs and three gradients in MIGRAD. Applying just the existing cost.py patch to the release package yields \(q=-1.02\times10^{-6}\) with 13 FCNs and one gradient, and recovers the exact probe deviance to binary64 rounding. The NativeMinuit likelihood uses a different subtraction order and still loses the local curvature. At \(10^{10}\) it marks the wrong HESSE error as accurate.

### Regression on iminuit develop

The [one-bin fit test](poisson-fit-test.patch) applies after the [deviance fix](../../patches/iminuit/dec31/poisson-deviance-scale.patch). Together they reproduce the local branch `poisson-deviance-fit` at `1fa3f258` on `27c13b6c`. Production code is identical to `af30f4e9`. The new test exercises both numerical and analytic gradients, the default MIGRAD retry policy and an explicit HESSE. These settings differ from the single-attempt, tightened-tolerance table above.

Both macOS arm64 and Linux x86-64 gave these results with NumPy and with Numba 0.68.1. The test failed on the original code in all four environments and passed with the patch.

| HESSE error at 10¹⁴ counts | Numerical gradient | Supplied gradient |
|---|---:|---:|
| Develop | 0.0000018403 | 0.0000018000 |
| Patched | 1.0000003613 | 0.9999990538 |

The [six-count grid](poisson_grid.py) uses nine starts from −10 to 10, both gradient modes and the two backends. On each machine 72 of 216 baseline fits passed. All 216 patched fits had valid MIGRAD and HESSE, accurate covariance, an estimate within 0.01 of zero and an error within 1% of one. The largest observed absolute error in the reported standard deviation was below 0.00000851. The full patched suite passed 1,060 tests with two skips on macOS and 1,061 with one skip on Linux. All 21 applicable hooks passed on macOS.

To reproduce the grid, supply a local iminuit clone containing the pinned develop commit or a Git archive of that commit. The runner imports the archived Python sources with a common 2.34.0 compiled extension for each before/after pair. It records assertions from the two regression runs and retains four CSV files. The check for a compiled Numba signature requires a separate environment for each backend.

```sh
uv pip install --python "$d/venv/bin/python" pytest
uv venv --python 3.14 "$d/numba"
uv pip install --python "$d/numba/bin/python" pytest iminuit==2.34.0 numpy==2.5.5 scipy==1.18.1 numba==0.68.1
ports/cost-fits/poisson.sh "$HOME/code/oss/iminuit" "$d/poisson" "$d/venv/bin/python" "$d/numba/bin/python"
```

## Improvements supported by these fits

1. Include the one-bin fit with the deviance fix. It makes the accuracy of the final statistical uncertainty testable alongside the point-value checks.
2. Prototype an opt-in joint model value and Jacobian callback for expensive least-squares or CDF models. The wrapped cost gradient currently repeats the primal CDF even when the immediately preceding callback evaluated it at the same parameters. A small benchmark can start with one CDF consuming costly shared intermediates, measure total model work, and check behavior after editing the mask or data. The log-density examples already avoid the extra primal call.
3. Add a truncated histogram example showing a CDF normalized over the observed window for `BinnedNLL` and the two yield definitions for `ExtendedBinnedNLL`. The existing normalization requirement is sufficient to explain the measured discrepancy. An example would make it easier to apply when changing data ranges.
4. In NativeMinuit, allow one-parameter MINOS to evaluate the profile directly and preserve the bound flags for constrained fits. The large-count probe also gives the port a regression for local Poisson curvature.

The suite covers unweighted, one-dimensional data with smooth models and interior minima. The paired Julia comparison covers macOS arm64. The separate Python regression adds Linux and Numba. Neither evaluates weighted histograms or versions outside the stated pins. [Earlier point-value cross-check](../native-minuit.md)
