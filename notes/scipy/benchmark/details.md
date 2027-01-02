# Details of the benchmark

Summary, definitions and scripts: [README](README.md).

## Tolerance

**Does the result depend on the tolerance?** Entries: solved / calls. "Matched" stops when the value is expected to change by less than 2e-4, like MIGRAD. "Tight" is 100 times stricter than the default.

| Method | default | matched | tight |
|---|---:|---:|---:|
| MIGRAD, strategy 1 | 87 % / 1 | 87 % / 1 | 87 % / 1 |
| SIMPLEX | 11 % / 1 | 11 % / 1 | 34 % / 1.7 |
| SIMPLEX, then MIGRAD | 88 % / 1.7 | 88 % / 1.7 | 89 % / 2.4 |
| Nelder-Mead | 81 % / 2.8 | 65 % / 1.7 | 83 % / 3.4 |
| trust-constr | 81 % / 3 | 77 % / 1.5 | 80 % / 3.3 |
| BFGS | 68 % / 2 | 68 % / 1.3 | 68 % / 2.2 |
| L-BFGS-B | 70 % / 1.4 | 50 % / 0.97 | 76 % / 1.7 |
| COBYQA | 68 % / 2.6 | 60 % / 1.9 | 70 % / 3 |
| Powell | 59 % / 1.9 | 72 % / 2.6 | 72 % / 3.1 |
| SLSQP | 63 % / 0.92 | 60 % / 0.83 | 64 % / 1 |
| CG | 50 % / 7.1 | 52 % / 4.7 | 50 % / 7.6 |
| TNC | 43 % / 6.1 | 32 % / 3 | 43 % / 7.2 |
| COBYLA | 17 % / 3.1 | 16 % / 2.1 | 24 % / 6.8 |
| `least_squares` lm | 85 % / 0.28 | 83 % / 0.24 | 85 % / 0.31 |
| `least_squares` trf | 87 % / 0.3 | 86 % / 0.26 | 87 % / 0.34 |
| `least_squares` trf, `x_scale="jac"` | 90 % / 0.29 | 88 % / 0.25 | 90 % / 0.32 |
| `least_squares` dogbox | 82 % / 0.29 | 81 % / 0.25 | 83 % / 0.32 |
| lmfit | 87 % / 0.3 | 86 % / 0.25 | 87 % / 0.34 |

The order changes little. L-BFGS-B, Powell and SIMPLEX gain most from a stricter tolerance. No SciPy method for general functions reaches MIGRAD.

## Number of parameters

Solved, and median number of calls. Correlated normal distribution, histogram with nuisance parameters, logistic regression, and a sum of peaks. 24 to 32 fits for each size.

**Numerical gradient**

| Method | 5 | 10 | 20 | 50 | 100 |
|---|---:|---:|---:|---:|---:|
| MIGRAD, strategy 0 | 100 %, 86 | 100 %, 238 | 100 %, 591 | 97 %, 1673 | 91 %, 4041 |
| MIGRAD, strategy 1 | 100 %, 116 | 100 %, 343 | 100 %, 880 | 97 %, 3068 | 94 %, 9599 |
| SIMPLEX, then MIGRAD | 100 %, 220 | 100 %, 688 | 100 %, 2194 | 100 %, 9968 | 72 %, 33166 |
| Nelder-Mead | 91 %, 418 | 84 %, 2391 | 34 %, 10471 | 9 %, 35761 | 0 %, - |
| trust-constr | 97 %, 198 | 94 %, 583 | 100 %, 2344 | 91 %, 5400 | 84 %, 16665 |
| BFGS | 100 %, 108 | 100 %, 341 | 100 %, 1071 | 100 %, 5380 | 88 %, 17726 |
| L-BFGS-B | 100 %, 127 | 94 %, 407 | 100 %, 1185 | 94 %, 2850 | 75 %, 5252 |
| COBYQA | 100 %, 149 | 100 %, 567 | 97 %, 738 | 50 %, 1230 | 6 %, 910 |
| Powell | 100 %, 310 | 78 %, 669 | 53 %, 1107 | 38 %, 2714 | 25 %, 13264 |
| SLSQP | 100 %, 76 | 97 %, 211 | 97 %, 579 | 97 %, 2639 | 84 %, 6556 |
| CG | 100 %, 522 | 78 %, 1221 | 75 %, 3036 | 69 %, 9656 | 53 %, 22422 |
| TNC | 78 %, 910 | 47 %, 3652 | 28 %, 9940 | 16 %, 35598 | 9 %, 58176 |
| COBYLA | 69 %, 406 | 56 %, 802 | 72 %, 2120 | 47 %, 1404 | 25 %, 3082 |
| `least_squares` trf, `x_scale="jac"` | 100 %, 28 | 100 %, 60 | 96 %, 105 | 100 %, 278 | 100 %, 606 |
| lmfit | 100 %, 23 | 100 %, 48 | 100 %, 96 | 100 %, 208 | 100 %, 509 |

**Exact gradient**

| Method | 5 | 10 | 20 | 50 | 100 |
|---|---:|---:|---:|---:|---:|
| MIGRAD, strategy 0 | 100 %, 36 | 100 %, 66 | 100 %, 111 | 97 %, 239 | 91 %, 420 |
| MIGRAD, strategy 1 | 100 %, 84 | 100 %, 190 | 100 %, 462 | 97 %, 1867 | 97 %, 6199 |
| BFGS | 100 %, 36 | 100 %, 56 | 100 %, 90 | 100 %, 176 | 100 %, 327 |
| L-BFGS-B | 100 %, 47 | 94 %, 74 | 100 %, 113 | 94 %, 114 | 91 %, 138 |
| SLSQP | 100 %, 32 | 97 %, 58 | 97 %, 102 | 97 %, 191 | 88 %, 298 |
| trust-constr | 97 %, 66 | 97 %, 114 | 100 %, 218 | 91 %, 250 | 84 %, 376 |
| CG | 100 %, 101 | 97 %, 310 | 100 %, 363 | 97 %, 463 | 94 %, 519 |
| TNC | 100 %, 67 | 100 %, 102 | 100 %, 150 | 97 %, 216 | 100 %, 259 |
| Newton-CG with Hessian | 100 %, 22 | 97 %, 26 | 97 %, 28 | 100 %, 32 | 100 %, 34 |
| trust-exact with Hessian | 100 %, 12 | 100 %, 13 | 100 %, 14 | 100 %, 14 | 100 %, 16 |
| `least_squares` trf, `x_scale="jac"` | 100 %, 10 | 100 %, 10 | 100 %, 10 | 100 %, 11 | 100 %, 12 |
| lmfit | 100 %, 12 | 100 %, 13 | 100 %, 14 | 100 %, 13 | 100 %, 15 |

With a gradient, the calls are values plus gradients. MIGRAD with strategy 1 then still needs 6199 calls for 100 parameters, because HESSE does not use the gradient.

## Scaling, noise and limits

Entries: solved / success reported but wrong.

**Ratio of the units of two parameters**, 40 fits each, 5 and 10 parameters

| Method | 1 | 100 | 10,000 | 1,000,000 |
|---|---:|---:|---:|---:|
| MIGRAD, strategy 1 | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| BFGS | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 98 % / 0 % |
| Nelder-Mead | 95 % / 5 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| Powell | 90 % / 10 % | 90 % / 10 % | 90 % / 10 % | 88 % / 12 % |
| SLSQP | 100 % / 0 % | 100 % / 0 % | 82 % / 18 % | 65 % / 35 % |
| L-BFGS-B | 100 % / 0 % | 100 % / 0 % | 40 % / 55 % | 0 % / 100 % |
| L-BFGS-B, divided by start | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| trust-constr | 100 % / 0 % | 100 % / 0 % | 90 % / 10 % | 8 % / 78 % |
| trust-constr, divided by start | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| COBYQA | 100 % / 0 % | 98 % / 0 % | 42 % / 5 % | 12 % / 35 % |
| COBYQA, divided by start | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| TNC | 62 % / 22 % | 42 % / 32 % | 18 % / 60 % | 20 % / 52 % |
| CG | 98 % / 0 % | 48 % / 0 % | 10 % / 0 % | 0 % / 0 % |
| COBYLA | 65 % / 18 % | 8 % / 48 % | 0 % / 95 % | 0 % / 100 % |
| `least_squares` trf | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| lmfit | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |

**Relative noise of the function**, 64 fits each

| Method | none | 1e-10 | 1e-6 |
|---|---:|---:|---:|
| MIGRAD, strategy 1 | 100 % / 0 % | 100 % / 0 % | 66 % / 0 % |
| MIGRAD, strategy 1, noise known |  | 100 % / 0 % | 98 % / 2 % |
| COBYQA | 100 % / 0 % | 100 % / 0 % | 98 % / 2 % |
| Powell | 89 % / 11 % | 89 % / 11 % | 91 % / 9 % |
| Nelder-Mead | 88 % / 12 % | 88 % / 12 % | 62 % / 11 % |
| BFGS | 100 % / 0 % | 23 % / 0 % | 0 % / 0 % |
| BFGS, noise known |  | 98 % / 0 % | 33 % / 0 % |
| L-BFGS-B | 97 % / 3 % | 17 % / 81 % | 0 % / 12 % |
| L-BFGS-B, noise known |  | 97 % / 3 % | 34 % / 6 % |
| SLSQP | 98 % / 2 % | 27 % / 73 % | 0 % / 73 % |
| SLSQP, noise known |  | 95 % / 5 % | 41 % / 59 % |
| trust-constr | 95 % / 5 % | 38 % / 62 % | 0 % / 100 % |
| trust-constr, noise known |  | 94 % / 6 % | 36 % / 64 % |
| CG | 89 % / 0 % | 25 % / 0 % | 0 % / 0 % |
| TNC | 62 % / 22 % | 0 % / 77 % | 0 % / 75 % |
| COBYLA | 62 % / 19 % | 59 % / 20 % | 34 % / 58 % |
| `least_squares` trf | 100 % / 0 % | 56 % / 44 % | 0 % / 100 % |
| `least_squares` trf, noise known |  | 100 % / 0 % | 81 % / 19 % |
| lmfit | 100 % / 0 % | 100 % / 0 % | 17 % / 83 % |
| lmfit, noise known |  | 100 % / 0 % | 90 % / 10 % |

The function values at the minimum are between 33 and 550 here. The effect of noise depends on that size: in a separate check with 40 fits and a relative noise of 1e-10, BFGS, L-BFGS-B and SLSQP solved all fits for a value of 1 or 10 at the minimum, 5, 0 and 9 for a value of 100, and none from 300 on. MIGRAD solved all 40 at every size. Script: `noise_and_value.py`.

The noise is a relative error of the function, always the same at the same point. "Noise known": `Minuit.precision`, or a step for the numerical derivatives of sqrt(noise). The latter needs `jac="2-point"` together with `finite_diff_rel_step`. With `jac=None` SciPy ignores this option.

**Limits**, 48 fits each, 5 to 20 parameters

| Method | minimum inside | start near a limit | start on a limit | minimum at a limit |
|---|---:|---:|---:|---:|
| MIGRAD, strategy 1 | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| L-BFGS-B | 100 % / 0 % | 98 % / 2 % | 98 % / 2 % | 100 % / 0 % |
| SLSQP | 100 % / 0 % | 98 % / 2 % | 98 % / 2 % | 100 % / 0 % |
| trust-constr | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 88 % / 0 % |
| COBYQA | 94 % / 0 % | 94 % / 0 % | 98 % / 0 % | 100 % / 0 % |
| Nelder-Mead | 77 % / 19 % | 58 % / 35 % | 23 % / 75 % | 56 % / 17 % |
| Powell | 77 % / 23 % | 81 % / 19 % | 83 % / 17 % | 52 % / 48 % |
| TNC | 54 % / 31 % | 50 % / 21 % | 52 % / 17 % | 71 % / 10 % |
| COBYLA | 62 % / 12 % | 58 % / 10 % | 56 % / 8 % | 71 % / 8 % |
| `least_squares` trf | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % | 100 % / 0 % |
| lmfit | 100 % / 0 % | 100 % / 0 % | 69 % / 31 % | 100 % / 0 % |

## Typical fits

Solved, median calls and milliseconds on macOS arm64, 10 data sets each, with limits, start off by up to 20 %. Written with the cost functions of iminuit.

| Method | least squares, 100 points | 10,000 points | histogram, 50 bins, 10,000 events | unbinned, 1000 events | 100,000 events |
|---|---:|---:|---:|---:|---:|
| MIGRAD, strategy 0 | 100 %, 104, 1.0 ms | 100 %, 113, 6.6 ms | 100 %, 92, 1.9 ms | 100 %, 70, 1.6 ms | 100 %, 78, 81 ms |
| MIGRAD, strategy 1 | 100 %, 136, 1.3 ms | 100 %, 144, 7.9 ms | 100 %, 126, 2.5 ms | 100 %, 98, 2.0 ms | 100 %, 108, 114 ms |
| SLSQP | 100 %, 81, 1.6 ms | 100 %, 104, 7.0 ms | 100 %, 220, 6.6 ms | 100 %, 72, 2.5 ms | 100 %, 94, 99 ms |
| L-BFGS-B | 100 %, 132, 2.6 ms | 100 %, 144, 10 ms | 50 %, 357, 11 ms | 100 %, 92, 3.1 ms | 100 %, 102, 105 ms |
| Nelder-Mead | 100 %, 306, 4.4 ms | 100 %, 289, 19 ms | 100 %, 431, 12 ms | 100 %, 202, 5.9 ms | 100 %, 208, 197 ms |
| Powell | 90 %, 392, 5.1 ms | 50 %, 424, 27 ms | 100 %, 372, 9.2 ms | 100 %, 160, 4.2 ms | 10 %, 159, 151 ms |
| trust-constr | 100 %, 480, 66 ms | 100 %, 687, 105 ms | 100 %, 1017, 140 ms | 100 %, 380, 76 ms | 100 %, 610, 725 ms |
| COBYQA | 100 %, 172, 107 ms | 100 %, 166, 113 ms | 90 %, 1997, 1319 ms | 100 %, 136, 87 ms | 100 %, 144, 260 ms |
| TNC | 100 %, 1464, 24 ms | 90 %, 1911, 134 ms | 10 %, 1407, 41 ms | 70 %, 628, 20 ms | 100 %, 892, 955 ms |
| COBYLA | 100 %, 1624, 696 ms | 0 %, 1662, 814 ms | 0 %, 333, 166 ms | 100 %, 694, 300 ms | 0 %, 658, 959 ms |
| `least_squares` trf, `x_scale="jac"` | 100 %, 36, 1.0 ms | 100 %, 36, 5.6 ms | 100 %, 42, 1.7 ms |  |  |
| lmfit | 100 %, 40, 1.0 ms | 100 %, 37, 4.9 ms | 100 %, 43, 1.8 ms |  |  |

**Time in the solver for each call**, in microseconds:

| Method | 2 parameters | 10 | 50 |
|---|---:|---:|---:|
| MIGRAD, strategy 1 | 1.3 | 0.9 | 0.9 |
| Nelder-Mead | 5.5 | 6.7 | 10 |
| Powell | 4.0 | 3.9 | 3.7 |
| L-BFGS-B | 16 | 7.4 | 4.6 |
| BFGS | 24 | 9.5 | 5.6 |
| SLSQP | 16 | 7.7 | 4.9 |
| TNC | 13 | 6.3 | 4.3 |
| trust-constr | 176 | 61 | 20 |
| COBYLA | 404 | 550 | 1197 |
| COBYQA | 536 | 710 | 3077 |
| `least_squares` lm | 15 | 7.7 | 6.5 |
| `least_squares` trf | 30 | 13 | 11 |
| lmfit | 12 | 10 | 19 |

## Through `Minuit.scipy`

The same 620 fits. iminuit compares the result with its own estimate of the distance to the minimum.

| Method | Solved: SciPy | `Minuit.scipy` | Wrong, but success: SciPy | `valid`, strategy 1 | of these, stopped early |
|---|---:|---:|---:|---:|---:|
| Nelder-Mead | 81 % | 81 % | 17 % | 8 % | 2 % |
| trust-constr | 81 % | 81 % | 15 % | 8 % | 2 % |
| BFGS | 68 % | 68 % | 5 % | 11 % | 2 % |
| L-BFGS-B | 70 % | 70 % | 27 % | 8 % | 3 % |
| COBYQA | 68 % | 63 % | 18 % | 6 % | 2 % |
| Powell | 59 % | 59 % | 35 % | 3 % | 1 % |
| SLSQP | 63 % | 63 % | 32 % | 14 % | 5 % |
| CG | 50 % | 50 % | 4 % | 5 % | 1 % |
| TNC | 43 % | 41 % | 35 % | 3 % | 1 % |
| COBYLA | 17 % | 16 % | 49 % | 3 % | 1 % |

The wrapper finds the same minima. Its `valid` is more reliable than the success flag of SciPy, except for BFGS and CG, which report no success in half of the fits that they solve. Most of the wrong results that remain are other minima. COBYQA and TNC lose some fits.

