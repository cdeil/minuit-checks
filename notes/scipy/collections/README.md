# Test problems for minimizers that already exist

Others have collected hundreds of problems to test minimizers. We looked for them, and made five collections usable from Python in one form. No published comparison includes MINUIT, SciPy and least-squares solvers on a large set of fits.

- [HANDOVER.md](HANDOVER.md): how to use the loader
- [testsets.py](testsets.py): the loader, [fetch.sh](fetch.sh): download, [verify.py](verify.py): the checks, [references.json](references.json): best known minima

## What can be used now

463 problems from 487 that load. 18 are left out as copies, 6 because they could not be confirmed.

| Name in the loader | Problems used | Least squares | With limits | Parameters | Minimum as published | Lower one found | Not reached |
|---|---:|---:|---:|---:|---:|---:|---:|
| `cutest-lsq` | 190 | 183 | 64 | 1 to 40 | 93 | 4 | 11 |
| `cutest-general` | 151 | 18 | 65 | 1 to 50 | 48 | 8 | 6 |
| `more-wild` | 53 | 53 | 0 | 2 to 12 | 51 | 1 | 1 |
| `cartis-roberts` | 52 | 52 | 5 | 25 to 120 | 49 | 3 | 0 |
| `neutron-muon` | 17 | 17 | 0 | 5 to 13 | none published | | |

The last three columns count before the copies are removed. Many problems of CUTEst have no published minimum.

"Confirmed" means: the gradient and the derivatives of the residuals agree with numerical ones, the squares of the residuals add up to the value, and several solvers find a minimum that does not improve any more. "Lower one found" and "Not reached" compare with the minimum published in the collection.

Independent checks:

- The start values of all 53 More-Wild and 52 Cartis-Roberts problems agree with the [published table](https://arxiv.org/abs/1710.11005).
- 49 published solutions of More-Wild give the published minimum.
- Of 26 NIST problems in CUTEst, 23 give the certified sum of squares at the certified solution. The others are explained [below](#errors-in-the-collections).

## Collections

| Collection | Problems | Kind | Licence | From Python | MINUIT run on it? |
|---|---|---|---|---|---|
| [CUTEst](https://github.com/ralna/CUTEst) | more than 1000 | all kinds, with derivatives | BSD-3 | [S2MPJ](https://github.com/GrattonToint/S2MPJ) ([paper](https://arxiv.org/abs/2407.07812)), plain Python. [pycutest](https://github.com/jfowkes/pycutest) is faster, but GPL-3, needs Fortran, and does not run on Windows | none found |
| [Moré-Garbow-Hillstrom](https://doi.org/10.1145/355934.355936) | 34 in NLSProblems.jl | least squares | | most are in CUTEst | part of our earlier set |
| [Moré-Wild](https://github.com/POptUS/BenDFO) | 53, from 22 functions | least squares, 2 to 12 parameters, also with noise | BSD-3 | yes. Also in SciPy's benchmarks and in optimagic | none found |
| [Cartis-Roberts](https://arxiv.org/abs/1710.11005) | 60 | least squares, 25 to 120 parameters | as CUTEst | 52 in S2MPJ; all in [optimagic](https://github.com/optimagic-dev/optimagic) (MIT), with errors | none found |
| [NIST StRD](https://www.itl.nist.gov/div898/strd/nls/nls_main.shtml) | 27, two starts each | least squares, real data, certified errors | US government | data files | yes, [by us](https://github.com/cdeil/minuit-checks/blob/main/notes/fumili.md) |
| [FitBenchmarking](https://github.com/fitbenchmarking/fitbenchmarking) | about 270 | real data: neutrons, muons, small-angle scattering | BSD-3 | many need Mantid, SasView or MATLAB for the model | supported, no published result |
| [Hock-Schittkowski](https://klaus-schittkowski.de/test_problems.pdf) | 306 | mostly with constraints | not stated | those with only limits are in CUTEst | none found |
| [NLSProblems.jl](https://github.com/JuliaSmoothOptimizers/NLSProblems.jl), [OptimizationProblems.jl](https://github.com/JuliaSmoothOptimizers/OptimizationProblems.jl) | about 150 and 370 | both kinds | MPL-2 | Julia only, large overlap with CUTEst | none found |
| [COCO / BBOB](https://github.com/numbbo/coco) | 24 functions | global, many minima | BSD-3 | yes | no. The [archive](http://coco-platform.org/testsuites/bbob/data-archive.html) has ten SciPy solvers |
| CEC 2014 to 2022 | 10 to 30 per year | global, limits | not checked | [Minion](https://github.com/khoirulmuzakka/Minion) | yes, see below |
| [MINPACK-2](https://www.osti.gov/biblio/35793) | | large, from physics | not stated | Fortran | none found |
| [PEtab benchmark models](https://github.com/Benchmarking-Initiative/Benchmark-Models-PEtab) | 35 | differential equations in biology, real data | BSD-3, models may differ | needs a simulator | none found |

Ceres and GSL test with the NIST and Moré-Garbow-Hillstrom problems.

## Comparisons that exist

| Source | What | Result |
|---|---|---|
| [iminuit documentation](https://scikit-hep.org/iminuit/benchmark.html) | MINUIT, SciPy, NLopt, one function with 1 to 100 parameters | Powell and CG need the fewest calls. MINUIT is average |
| [Talk by the ROOT team, 2024](https://indico.cern.ch/event/1388327/contributions/5900878/attachments/2835675/4955370/Minuit2_APR2024.pdf) | one histogram fit with 7 parameters, 1000 times | Fumili2 is good, MINUIT better than SciPy. TNC without gradient fails in more than 80 % |
| [FastFit, 2026](https://arxiv.org/abs/2610.35927) | MIGRAD and BFGS on two decay models, with gradient | some BFGS variants are about ten times faster. SciPy is not included |
| [Minion](https://github.com/khoirulmuzakka/Minion/blob/main/docs/source/l_bfgs_b.ipynb) | CEC 2017 with 10 parameters, one run each | without noise a draw: MIGRAD lower in 11 cases, L-BFGS-B of SciPy in 13. MIGRAD needs twice the calls (median 1321 and 627). With relative noise of 1e-10 to 1e-2, MIGRAD is lower in 5 to 30 of 30 cases, SciPy in at most 6 |
| [SciPy on BBOB, 2019](https://inria.hal.science/hal-02160099) | eight local SciPy methods, 24 functions | SLSQP is best for small budgets, L-BFGS-B for large ones |
| [SciPy's own benchmarks](https://github.com/scipy/scipy/tree/main/benchmarks) | More-Wild, ten least-squares problems, a few functions | the [results page](https://pv.github.io/scipy-bench/) stops in May 2022 |
| [20 models in biology, 2019](https://doi.org/10.1093/bioinformatics/btz020) | MATLAB, 1000 starts per model | trust region beats interior point in 18 of 20. Fitting the logarithm of positive parameters helps |
| [FitBenchmarking](https://doi.org/10.21105/joss.03127) | a tool for about 25 packages, with MINUIT, SciPy, lmfit, GSL, Ceres | we found no published tables. One [user](https://arxiv.org/abs/2605.00554) chose `leastsq` of SciPy for 24 muon data sets |
| R: [nls tools](https://journal.r-project.org/articles/RJ-2023-091/), [GSL](https://www.r-bloggers.com/2021/10/gsl-nonlinear-least-squares-fitting-in-r/amp/) | NIST and others | plain Gauss-Newton fails on all 8 hard NIST problems, Levenberg-Marquardt on about half |

We found no comparison for RooFit, zfit, pyhf, Gammapy, 3ML or XSPEC.

**FitBenchmarking gives MINUIT a first step of 1e-12 for some parameters.** Its controller sets the first step to 10 % of the start value, and to 1e-12 if the start value is zero *or negative*. This hurts where start values are zero. On its own neutron and muon data, where each fit has such a start value (models rewritten in NumPy, run with iminuit directly):

| First steps | Fits | At the lowest minimum | Calls, median |
|---|---:|---:|---:|
| default of iminuit | 17 | 12 | 181 |
| FitBenchmarking | 17 | 7 | 260 |
| 10 % of the absolute value, 0.1 for zero | 17 | 13 | 226 |

Reproduce with [fitbenchmarking_steps.py](fitbenchmarking_steps.py). Per problem: [fitbenchmarking_per_problem.py](fitbenchmarking_per_problem.py). Five of the nine WISH peaks end at a χ² up to 7 times higher.

A [small example](fitbenchmarking_example.py), a peak on a background that starts at zero, reaches the same minimum in 634 calls with this rule and in 180 with a step of 0.1.

**It does not hurt on NIST.** Run in FitBenchmarking itself (commit 67bbc42, 50 fits, MIGRAD) with three versions of the controller, the current rule is at the lowest χ² of the three in 48 fits, 10 % of the absolute value in 46, and the default of iminuit in 45. Ten of these fits have a negative start value, and none starts at zero.

## How to show results

- **Data profile** ([Moré and Wild](https://doi.org/10.1137/080724083)): share of the problems solved within a number of calls, in units of (parameters + 1). It does not change when a solver is added. Use this one.
- **Performance profile** ([Dolan and Moré](https://arxiv.org/abs/cs/0102001)): share solved within a multiple of the best solver. With more than two solvers it can [mislead](https://centaur.reading.ac.uk/74694/1/perform_toms.pdf), so draw it for pairs.
- **Solved**: usually the value has dropped by a share 1 - τ of the possible drop, with τ = 1e-5. This is not a good measure for fits: from a start at χ² = 1e9 it accepts a result 1e4 above the minimum. For fits, use the distance to the minimum in units of errordef.
- **NIST**: number of correct digits of the parameters. **FitBenchmarking**: χ² and run time divided by the best ones.

[OptiProfiler](https://pypi.org/project/optiprofiler/) makes such profiles from S2MPJ problems.

## Errors in the collections

Collections have errors, so check them before use.

| Where | Error |
|---|---|
| CUTEst `ROSZMAN1LS` | The arctangent has the wrong sign. The minimum is the same with the third parameter negated, but the NIST start is on the wrong side |
| CUTEst `DANWOODLS` | Wrong model, as its header says. Use `DANIWOODLS` |
| CUTEst `LANCZOS1LS` | Right, but the certified value 1e-25 is below the rounding of the certified parameters |
| CUTEst `GULF`, `ECKERLE4LS` and others | Wrong second derivatives. The loader leaves them out |
| CUTEst, published minima | Some are copies from another problem, for example `BRANIN` and the `PALMER` family, or belong to another size |
| optimagic, Cartis-Roberts | 24 of 60 functions differ from the original. Known, with an open [pull request](https://github.com/optimagic-dev/optimagic/pull/751). We use S2MPJ |
| BenDFO in Python | The derivatives of two functions fail with recent NumPy. The loader has its own |
