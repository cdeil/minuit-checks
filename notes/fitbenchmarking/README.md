# MINUIT in FitBenchmarking

[FitBenchmarking](https://github.com/fitbenchmarking/fitbenchmarking) runs about 25 fitting packages on the same problems and compares them. It supports MINUIT, but publishes no results. So we ran it: 225 fits of NIST regressions, neutron, muon, small-angle scattering and other data, with MINUIT, SciPy, lmfit and others. All runs are from 2 January 2027, with FitBenchmarking at commit `67bbc42`.

## Answer

- **As shipped, MIGRAD is within 1 % of the best cost in 146 of 225 fits.** SciPy's Levenberg-Marquardt (`lm`) reaches 184 of the 217 fits it can do, lmfit 177 of 222, SciPy `trf` 172 of 222, BFGS 158 of 220, L-BFGS-B 83 of 225.
- **Two changes to the setup of MINUIT give 176 of 225**, with the same median number of calls: a first step of 10 % of the *absolute* start value, and a tolerance relative to the size of the cost.
- **Least-squares methods need a quarter of the calls** (median 49, MIGRAD 197), because they use the residuals.
- **FUMILI**, the Gauss-Newton method of Minuit2, is better than MIGRAD on NIST with half the calls, and worse elsewhere (138 of 225). It fails when two parameters are exactly degenerate, as in most scattering models.
- **The tool has defects that change the ranking.** The worst: it rounds the parameters of all Mantid models to 6 digits, so numerical derivatives are wrong for every solver outside Mantid.

**Since the study** (2 January 2027, evening):

- Reported to FitBenchmarking: the first step and the repeated runs of the MINUIT controller ([#1869](https://github.com/fitbenchmarking/fitbenchmarking/pull/1869), [#1870](https://github.com/fitbenchmarking/fitbenchmarking/pull/1870)), the repeated runs of Bumps ([#1874](https://github.com/fitbenchmarking/fitbenchmarking/pull/1874)), the rounded parameters and the Jacobian of Mantid models ([#1871](https://github.com/fitbenchmarking/fitbenchmarking/issues/1871), [#1872](https://github.com/fitbenchmarking/fitbenchmarking/issues/1872)), and the pickle files ([#1873](https://github.com/fitbenchmarking/fitbenchmarking/issues/1873)).
- Prepared for Minuit2: [FUMILI with degenerate parameters](../../contributions/root-queue.md#fumili-degenerate-parameters), 35 in place of 12 of the 40 scattering fits within 1 %, and [a guard for NaN and infinity in MIGRAD](../../contributions/root-queue.md#migrad-nan-guard), with which all three Poisson fits reach the best cost.
- In review for iminuit: the documentation of the tolerance and of "valid" ([#1423](https://github.com/scikit-hep/iminuit/pull/1423)).

![Accuracy](accuracy-profile.png)

Share of the fits with a cost at most this far above the best one. The grey line is 1 %.

## What the tool does

| Question | Answer |
|---|---|
| Loop | problem, start, cost function, software, minimizer, Jacobian, Hessian |
| Cost | default `weighted_nlls`: sum of ((y - f) / e)². **Without errors in the data, e = sqrt(abs(y))**, so NIST is not fitted as NIST defines it. Errors below 1e-8 are set to 1e-8. Others: `nlls`, `hellinger_nlls`, `poisson` (half the deviance), `loglike_nlls`, `whitened_nlls` (with a covariance matrix) |
| Accuracy | the cost at the end, computed by the tool. The tables show it divided by the best of the row. There is no test for a statistical difference |
| Run time | mean of `num_runs` = 5 runs in a row. Tables show it divided by the fastest |
| Flag | 0 converged, 1 limit of calls or iterations, 2 not converged, 3 exception, 4 limits not supported, 5 result outside the limits, 6 time limit, 7 invalid options, 8 no confidence. For MINUIT, 0 means `Minuit.valid` |
| Derivatives | `best_available`: the Jacobian of the problem if there is one, otherwise two-point differences. A controller lists the minimizers that take it. The Minuit controller lists none |
| Limits | a list of (low, high) for each parameter. Only the crystal-field problems have them |
| Calls | what the package reports. Jacobian calls are not counted, and the model calls behind a numerical Jacobian are only counted by packages that do them inside |

**We counted every model call ourselves**, for all packages, with a small patch. Calls of an analytic Jacobian are counted apart. Calls inside Mantid's own minimizers are invisible for problems in the Mantid format.

## What we ran

| Set | Fits | Parameters | Points | Start value ≤ 0 | Needs |
|---|---:|---:|---:|---:|---|
| NIST | 50 | 2-9 | 6-250 | 10 | nothing |
| SAS: small-angle scattering | 40 | 2-9 | 49-255 | 40 | sasmodels |
| Neutron: peaks | 19 | 5-53 | 30-14168 | 19 | Mantid |
| Muon | 4 | 5-13 | 612-993 | 4 | Mantid |
| Synthetic: peaks, random starts | 31 | 4-6 | 50-61 | 8 | Mantid |
| Simple tests | 20 | 3-4 | 100-154 | 12 | Mantid for half |
| MultiFit: several data sets | 2 | 2-5 | 36-3724 | 2 | Mantid |
| Crystal field, with limits | 5 | 15 | 220 | 5 | Mantid |
| System tests: one model, 42 spectra | 42 | 4 | 592 | 42 | Mantid |
| Poisson counts, Poisson cost | 3 | 4-6 | 345-2001 | 2 | Mantid |
| Lattice QCD | 3 | 2 | 4-12 | 0 | gvar |
| Reflectivity | 6 | 4-10 | 172-191 | 0 | HOGBEN |

iminuit from the branch of [#1416](https://github.com/scikit-hep/iminuit/pull/1416) (version 2.34.0 with `Minuit.fumili`), SciPy 1.16.3, NumPy 2.1.3, lmfit 1.3.4, bumps 1.1.0, DFO-LS 1.6.5, NLopt 2.11.0, Mantid 7.0.0, Python 3.13, Linux x86-64. One run for each fit, at most 60 seconds.

**The Mantid sets were run twice.** The main tables use all digits of the parameters and numerical derivatives for every solver (`+exact` in the scripts, `exact` in the CSV). [Below](#the-mantid-sets-as-the-tool-runs-them) is the result without our change.

**Not run**

- CUTEst and SIF files (need pycutest), Horace and SpinW (MATLAB), inverse kinematics (SScanSS is not on PyPI), bundle adjustment (tens of thousands of parameters).
- Small-angle scattering with slow models: 16 of 60 problems, 2 to 40 ms for each call.
- `broad_peak`, 4 problems: sasmodels 1.0.12 has renamed its parameters, and the error ends the whole run.
- Data assimilation, 4 problems: at this commit the tool stops with `arrays used as indices must be of integer (or boolean) type`.
- Crystal field as the tool runs it: Mantid stops with `Function parameter index (24) out of range`.

## Results

Fits within 1 % of the best cost that any run found. Empty: not every fit could be run, mostly because the method has no limits or needs a sum of squares.

|  | NIST (50) | SAS (40) | Neutron (19) | Muon (4) | Synthetic (31) | Simple (20) | Multi (2) | Crystal (5) | System (42) | Poisson (3) | Lattice (3) | Reflect. (6) | All (225) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **MIGRAD as shipped** | 28 | 31 | 12 | 1 | 19 | 8 | 2 | 1 | 41 | 0 | 3 | 0 | 146 |
| steps 0.1 abs(start), 0.1 for zero | 28 | 31 | 17 | 2 | 19 | 9 | 2 | 2 | 42 | 0 | 3 | 0 | 155 |
| steps of iminuit | 28 | 32 | 15 | 2 | 18 | 9 | 2 | 1 | 42 | 0 | 3 | 0 | 152 |
| tol = 1e-7 | 35 | 31 | 16 | 2 | 21 | 11 | 2 | 1 | 41 | 0 | 3 | 0 | 163 |
| errordef = cost/ndf, 2nd MIGRAD | 38 | 32 | 15 | 1 | 19 | 14 | 2 | 3 | 41 | 0 | 3 | 1 | 169 |
| errordef repeated until stable | 39 | 31 | 12 | 1 | 19 | 16 | 2 | 1 | 41 | 0 | 3 | 1 | 166 |
| abs steps + tol = 1e-7 | 36 | 31 | 17 | 1 | 21 | 14 | 2 | 1 | 42 | 0 | 3 | 0 | 168 |
| **0.1 abs(start) + errordef repeated** | 39 | 31 | 17 | 2 | 19 | 18 | 2 | 2 | 42 | 0 | 3 | 1 | 176 |
| SIMPLEX as shipped | 8 | 19 | 1 | 0 | 1 | 0 | 0 | 0 | 42 | 1 | 1 | 0 | 73 |
| SIMPLEX, abs steps + tol | 30 | 29 | 3 | 3 | 10 | 6 | 1 | 0 | 42 | 1 | 3 | 0 | 128 |
| MIGRAD, LeastSquares | 28 | 31 | 17 | 2 | 19 | 9 | 2 | 3 | 42 | 0 | 3 | 0 | 156 |
| FUMILI | 40 | 14 | 15 | 1 | 8 | 10 | 2 | 0 | 42 | 0 | 3 | 0 | 135 |
| MIGRAD, LeastSquares, tol | 36 | 31 | 17 | 2 | 21 | 13 | 2 | 1 | 42 | 0 | 3 | 0 | 168 |
| FUMILI, tol = 1e-7 | 42 | 14 | 15 | 1 | 8 | 10 | 2 | 0 | 42 | 0 | 3 | 1 | 138 |
| FUMILI with our patches, scaled region, tol | 45 | 11 | 16 | 0 | 17 | 10 | 2 |  | 42 | 0 | 3 | 1 |  |
| lm-scipy (scipy_ls) | 46 | 35 | 17 | 1 | 19 | 16 | 2 |  | 42 |  | 3 | 3 |  |
| trf (scipy_ls) | 46 | 34 | 15 | 4 | 11 | 15 | 2 | 0 | 42 |  | 3 | 0 |  |
| dogbox (scipy_ls) | 47 | 14 | 14 | 3 | 9 | 15 | 2 | 0 | 42 |  | 3 | 0 |  |
| leastsq (lmfit) | 45 | 33 | 14 | 2 | 19 | 16 | 2 | 0 | 42 |  | 3 | 1 |  |
| least_squares (lmfit) | 47 | 33 | 12 | 3 | 8 | 15 | 2 | 0 | 42 |  | 3 | 0 |  |
| lm-bumps (bumps) | 45 | 33 | 17 | 2 | 20 | 16 | 2 | 1 | 42 |  | 3 | 4 |  |
| Levenberg-Marquardt (mantid) | 45 | 35 | 16 | 1 | 7 | 17 | 2 | 1 | 42 |  | 3 | 4 |  |
| dfols (dfo) | 26 | 30 | 11 | 4 | 9 | 12 | 2 | 0 | 38 |  | 3 | 2 |  |
| BFGS (scipy) | 38 | 31 | 16 | 2 | 14 | 10 | 2 |  | 40 | 2 | 3 | 0 |  |
| Powell (scipy) | 32 | 26 | 14 | 2 | 18 | 17 | 2 | 0 | 41 | 3 | 3 | 1 | 159 |
| Nelder-Mead (scipy) | 31 | 32 | 8 | 1 | 14 | 6 | 1 |  | 42 | 2 | 3 | 1 |  |
| trust-constr (scipy) | 34 | 28 | 8 | 4 | 7 | 12 | 0 | 0 | 39 | 3 | 3 | 0 | 138 |
| TNC (scipy) | 26 | 29 | 11 | 3 | 21 | 8 | 2 | 0 | 0 | 0 | 3 | 0 | 103 |
| L-BFGS-B (scipy) | 18 | 31 | 7 | 3 | 8 | 10 | 2 | 1 | 0 | 0 | 3 | 0 | 83 |
| CG (scipy) | 18 | 30 | 4 | 3 | 7 | 12 | 2 |  | 3 | 0 | 3 | 0 |  |
| SLSQP (scipy) | 10 | 23 | 5 | 1 | 7 | 7 | 2 | 0 | 0 | 1 | 0 | 0 | 56 |
| COBYLA (scipy) | 5 | 1 | 0 | 0 | 5 | 6 | 1 | 0 | 0 | 1 | 0 | 0 | 19 |

All sets together. **Solved**: less than 0.01 above the best, where 1 is the change for one standard error, with errors scaled to χ²/ndf = 1. **Time**: median of the time divided by the fastest valid fit of the problem.

|  | Fits | within 1 % | within 10 % | Solved | Valid | Valid, above 1 % | No result | Calls, median | Calls, all | Time |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **MIGRAD as shipped** | 225 | 146 | 166 | 130 | 196 | 55 | 5 | 197 | 89669 | 5.6 |
| steps 0.1 abs(start), 0.1 for zero | 225 | 155 | 170 | 141 | 199 | 50 | 5 | 175 | 88225 | 5.5 |
| steps of iminuit | 225 | 152 | 171 | 140 | 200 | 52 | 5 | 180 | 91059 | 5.5 |
| tol = 1e-7 | 225 | 163 | 175 | 150 | 171 | 22 | 4 | 228 | 127562 | 8.2 |
| errordef = cost/ndf, 2nd MIGRAD | 225 | 169 | 180 | 156 | 205 | 39 | 6 | 238 | 132093 | 6.8 |
| errordef repeated until stable | 225 | 166 | 180 | 153 | 195 | 34 | 5 | 210 | 111087 | 6.8 |
| abs steps + tol = 1e-7 | 225 | 168 | 180 | 161 | 171 | 17 | 5 | 202 | 134979 | 7.9 |
| **0.1 abs(start) + errordef repeated** | 225 | 176 | 185 | 164 | 198 | 28 | 5 | 199 | 109543 | 6.9 |
| SIMPLEX as shipped | 225 | 73 | 93 | 52 | 175 | 108 | 1 | 83 | 43169 | 2.5 |
| SIMPLEX, abs steps + tol | 225 | 128 | 138 | 119 | 149 | 46 | 1 | 287 | 113101 | 8.8 |
| MIGRAD, LeastSquares | 225 | 156 | 171 | 141 | 199 | 48 | 5 | 175 | 96044 | 6.3 |
| FUMILI | 225 | 135 | 140 | 133 | 144 | 15 | 7 | 93 | 58198 | 3.9 |
| MIGRAD, LeastSquares, tol | 225 | 168 | 181 | 161 | 173 | 20 | 4 | 198 | 142842 | 8.5 |
| FUMILI, tol = 1e-7 | 225 | 138 | 143 | 135 | 130 | 12 | 7 | 132 | 66053 | 4.8 |
| FUMILI with our patches, scaled region, tol | 220 | 147 | 159 | 142 | 143 | 15 | 7 | 122 | 47654 | 4.8 |
| lm-scipy (scipy_ls) | 217 | 184 | 189 | 177 | 211 | 27 | 1 | 49 | 41801 | 2.3 |
| trf (scipy_ls) | 222 | 172 | 186 | 162 | 215 | 44 | 1 | 49 | 43347 | 2.9 |
| dogbox (scipy_ls) | 222 | 149 | 152 | 142 | 187 | 39 | 0 | 48 | 159544 | 5.3 |
| leastsq (lmfit) | 222 | 177 | 178 | 170 | 209 | 32 | 11 | 46 | 94716 | 3.1 |
| least_squares (lmfit) | 222 | 165 | 176 | 156 | 209 | 44 | 13 | 49 | 46295 | 4.8 |
| lm-bumps (bumps) | 222 | 185 | 191 | 175 | 222 | 37 | 0 | 62 | 38608 | 7.1 |
| Levenberg-Marquardt (mantid) | 222 | 173 | 194 | 162 | 207 | 42 | 0 | 25 | 23830 | 2.5 |
| dfols (dfo) | 222 | 137 | 144 | 94 | 107 | 20 | 1 | 128 | 53000 | 25.3 |
| BFGS (scipy) | 220 | 158 | 174 | 149 | 88 | 33 | 2 | 234 | 121611 | 13.2 |
| Powell (scipy) | 225 | 159 | 179 | 137 | 221 | 62 | 4 | 392 | 148549 | 15.4 |
| Nelder-Mead (scipy) | 220 | 141 | 158 | 123 | 145 | 33 | 0 | 372 | 105068 | 13.2 |
| trust-constr (scipy) | 225 | 138 | 151 | 118 | 149 | 30 | 15 | 1499 | 1.74438e+06 | 286.7 |
| TNC (scipy) | 225 | 103 | 116 | 86 | 169 | 92 | 5 | 343 | 307208 | 15.6 |
| L-BFGS-B (scipy) | 225 | 83 | 93 | 70 | 220 | 137 | 1 | 154 | 102499 | 5.6 |
| CG (scipy) | 220 | 82 | 97 | 61 | 66 | 34 | 2 | 1162 | 697038 | 49.6 |
| SLSQP (scipy) | 225 | 56 | 73 | 53 | 144 | 89 | 5 | 63 | 67224 | 3.3 |
| COBYLA (scipy) | 225 | 19 | 34 | 8 | 142 | 132 | 0 | 78 | 54413 | 29.3 |

The sets have different weight: the 42 system tests are one easy problem. No method converges to the best known value for the peak fit with 53 parameters in 60 seconds. Mantid's calls are too low, see above.

![Share and calls](share-and-calls.png)

Without the Poisson set. Blue: MINUIT, grey: others.

### With an analytic Jacobian (NIST)

|  | within 1 % | Valid | Calls, median | Jacobians, median | Time |
|---|---:|---:|---:|---:|---:|
| **MIGRAD as shipped** | 28 | 47 | 230 | 0 | 4.9 |
| analytic gradient | 28 | 48 | 138 | 10 | 4 |
| **0.1 abs(start) + errordef repeated** | 39 | 46 | 294 | 0 | 6.9 |
| abs steps + errordef + gradient | 39 | 49 | 190 | 13 | 5.3 |
| FUMILI, tol = 1e-7 | 42 | 45 | 120 | 0 | 4 |
| FUMILI + gradient, tol = 1e-7 | 43 | 45 | 63 | 9 | 3.4 |

The gradient does not improve the result. It saves 40 % of the model calls, for 10 Jacobians.

### NIST without errors

With `nlls`, as NIST defines it, MIGRAD as shipped gets 35 of 50, with both changes 37, FUMILI 43, `lm` and `trf` 48.

## The setup of MINUIT

**First steps.** The controller uses 10 % of the start value, and 1e-12 if that is smaller. So every start value that is zero *or negative* gets 1e-12. 144 of the 225 fits have one. With `0.1 * abs(start)`, and 0.1 for zero, the Neutron set goes from 12 to 17 of 19. In the other sets it matters little.

**Tolerance.** MIGRAD stops when it expects to be less than 2e-4 `errordef` above the minimum. That suits a χ² with real errors. A sum of squares in other units can be 1e-10 in total. 10 of the 50 NIST fits, 12 of 20 simple tests and all 6 reflectivity fits have a best cost below 2e-4.

| Way | Within 1 % | Valid | |
|---|---:|---:|---|
| `tol = 1e-7` | 163 | 171 | asks for more than the rounding of a large cost allows, so good fits become invalid |
| `errordef` = cost / (points - parameters), then MIGRAD again | 169 | 205 | one repetition |
| the same until `errordef` changes by less than a factor of 2 | 166 | 195 | |
| the last one with better steps | **176** | 198 | **recommended** |

The second way is also right for the errors: it is the usual scaling when the errors of the data are unknown.

**Run five times.** With the default `num_runs = 5` the controller calls `migrad()` five times on the same object. Each run starts where the last one ended. On NIST this gives 36 in place of 28 fits within 1 %, and a mean time of 0.45 of the first run. SIMPLEX, and `amoeba` and `lm` of bumps, have the same problem. SciPy, lmfit, DFO-LS and Mantid start again each time. All other tables here use one run.

### Why MIGRAD loses

79 of 225 fits are not within 1 % as shipped.

| Cause | Fits | Example |
|---|---:|---|
| Stops early | 43 | NIST Misra1c: 0.001025 after 100 calls, best 0.000879. With `tol = 1e-7` right after 119 calls |
| of these, a better first step alone is enough too | 7 | WISH peak 7: χ² 3.3e7 after 152 calls, 5.6e6 with better steps after 205 |
| of these, better with our settings, but not within 1 % | 13 | NIST Lanczos1: the data are exact, the best cost is 1.5e-25 |
| First step | 5 | Spectrum 41: χ² 8041 after 97 calls, 1243 with better steps |
| Limit of calls, or invalid | 15 | Muon EMU 67068, 13 parameters: 1472 at the limit of 2348 calls, best 806. With 20000 calls and better steps right after 7108 |
| Another minimum, or a flat region | 12 | Synthetic Gaussian, start 3: χ² 120, best 43.7. `lm` ends at 114, BFGS at 122 |
| NaN parameters | 3 | all Poisson fits, [see below](#minuit) |
| Time limit | 1 | the peak fit with 53 parameters |

The assignment is by experiment: "stops early" means that a stricter tolerance with the same steps solves it or gets closer.

## The Mantid sets as the tool runs them

Fits within 1 %:

|  | Neutron (19) | Muon (4) | Synthetic (31) | Simple (20) | System (42) |
|---|---:|---:|---:|---:|---:|
| **MIGRAD as shipped** | 12 | 0 | 14 | 5 | 40 |
| steps 0.1 abs(start), 0.1 for zero | 13 | 2 | 12 | 7 | 41 |
| **0.1 abs(start) + errordef repeated** | 13 | 2 | 12 | 13 | 41 |
| FUMILI, tol = 1e-7 | 0 | 0 | 0 | 4 | 0 |
| lm-scipy (scipy_ls) | 5 | 3 | 0 | 14 | 42 |
| trf (scipy_ls) | 3 | 4 | 0 | 13 | 42 |
| leastsq (lmfit) | 14 | 2 | 21 | 14 | 42 |
| BFGS (scipy) | 2 | 2 | 0 | 9 | 12 |
| Powell (scipy) | 13 | 2 | 18 | 13 | 41 |
| Levenberg-Marquardt (mantid) | 16 | 1 | 7 | 15 | 42 |

- **Parameters are rounded to 6 digits.** Mantid's Python call passes the function as text, and the text has 6 digits. A change of 1e-8, as SciPy uses for derivatives, disappears. Example: for a parameter of 5986.00598612345 the model is computed with 5986.01.
- **Mantid's Jacobian is wrong for peaks.** For a Gaussian the derivative for the width has the wrong sign. A comment in the source of the tool says that Gaussians are wrong. `best_available` hands it to SciPy.
- Both together explain 0 of 31 synthetic fits for `lm` of SciPy, and 19 of 31 with our change.

Other defects we met: more than 64 kB of output during a fit hangs the run, unless `external_output: debug` is set, because nobody reads the pipe. The tool's own warnings in Poisson fits are enough. The name `scipy-leastsq` is unknown to bumps 1.1.0. `LN_COBYLA` of NLopt ran for minutes past the time limit. Nelder-Mead of lmfit does not run with the Poisson cost.

## What can be improved

We looked at each fit where the other side wins. The IDs are from our [contribution log](../../contributions/README.md). Counts are from the CSV, the traces of single fits from [trace.py](trace.py).

### MINUIT

MIGRAD with the recommended setup still loses 26 of 217 least-squares fits to `lm`, `trf` or lmfit.

| Why | Fits | Example | Kind |
|---|---:|---|---|
| Narrow valley, less than 2e-4 above the best | 9 | NIST Bennett5, start 2: MIGRAD expects to be 1e-9 above the minimum and is 6e-7 above | inherent: MIGRAD learns the second derivatives, `lm` has them from the residuals |
| Limit of calls | 9 | NIST MGH10, start 1: 3 parameters, at 1e4 times the best cost after 708 calls. With 20000 calls three of the nine are solved | setting |
| Flat region or another minimum, valid | 6 | NIST MGH17, start 1: valid at 830 times the best cost. The smallest curvature is 1e-8 of the largest, and `Minuit.accurate` is False | in part a setting: check `accurate` |
| First step onto a plateau, invalid | 1 | NIST Rat43, start 1: one parameter goes from 10 to -76 within 36 calls. There the model is constant, and MIGRAD cannot return | missing: a limit for the step length |
| NaN from the model | 1 | Muon HIFI 116891: the model is NaN at call 232, and the parameters are NaN from then on | defect, known (R32). With our patch the fit ends within 0.2 % of the best |

**An infinite cost makes MIGRAD call the function with NaN parameters** ([inf_cost.py](inf_cost.py)). Many people return infinity where the model is not defined, for example for a negative rate. If a derivative step or a trial step lands there, the next point is NaN. iminuit often recovers, in this example after 548 in place of 294 calls. If the model raises an error for NaN, as Mantid does, the fit is lost: this is what happens in all three Poisson fits. R32 covers NaN in the line search, but not infinity, and not the derivatives. In the code: `MnLineSearch.cxx` and `Numerical2PGradientCalculator.cxx`. **New.**

**FUMILI never leaves the start if two parameters are exactly degenerate** ([fumili_degenerate.py](fumili_degenerate.py)). For `a * b * exp(-x / tau) + c` MIGRAD and `lm` find the minimum, FUMILI stays at the start. The matrix of second derivatives cannot be inverted, and the code goes on with an unusable one (`FumiliErrorUpdator.cxx`). `lm` adds a term to the diagonal. Of 28 scattering fits with a scale and a contrast FUMILI solves 2, of the 12 others all. It reports these fits as invalid. **New.**

**The trust region of FUMILI depends on the units** (R40, known). With our patch for the scaled region, and the patches R32, R56, R57 and R81, FUMILI solves 45 in place of 42 NIST fits, and 17 in place of 8 synthetic ones. Small-angle scattering and muons get worse (11 in place of 14, 0 in place of 1).

What did not help: strategy 2, and FUMILI followed by MIGRAD where it fails, compared with MIGRAD alone.

### SciPy and lmfit

| Who | What | Kind |
|---|---|---|
| `trf` | the default `x_scale=1` depends on the units. Small-angle sphere: 1.0e7, with `x_scale="jac"` 239.1, the best value | setting, known |
| `dogbox` | fails on the degenerate scattering models too: 14 of 40 | inherent or a defect, not looked into |
| L-BFGS-B | reports success above 1 % in 137 of 225 fits. Its tolerance is relative to the cost, and it does not scale the parameters | setting, known |
| lmfit `leastsq` | the same Fortran code as `lm`, but other results in 13 fits. lmfit wins 3, SciPy 10. lmfit stops with an error when the model returns NaN (10 fits), SciPy goes on | setting (`nan_policy`) |
| `lm`, `trf` | both lose 7 fits that MIGRAD solves, 5 of them from bad starts of peaks | inherent |

### Ranked list

| | What | For whom | Evidence | Effort |
|---:|---|---|---|---|
| 1 | FUMILI with degenerate parameters: damp or use a pseudo-inverse | everyone who uses FUMILI, before it is announced | 26 of 28 scattering fits fail | medium |
| 2 | MIGRAD: step back from infinity as from NaN, also in derivatives (extends R32) | Poisson fits and models with a limited domain | 3 Poisson fits lost here, and 1 muon fit to NaN. Twice the calls in the example | small to medium |
| 3 | Document the tolerance for sums of squares without errors, with `errordef` = cost/ndf | users without errors on the data | 146 to 166 fits, with better steps 176 | small |
| 4 | Scaled trust region for FUMILI, perhaps as default (R40) | parameters of different size | of 217 fits 17 won and 8 lost, together with the patches R32, R56, R57, R81 | small, needs more tests |
| 5 | Say more clearly that `valid` with `accurate` False needs a look | everyone | 11 of the 19 valid but wrong NIST fits, as shipped, have `accurate` False | small |
| 6 | Start MIGRAD with the Gauss-Newton matrix if the cost is a sum of squares | fits with `LeastSquares` | idea, not tested. Would address narrow valleys | medium |
| 7 | Limit the length of the first MIGRAD step | bad starts | 1 fit here | large, can lose fits |
| 8 | A hint when the call limit is reached: how to raise it | 10 or more parameters | 3 of 9 solved with more calls | small |

## Compared with our own collections

| | FitBenchmarking | [Typical fits](../scipy/benchmark/README.md) | [Published problems](../scipy/collections/README.md) |
|---|---|---|---|
| Size here | 225 fits | 620 fits from 87 problems | 463 problems |
| Kind | least squares, 3 Poisson fits | least squares and likelihoods | least squares and general functions |
| Data | measured, or simulated from real models | measured and simulated | mostly mathematical |
| Limits | 5 fits | 266 fits | 238 fits |
| Starts | one or two, 31 random | near to far | published, and moved |
| Scale of the cost | any, from 1e-25 to 1e7 | χ² or likelihood | general functions scaled |
| Measured | cost ratio, time | distance in standard errors, calls, validity, errors | distance, calls, validity |
| MIGRAD | 65 % as shipped, 78 % set up well (1 %) | 83 % without, 92 % with limits | 75 % and 57 % (least squares) |
| Best SciPy method | 85 % `lm` | 86 % and 95 % `trf` scaled | 87 % and 80 % `trf` |

The measures differ, so the percentages compare methods within a column only.

- **Only there:** real instrument models with numerical integration, slow models, exact degeneracies, costs of any size, several data sets with shared parameters, and about 20 more packages.
- **Only here:** likelihoods, limits, known errors of the parameters, noise, calls counted by us, and the question whether "valid" is true. FitBenchmarking does not check uncertainties at all.

**Test cases we could contribute**, from reading the format documentation. The `lsqfit` format takes any Python function: a definition file, a data file, and a module with the model, optionally with a Jacobian and limits.

| Cases | Why | Work |
|---|---|---|
| Histograms with Poisson counts: peak on a background, yields, exponentials | the tool has 3 Poisson problems | small: one generator for all files |
| The same with limits, some with the minimum at a limit | the tool has 5 such fits | small |
| Moré-Wild problems | standard set, no Mantid needed | small. They need a column of errors equal to 1, as the data are zero |
| The neutron and muon fits in NumPy | run without Mantid and without the rounding | small |
| Unbinned likelihoods | not possible, each cost needs y values | |

## A fair setup of MINUIT, draft

| Change in the controller | Effect | Patch |
|---|---|---|
| First step `0.1 * abs(start)`, 0.1 for zero | 146 to 155 | `steps-abs` |
| `errordef` = cost/ndf, repeat until stable, for least squares | 146 to 166, both together 176 | `abs-loop` |
| `errordef = 0.5` for the Poisson cost, which is half the deviance | not measured | |
| Pass the analytic Jacobian | 230 to 138 calls on NIST | `grad` |
| Start each of the `num_runs` from the start values | no more advantage from repeated runs | |
| Offer FUMILI after its release | 42 of 50 on NIST, but see above | `leastsq` |

Open questions: Should a benchmark run MIGRAD twice, or is that the task of the user? Should a fit that is 0.01 standard errors above the minimum count as worse? Which Jacobian is right for the Mantid problems?

## Limits of this study

- "Best" is the best of our own runs, so a better minimum may exist.
- Run times are from one run each, with up to six processes on the machine. Differences below a factor of 2 mean little.
- The random starts of one synthetic problem have no seed in the tool. We fixed it.
- FUMILI gets the residuals as the model and zeros as data. This is the same fit as data and model.
- The reflectivity models are Python pickle files from the repository of the tool, which run code when they are loaded.

## What was checked a second time

The runs above were made on Linux. The NIST runs were repeated on macOS arm64 with Python 3.14 and SciPy 1.18.1, from the scripts and patches of this folder:

| Fits within 1 % of the best cost, NIST (50) | Linux | macOS |
|---|---:|---:|
| MIGRAD as shipped | 28 | 28 |
| SIMPLEX as shipped | 8 | 8 |
| MIGRAD, 0.1 abs(start) + errordef repeated | 39 | 40 |
| MIGRAD, five runs in a row | 36 | 36 |
| FUMILI, tol = 1e-7 | 42 | 43 |
| `lm`, `trf`, `dogbox` of SciPy | 46, 46, 47 | 46, 46, 47 |
| lmfit `leastsq` | 45 | 45 |
| BFGS, L-BFGS-B, Nelder-Mead | 38, 18, 31 | 38, 17, 31 |

The median numbers of calls agree as well, except for BFGS (88 and 119). [fumili_degenerate.py](fumili_degenerate.py) and [inf_cost.py](inf_cost.py) give the same output on macOS. The sentences about the source of the tool (the comment on Gaussians, the repeated runs) were read in the source.

**The two Mantid defects were repeated** in a new install of Mantid 7.0.0 on Linux. A parameter of 5986.004 is evaluated as 5986, and 5986.006 as 5986.01. For a Gaussian with height 2, centre 1 and width 0.5 Mantid returns -0.607 at x = 0.5 for the width, the derivative is 2.426. With the tool as it is, `lm` of SciPy ends within 1 % of the best cost in 0 of the 16 synthetic Gaussian fits, with the Jacobian of Mantid and with a numerical one. Levenberg-Marquardt of Mantid and `leastsq` of lmfit do in 13.

**Not repeated:** the other results of the Mantid sets, and the sets with sasmodels, gvar and HOGBEN.

## How to run it

```sh
git clone https://github.com/fitbenchmarking/fitbenchmarking && git -C fitbenchmarking checkout 67bbc42
mamba create -p env -c mantid -c conda-forge mantid=7.0.0
uv pip install --python env/bin/python docutils tqdm plotly pandas lxml jinja2 configparser codecarbon dash \
  dash_bootstrap_components lmfit emcee bumps DFO-LS nlopt sasmodels==1.0.12 lsqfit gvar HOGBEN
# and iminuit from the branch of #1416
export FB=$PWD/fitbenchmarking PY=$PWD/env/bin/python T=$PWD/work; mkdir -p $T
bash run.sh NIST shipped; bash run.sh Neutron+exact abs-loop     # bash run.sh <set> <variant>
python collect.py $T/records results.csv
python analyse.py results.csv.gz .                               # all tables and figures
```

In `~/.mantid/Mantid.user.properties` set `logging.loggers.root.level=error` and `usagereports.enabled=0`. Mantid's warnings slow the fits down a lot, and it sends usage reports by default.

| File | What |
|---|---|
| `patches/` | the variants of the Minuit controller, `count-calls.patch` (our counter), `mantid-precision.patch` (all digits). Made by `make_patches.py` |
| `*.ini` | options. `all.ini` for NIST and the simple tests, `main.ini` without the less common methods for the others |
| `results.csv.gz` | one row for each fit and setting. `variant` is the patch, `mode` is `tool` or `exact` |
| `inf_cost.py`, `fumili_degenerate.py` | the two new defects, without FitBenchmarking. They need an iminuit with `Minuit.fumili` for the second |
| `trace.py`, `mantid_digits.py` | follow one fit call by call, and show the rounding in Mantid |

The variants `fixed` and `fixed-trs` need a build of iminuit with the patches of the log in `$T/lib-fixed` and `$T/lib-trs`.
