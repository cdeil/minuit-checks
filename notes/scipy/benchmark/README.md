# Which minimizer for which fit? SciPy and lmfit against MINUIT

We ran MIGRAD, SIMPLEX, 15 methods of `scipy.optimize.minimize`, the three methods of `least_squares`, and lmfit on the same fits: the same start, the same limits, and function calls counted by us.

## Answer

| Situation | Use | Measured |
|---|---|---|
| A typical fit, with or without limits | MIGRAD | solves 83 % without and 92 % with limits, more than any method of `minimize` |
| Many parameters end at a limit | L-BFGS-B, SLSQP or COBYQA, and compare with MIGRAD | 87 to 90 % of 116 fits of published functions with limits, MIGRAD 78 %, with a quarter of the calls |
| Least squares, or a histogram likelihood | `least_squares` with `x_scale="jac"`, or lmfit | 0.3 times the calls, solves as many. Errors within 2 % (median) |
| Exact gradient, 50 or more parameters | BFGS | all solved for 50 and 100 parameters, 0.8 times the calls of MIGRAD with strategy 0 |
| A noisy function | MIGRAD with `precision` set, or COBYQA | with relative noise of 1e-6 both solve 98 %. Gradient methods of SciPy: 0 % |
| You need errors | MIGRAD, or any method followed by HESSE | `hess_inv` of BFGS is off by 16 to 59 %, of L-BFGS-B by a factor of 10 and more |
| Constraints | SLSQP or trust-constr | not measured here |

**Combinations to avoid**

| What | Why |
|---|---|
| SciPy methods with parameters of very different size | with a factor 1e6, L-BFGS-B solves 0 %, trust-constr 8 %, COBYQA 12 %. Dividing by the start values gives 100 % |
| `hess_inv` of L-BFGS-B as a covariance | errors often more than 10 times too large |
| SLSQP with limits and large derivatives | reports success at the start point, [see below](#defects) |
| Nelder-Mead or lmfit, start on a limit | 75 % and 31 % wrong, with success |
| TNC without a gradient, COBYLA | 14 to 50 % solved. TNC with a gradient is good |
| trust-constr for a minimum at a limit | up to half of the results wrong, with success |
| MIGRAD for a function that is not a χ² or a likelihood, without `errordef` | stops too early or too late |
| COBYLA and COBYQA for a fast function | 0.4 to 4 ms per call in the solver, MIGRAD 0.001 to 0.002 ms |

## 620 fits from 87 problems

From ROOT, NIST, MINPACK, lmfit, Sherpa and particle physics ([problems](../fumili/README.md)), 2 to 24 parameters, near to far starts, no gradient given. Calls and time are geometric means relative to MIGRAD with strategy 1, for the fits that both solve. Linux x86-64.

- **Solved**: less than 0.01 above the best known minimum, where 1 is the change for one standard error.
- **Stopped early**: success reported, but a strict fit from there finds a lower value.
- **Solved, but says no**: no success reported, although it is the minimum.

| Method | Solved, no limits | with limits | Stopped early | Solved, but says no | Calls | Calls to get there | Time |
|---|---:|---:|---:|---:|---:|---:|---:|
| MIGRAD, strategy 0 | 77 % | 89 % | 8 % | 0 % | 0.77 | 0.95 | 0.79 |
| MIGRAD, strategy 1 | 83 % | 92 % | 3 % | 0 % | 1 | 1 | 1 |
| MIGRAD, strategy 2 | 81 % | 92 % | 3 % | 0 % | 1.2 | 1.3 | 1.2 |
| SIMPLEX | 12 % | 9 % | 68 % | 0 % | 1 | 1.6 | 0.98 |
| SIMPLEX, then MIGRAD | 83 % | 95 % | 3 % | 0 % | 1.7 | 2 | 1.6 |
| Nelder-Mead | 76 % | 86 % | 10 % | 0 % | 2.8 | 2.4 | 4.1 |
| trust-constr | 73 % | 91 % | 8 % | 0 % | 3 | 2 | 26 |
| BFGS | 68 % | not supported | 1 % | 50 % | 2 | 1.4 | 4.3 |
| L-BFGS-B | 63 % | 81 % | 20 % | 0 % | 1.4 | 1.6 | 2.5 |
| COBYQA | 62 % | 76 % | 10 % | 2 % | 2.6 | 2.4 | 99 |
| Powell | 56 % | 62 % | 30 % | 0 % | 1.9 | 2 | 2.5 |
| SLSQP | 53 % | 77 % | 15 % | 0 % | 0.92 | 1.2 | 1.7 |
| CG | 50 % | not supported | 0 % | 40 % | 7.1 | 4.4 | 15 |
| TNC | 38 % | 50 % | 32 % | 5 % | 6.1 | 4.6 | 11 |
| COBYLA | 14 % | 22 % | 46 % | 1 % | 3.1 | 3.5 | 85 |
| `least_squares` lm | 85 % | not supported | 2 % | 0 % | 0.28 | 0.22 | 0.57 |
| `least_squares` trf | 83 % | 93 % | 3 % | 0 % | 0.3 | 0.25 | 0.86 |
| `least_squares` trf, `x_scale="jac"` | 86 % | 95 % | 1 % | 0 % | 0.29 | 0.24 | 0.8 |
| `least_squares` dogbox | 83 % | 81 % | 6 % | 0 % | 0.29 | 0.24 | 0.82 |
| lmfit | 85 % | 90 % | 4 % | 0 % | 0.3 | 0.26 | 0.77 |

The last five rows are for the 318 and 230 fits that are sums of squares. There MIGRAD solves 85 % and 90 %.

![Data profile](data-profile-fits.svg)

The 354 fits without limits and 232 of the [fits with up to 100 parameters](details.md#number-of-parameters). Accuracy t means that the value has dropped to `fmin + t * (f(start) - fmin)`. A profile counts all calls up to this point, so it does not depend on the stopping rule. The last panel is often more precise than a fit needs, and MIGRAD stops before. There is also a [performance profile](performance-profile-fits.svg). [Tables](profiles.md).

The order of the methods does not depend on the tolerance: [details](details.md#tolerance).

## Published test problems

The fits above were collected for work on MINUIT. As a check we ran the problems of [CUTEst, Moré and Wild, and FitBenchmarking](../scipy-collections/README.md) with up to 24 parameters, from the published start and from one start moved by up to 20 %. Entries: solved / success reported but wrong / calls relative to MIGRAD.

**No gradient given**

| Method | least squares, no limits (392 fits) | least squares, limits (122 fits) | general, no limits (98 fits) | general, limits (116 fits) |
|---|---:|---:|---:|---:|
| MIGRAD, strategy 0 | 64 % / 33 % / 0.78 | 43 % / 54 % / 0.84 | 68 % / 31 % / 0.74 | 78 % / 17 % / 0.7 |
| MIGRAD, strategy 1 | 75 % / 18 % / 1 | 57 % / 39 % / 1 | 74 % / 24 % / 1 | 78 % / 15 % / 1 |
| MIGRAD, strategy 2 | 76 % / 16 % / 1.3 | 55 % / 39 % / 1.1 | 80 % / 18 % / 1.1 | 80 % / 14 % / 1.4 |
| SIMPLEX | 13 % / 61 % / 1 | 9 % / 65 % / 0.92 | 23 % / 50 % / 0.51 | 8 % / 41 % / 1.1 |
| SIMPLEX, then MIGRAD | 77 % / 16 % / 2 | 58 % / 32 % / 1.2 | 70 % / 30 % / 1.4 | 79 % / 13 % / 1.8 |
| Nelder-Mead | 64 % / 31 % / 2.5 | 34 % / 59 % / 1.7 | 67 % / 32 % / 2.3 | 53 % / 22 % / 2.3 |
| trust-constr | 61 % / 28 % / 1.3 | 53 % / 33 % / 2 | 68 % / 22 % / 1.1 | 79 % / 11 % / 1.6 |
| BFGS | 70 % / 4 % / 1.4 |  | 73 % / 8 % / 0.97 |  |
| L-BFGS-B | 64 % / 31 % / 0.81 | 57 % / 35 % / 0.73 | 73 % / 21 % / 0.58 | 90 % / 10 % / 0.21 |
| COBYQA | 63 % / 21 % / 1.1 | 53 % / 24 % / 1.1 | 73 % / 24 % / 0.94 | 87 % / 9 % / 0.27 |
| Powell | 60 % / 34 % / 2.8 | 34 % / 58 % / 1.6 | 73 % / 27 % / 2.4 | 34 % / 66 % / 2.6 |
| SLSQP | 59 % / 36 % / 0.64 | 51 % / 43 % / 0.51 | 65 % / 27 % / 0.49 | 87 % / 8 % / 0.24 |
| CG | 49 % / 3 % / 2.2 |  | 72 % / 11 % / 1.1 |  |
| TNC | 48 % / 20 % / 3.2 | 36 % / 27 % / 1.6 | 64 % / 16 % / 2 | 70 % / 12 % / 1.3 |
| COBYLA | 26 % / 56 % / 1.2 | 20 % / 48 % / 1.3 | 59 % / 32 % / 1 | 82 % / 11 % / 0.39 |
| `least_squares` lm | 84 % / 14 % / 0.3 |  |  |  |
| `least_squares` trf | 86 % / 11 % / 0.29 | 80 % / 16 % / 0.24 |  |  |
| `least_squares` trf, `x_scale="jac"` | 87 % / 11 % / 0.28 | 78 % / 18 % / 0.24 |  |  |
| `least_squares` dogbox | 80 % / 14 % / 0.28 | 67 % / 21 % / 0.24 |  |  |
| lmfit | 79 % / 13 % / 0.28 | 59 % / 34 % / 0.29 |  |  |

**With the gradient**

| Method | least squares, no limits (358 fits) | least squares, limits (122 fits) | general, no limits (98 fits) | general, limits (116 fits) |
|---|---:|---:|---:|---:|
| MIGRAD, strategy 0 | 67 % / 32 % / 0.54 | 41 % / 56 % / 0.7 | 68 % / 31 % / 0.5 | 78 % / 17 % / 0.47 |
| MIGRAD, strategy 1 | 79 % / 20 % / 1 | 57 % / 42 % / 1 | 76 % / 21 % / 1 | 78 % / 16 % / 1 |
| BFGS | 84 % / 7 % / 0.55 |  | 79 % / 14 % / 0.39 |  |
| L-BFGS-B | 71 % / 28 % / 0.38 | 63 % / 35 % / 0.47 | 72 % / 26 % / 0.27 | 89 % / 11 % / 0.073 |
| SLSQP | 67 % / 26 % / 0.43 | 51 % / 46 % / 0.42 | 66 % / 22 % / 0.28 | 89 % / 7 % / 0.11 |
| trust-constr | 74 % / 12 % / 0.64 | 69 % / 24 % / 0.75 | 74 % / 17 % / 0.61 | 83 % / 9 % / 0.32 |
| TNC | 72 % / 19 % / 0.71 | 59 % / 26 % / 1.1 | 81 % / 19 % / 0.46 | 86 % / 11 % / 0.21 |
| CG | 65 % / 5 % / 1.2 |  | 77 % / 13 % / 0.49 |  |
| trust-constr with Hessian | 83 % / 11 % / 0.34 | 72 % / 21 % / 0.37 | 76 % / 22 % / 0.21 | 81 % / 19 % / 0.16 |
| trust-exact with Hessian | 86 % / 6 % / 0.22 |  | 77 % / 14 % / 0.14 |  |
| `least_squares` trf, `x_scale="jac"` | 92 % / 7 % / 0.16 | 80 % / 19 % / 0.16 |  |  |
| lmfit | 83 % / 9 % / 0.19 | 61 % / 35 % / 0.24 |  |  |

- **Without limits the picture is the same**: MIGRAD is at or near the top of the general methods, and `least_squares` is better for sums of squares.
- **With limits L-BFGS-B, SLSQP and COBYQA beat MIGRAD on the general functions**, and need about a quarter of the calls. In 60 % of these problems two or more parameters end at a limit.
- **The scale matters for MIGRAD.** It stops when it expects to be within 2e-4 · `errordef` of the minimum. So we scaled the general functions to 1000 between the published start and the minimum. As published, many change by 1 or less, and MIGRAD then solves about half of those with limits. Set `errordef` if your function is not a χ² or a likelihood.

We left out concave functions in a box, and three functions whose lowest minimum is not known. For more than 24 parameters about half of the runs without a gradient reached our time limit of 10 seconds.

![Data profile for the published problems](data-profile-collections.svg)

![Data profile for all fits with limits](data-profile-limits.svg)

## Is "success" true? Convex functions in a box

400 quadratic functions with 2 to 11 parameters in a box, for each condition number. There is only one minimum and it is known. 98 % of the starts have a parameter at a limit. Entries: solved / success reported but wrong. No gradient given, which makes little difference.

| Method | condition number 10 | 1,000 | 100,000 |
|---|---:|---:|---:|
| MIGRAD, strategy 0 | 98 % / 2 % | 95 % / 5 % | 94 % / 6 % |
| MIGRAD, strategy 1 | 98 % / 2 % | 98 % / 2 % | 99 % / 1 % |
| MIGRAD, strategy 2 | 99 % / 1 % | 99 % / 1 % | 100 % / 0 % |
| L-BFGS-B | 100 % / 0 % | 99 % / 1 % | 99 % / 1 % |
| SLSQP | 100 % / 0 % | 100 % / 0 % | 51 % / 49 % |
| TNC | 99 % / 0 % | 98 % / 0 % | 98 % / 0 % |
| COBYQA | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| COBYLA | 99 % / 1 % | 99 % / 1 % | 96 % / 4 % |
| trust-constr | 98 % / 2 % | 85 % / 15 % | 49 % / 51 % |
| Powell | 94 % / 6 % | 4 % / 96 % | 2 % / 98 % |
| Nelder-Mead | 36 % / 64 % | 36 % / 64 % | 39 % / 61 % |
| `least_squares` trf | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| `least_squares` dogbox | 99 % / 1 % | 94 % / 6 % | 90 % / 10 % |
| lmfit | 17 % / 82 % | 14 % / 85 % | 11 % / 88 % |
| `Minuit.scipy`, strategy 1: L-BFGS-B | 100 % / 0 % | 98 % / 0 % | 26 % / 0 % |
| `Minuit.scipy`, strategy 1: SLSQP | 100 % / 0 % | 99 % / 0 % | 22 % / 0 % |
| `Minuit.scipy`, strategy 1: trust-constr | 58 % / 10 % | 39 % / 0 % | 13 % / 0 % |

- **No fast general method is always right.** Wrong with success in 1200 fits: MIGRAD 23 with strategy 1 and 12 with strategy 2, L-BFGS-B 6, SLSQP 197. COBYQA and `trf` had none.
- SLSQP fails for large derivatives, [see below](#defects). trust-constr stops too far from a limit.
- Nelder-Mead and lmfit cannot leave a limit where they start.
- `Minuit.scipy` marks the wrong results of L-BFGS-B and SLSQP as invalid, but not those of Nelder-Mead: 290 of 1200 are valid and wrong. It also keeps a distance of 6e-8 times the value from each limit. With large derivatives this costs more than 0.01, so right results become invalid. trust-constr through iminuit often fails if the start is at a limit.

## Errors

Largest relative deviation of an error in a fit, for solved fits: median / 90 % quantile.

| Method | 184 fits, exact reference | the same, with gradient | 620 fits |
|---|---:|---:|---:|
| MIGRAD, strategy 0 | 21 % / 57 % | 21 % / 57 % | 2.7 % / 27 % |
| MIGRAD, strategy 1 | 0.014 % / 0.14 % | 0.013 % / 0.14 % | 0.069 % / 8.6 % |
| MIGRAD, strategy 2 | 0.012 % / 0.096 % | 0.012 % / 0.08 % | 0.063 % / 5.3 % |
| BFGS | 16 % / 98 % | 2.8 % / 39 % | 59 % / factor 2.1 |
| L-BFGS-B | factor 11 / factor 43 | factor 12 / factor 43 | factor 20 / factor 781 |
| `least_squares` trf, `x_scale="jac"` | 0.47 % / 5.7 % | 0.5 % / 5.7 % | 2.2 % / 15 % |
| lmfit | 0.51 % / 5.7 % | 0.51 % / 5.7 % | 2.2 % / 15 % |
| `Minuit.scipy` L-BFGS-B, strategy 1 |  |  | 1.6 % / 87 % |
| `Minuit.scipy` Nelder-Mead, strategy 1 |  |  | 0.77 % / 56 % |
| `Minuit.scipy` SLSQP, strategy 0 |  |  | factor 2.5 / factor 21 |
| SIMPLEX, Nelder-Mead, Powell, COBYLA, COBYQA, CG, TNC, SLSQP, trust-constr | none | none | none |

The reference is the exact second derivative in the first two columns, and HESSE with strategy 2 in the last. `least_squares` and lmfit neglect the second derivatives of the model, which is a good approximation if the model describes the data. lmfit multiplies its errors by sqrt(χ²/ndof) unless `scale_covar=False`, as used here.

`Minuit.scipy` with strategy 1 runs HESSE. Its errors are right to about 1 %, but not always. A second call of `hesse()` helps.

## More results

All tables are in [details.md](details.md).

- **Many parameters.** MIGRAD solves 94 to 100 % up to 100 parameters. Nelder-Mead fails above 10, COBYQA above 20. With a gradient, BFGS, TNC and most trust-region methods solve all or nearly all, with fewer calls than MIGRAD.
- **Different units.** MIGRAD, BFGS, Nelder-Mead, `least_squares` and lmfit do not care if one parameter is 1e6 times larger. L-BFGS-B drops from 100 to 0 %, trust-constr to 8 %, COBYQA to 12 %. Divide by the start values.
- **Noise.** A relative error of 1e-10 in the function is enough for BFGS (100 to 23 %), L-BFGS-B (97 to 17 %), SLSQP (98 to 27 %) and `least_squares` (100 to 56 %), because the steps for the numerical derivatives are too small. MIGRAD stays at 100 %. With an error of 1e-6, MIGRAD solves 66 %, and 98 % if `precision` is set.
- **Time.** For typical fits MIGRAD, `least_squares` and lmfit are fastest, 1 to 8 ms for up to 10,000 points. COBYLA and COBYQA take 100 ms and more.
- **`Minuit.scipy`** finds the same minima as SciPy. Its `valid` is more reliable than the success flag of SciPy.

## Defects

| What | How often | Script |
|---|---|---|
| SLSQP with limits returns the start point with `success=True` if the gradient is large. For `1e6 * (x - 1)**2` this happens in 124 of 200 starts. The cause is a loss of digits in the subproblem. With a fix for it, 221 of 266 fits with limits are solved, 205 without. MIGRAD: 244 | 6 of 266 fits stay at the start, 10 fail | `slsqp_min.py` |
| `hess_inv` of L-BFGS-B starts from the identity matrix, not from the scaled one that the solver uses, and applies the updates in the wrong order after 10 iterations. For a cubic polynomial the errors are 6 to 84 times too large. With both corrected they are right to 2 % | every fit | `lbfgsb_repro.py` |
| lmfit 1.3.4 changes the array that the `Dfun` of the user returns, if there are limits. A function that returns the same array each time then gives wrong results. Fixed in its development version | rare | |
| `finite_diff_rel_step` has no effect without `jac="2-point"`, so it cannot be used through `Minuit.scipy` | whenever it is used | `relstep.py` |

## SciPy versions and platforms

**Linux x86-64 and macOS arm64** differ in 2.2 % of the 62,116 runs of the 620 fits, about equally in both directions. TNC differs in 15 %, COBYQA in 4 %, MIGRAD in 0.2 %.

**Development version of SciPy** (2.1.0.dev0, commit c713dce, 31 December 2026): of 128,214 runs, 236 are solved only with 1.18.1 and 359 only with the development version. That is no change: most of them are SLSQP and COBYQA, where the last digit decides, and runs near a time limit.

## How to run it

The published problems need `testsets.py` and `references.json` next to the scripts, and `TESTSETS_DATA` set, see [scipy-collections](../scipy-collections/HANDOVER.md). The [problem corpus](../fumili/README.md) has to be in the folder `corpus`: `corpus.py`, `run.py`, `references.json`, `root-data.json`, and `nist.py` and `nist.json` from [fit-cases](../../fit-cases).

```sh
export PYTHONPATH=.:corpus OMP_NUM_THREADS=1
run="uv run --python 3.14 --with numpy==2.5.5 --with scipy==1.18.1 --with lmfit==1.3.4 --with iminuit --with matplotlib python"
mkdir -p results
$run bench.py corpus results/corpus.jsonl      # also: limits scale noise size box typical overhead collections general
$run tables.py results                         # all tables
$run profiles.py results .                     # the figures
$run bench.py corpus results/one.jsonl --solvers BFGS,migrad1
```

| File | What |
|---|---|
| `families.py`, `typical.py` | problems of any size with exact derivatives, and the typical fits |
| `solvers.py` | all solvers in one function, `SOLVERS` lists what each one can do. Counts calls, adds noise, scores the result |
| `bench.py` | the lists of fits. One JSON line for each fit and solver. Each row has a key. An interrupted run drops broken lines and does only what is missing. The versions are stored next to the results |
| `compare.py` | compares two sets of results, for example two platforms |

To add a solver, add it to `call` and to one of the lists in `solvers.py`.

**Rules.** Every solver gets the same start and limits, default tolerances, and a limit of 2000 + 1000 n calls and 20 seconds for each fit, 10 seconds for the published problems. SciPy's own call limits are lower for some methods: TNC then solves 30 % in place of 43 %. All calls are counted, also those for numerical derivatives. iminuit is the development version of 1 January 2027.

**Limits of this study.** The best known minima of the 620 fits come partly from MIGRAD. Their reference errors come from HESSE. Time limits hit only COBYLA and COBYQA often.
