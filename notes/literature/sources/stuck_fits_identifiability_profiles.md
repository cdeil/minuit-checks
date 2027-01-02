# Stuck fits, identifiability and profile likelihood: annotated bibliography

Notes for the report writer. Checked on 2027-01-02. Title, authors and year of every entry were compared with Crossref, Europe PMC or the paper itself.

How far each source was read:

- **[F]** full text opened, relevant sections read (not always every page or the supplement)
- **[A]** only abstract and bibliographic record opened
- **[R]** repository, documentation or source code opened
- **[B]** only the bibliographic record opened; the content is *unverified* here

Most of the evidence comes from ODE models in systems biology. There the gradients come from sensitivity equations and the likelihood has solver noise. Transfer to physics fits with analytic densities is an inference, and is marked as such. Licences are as shown by the repository or paper.

## 1. What do the large empirical comparisons say about the best overall strategy?

### Takeaway
Many starts of a good gradient-based local fit, drawn by Latin hypercube in log-parameters, is the well-supported default. A hybrid (scatter search that launches gradient-based local fits) was about 2x more efficient on average in the best comparison, which is less than the spread between problems. No study can prove that the global minimum was found: all define success as "within a tolerance of the best value anyone found", and the key diagnostic is whether several starts reproduce the same lowest value.

### Cited Findings

**Raue et al. 2013, "Lessons learned from quantitative dynamical modeling in systems biology", PLoS ONE [F]** — [PMC3787051](https://pmc.ncbi.nlm.nih.gov/articles/PMC3787051/), [DOI](https://doi.org/10.1371/journal.pone.0074335)
- Claim: multistart of a trust-region least-squares fit (MATLAB `lsqnonlin`) with sensitivity-equation gradients and Latin hypercube starts beat all other methods tested, by orders of magnitude in accuracy and speed.
- Evidence: 15 methods (12 stochastic, 2 deterministic variants, 1 scatter search hybrid), default settings, 100 runs each, but only **2 models** (Epo receptor, JAK2/STAT5). On the smaller model the hybrid was equally reliable but much more expensive.
- Only about 30-40 % of starts reached the best optimum for the Epo model and about 10 % for JAK2/STAT5. Three and five local optima were found.
- Finite-difference derivatives made the same optimizer unreliable: it stopped early and created *spurious* "local optima". True optima are those that several runs reproduce in the objective value; parameter values may still differ if parameters are non-identifiable.
- Introduces the sorted plot of final objective values (later called waterfall plot) as the main diagnostic.
- Meaning here: some of the "fits that end in another local minimum" may be premature stops caused by inaccurate derivatives. Check that before adding a global method.
- Reuse: article CC BY; the algorithms are in Data2Dynamics (licence unclear, see section 5).

**Villaverde, Fröhlich, Weindl, Hasenauer, Banga 2019 (online 2018), "Benchmarking optimization methods for parameter estimation in large kinetic models", Bioinformatics [F]** — [PMC6394396](https://pmc.ncbi.nlm.nih.gov/articles/PMC6394396/), [DOI](https://doi.org/10.1093/bioinformatics/bty736)
- The fairest comparison found: a multistart group and a metaheuristics group designed it together, because earlier studies had contradicted each other.
- Evidence: 7 problems with **36 to 383 parameters**, 16 method variants, 100 starts for multistart, 10 runs for enhanced scatter search (eSS) and particle swarm, about 450 CPU days.
- Results: gradient-based local searches usually beat the gradient-free one. Multistart was usually sufficient at equal computing time. eSS was on average about 2x more efficient, and both did equally well at the strictest targets. Log-scale parameters gave at least another factor of 2. Global methods without a local search (particle swarm, eSS without local solver) were less efficient than hybrids.
- Best performer and the only one to solve all 7: eSS + interior-point `fmincon` + adjoint gradients + log scale. The authors stress that the factor of 2 is smaller than the variation between problems.
- Metric worth copying: "overall efficiency" = mean time per *successful* run (mean time divided by success rate), relative to the best method. Success = reaching a preset objective value within a preset time.
- Reuse: article CC BY-NC; code at [Zenodo 1304034](https://doi.org/10.5281/zenodo.1304034) (link taken from the paper, not opened, licence not checked). MATLAB.

**Hass, Loos, Raimúndez-Álvarez, Timmer, Hasenauer, Kreutz 2019, "Benchmark problems for dynamic modeling of intracellular processes", Bioinformatics [F]** — [PMC6735869](https://pmc.ncbi.nlm.nih.gov/articles/PMC6735869/), [DOI](https://doi.org/10.1093/bioinformatics/btz020)
- 20 published ODE models **with measured data**. The text says 9 to 269 parameters, while its Table 1 lists at most 260; data points 21 to 27,132. Most have non-identifiable parameters.
- 1000 starts per problem: the trust-region-reflective algorithm had more converged starts per time than interior-point on 18 of 20, and was the only one to find the best solution on 9. Interior-point was the only one on 2. So trying a second local method pays off.
- "Converged" = within 0.1 of the best value found by any run. Problems whose best value was found only once were excluded from the log-scale comparison.
- Sampling pairs of points showed that log-parameters make the objective more convex on most problems, a plausible reason why they help.
- Reuse: directly usable. The maintained version is [PEtab-dev/petab-benchmark-problems](https://github.com/PEtab-dev/petab-benchmark-problems) **[R]**, BSD-3-Clause, active (last push November 2026). It needs an ODE simulator such as AMICI.

**Fröhlich & Sorger 2022, "Fides: Reliable trust-region optimization for parameter estimation of ordinary differential equation models", PLOS Computational Biology [F]** — [PMC9312381](https://pmc.ncbi.nlm.nih.gov/articles/PMC9312381/), [DOI](https://doi.org/10.1371/journal.pcbi.1010322)
- Most relevant study of *why* local fits get stuck. 13 problems from the Hass collection, 1000 starts each, compared with MATLAB `fmincon`, `lsqnonlin` and SciPy's `least_squares` (`trf`).
- Inconsistent final values reported earlier were probably **premature termination, not a rugged landscape**.
- **Quasi-Newton approximations (BFGS, SR1) converged faster near the minimum but reached the best minimum from fewer starts** than Gauss-Newton; for most problems the number of successes fell by more than 2x. BFGS often skipped updates because the curvature condition failed.
- Their fix: Gauss-Newton first, then switch to BFGS when the trust radius has not been updated for 50 iterations. Average gain 1.5x (range 0.56 to 6.3); apart from pure Gauss-Newton it was the only scheme that succeeded on all 13.
- Different implementations of the same algorithm differed more than different algorithms did. No single method was best.
- Success threshold: objective within 2 of the best (an AIC argument), repeated with 0.05 and 5 with little effect on the ranking.
- Reuse: [fides-dev/fides](https://github.com/fides-dev/fides) **[R]**, Python, BSD-3-Clause. Accepts user gradients and Hessians, so it can be benchmarked directly against MIGRAD.

**Schälte, Stapor, Hasenauer 2018, "Evaluation of Derivative-Free Optimizers for Parameter Estimation in Systems Biology", IFAC-PapersOnLine 51(19) 98-101 [F]** — [PDF](https://push-zb.helmholtz-munich.de/deliver.php?id=22924), [DOI](https://doi.org/10.1016/j.ifacol.2018.09.025)
- 18 methods on 466 classic test functions (dimension 2 to 300) and on 8 ODE models.
- Classic functions: MCS solved 86 % and DIRECT 72 % with 2000 calls; with 40,000 calls MCS 91 %, scatter search 78-82 %, CMA-ES 69 %, genetic algorithm 44 %. Seven optimizers were worse than a simple random search baseline (48 %).
- Real ODE models reversed this: DIRECT found an acceptable value on 1 of 8, MCS 3, CMA-ES 5, particle swarm 6, `fmincon` 7. For the larger models only `fmincon` with analytic gradients was reliable.
- With noise added to the test functions, finite-difference `fmincon` dropped to 9 % and BOBYQA to 30 %, while CMA-ES (47 %) and DIRECT (72 %) were unaffected.
- On the one stiff model with unstable gradients, CMA-ES and particle swarm did best, though not reliably.
- Meaning here: **rankings on classic test functions do not transfer to real fits**. That argues for a test set of real physics fits.

**Kreutz 2019, "Guidelines for benchmarking of optimization-based approaches for fitting mathematical models", Genome Biology [F]** — [PMC6915982](https://pmc.ncbi.nlm.nih.gov/articles/PMC6915982/), [DOI](https://doi.org/10.1186/s13059-019-1887-9)
- A methods paper without new benchmark data. Main point for us: different end values can mean local optima *or* failed convergence; equal end values with different parameters can mean separate equal optima, failed convergence or non-identifiability. **No reliable automatic test separates these**, and the author calls for one.
- Advice: compare runs by objective value, not by distance in parameter space; fix all settings before the comparison; count tuning as run time; use realistic problems.
- Reuse: a checklist for the iminuit/SciPy/lmfit benchmark. CC BY.

**Villaverde, Pathirana, Fröhlich, Hasenauer, Banga 2022, "A protocol for dynamic model calibration", Briefings in Bioinformatics [F]** — [PMC8769694](https://pmc.ncbi.nlm.nih.gov/articles/PMC8769694/), [DOI](https://doi.org/10.1093/bib/bbab387)
- Step-by-step guide with decision rules: plateaus in the waterfall plot indicate convergence; without them use more starts, other starts or another method; if an estimate sits on a bound, widen the bound and refit unless the bound is physical; a profile that peaks at the estimate supports the fit.
- In one worked example SciPy's L-BFGS-B with 100 starts converged. In the other it failed despite tuning, and Fides succeeded.
- Reuse: good template for a "can I trust this fit?" documentation page. CC BY-NC.

**Gábor & Banga 2015, "Robust and efficient parameter estimation in dynamic models of biological systems", BMC Systems Biology 9 [A, parts of text]** — [PMC4625902](https://pmc.ncbi.nlm.nih.gov/articles/PMC4625902/), [DOI](https://doi.org/10.1186/s12918-015-0219-2)
- Combines global search with regularization against ill-conditioning; 7 case studies. Claims faster, more stable convergence and better generalization. Regularization adds information, so the intervals change meaning.

**Arnoud, Guvenen, Kleineberg, "Benchmarking Global Optimizers", NBER WP 26340 (2019), revised as Minneapolis Fed WP 801 (2023) [A]** — [abstract record](https://ideas.repec.org/p/fip/fedmwp/97507.html)
- Independent evidence from economics. TikTak, a multistart method, was best overall against five global methods from NLopt (CRS, ISRES, MLSL, StoGO, ESCH) on test functions and on a real estimation problem. StoGO came second on the test functions, MLSL and ISRES on the real problem. Success depended strongly on problem and budget.
- The full PDFs refused automated download, so dimensions and budgets are **unverified**.
- Reuse: [serdarozkan/TikTak](https://github.com/serdarozkan/TikTak) **[R]**, MIT. A Python version, [amckay/TikTak](https://github.com/amckay/TikTak) **[R]**, shows no licence file.

**How the studies answer the practical questions**

| Study | Starts | Start points | "Success" means |
|---|---|---|---|
| Raue 2013 | 100 | Latin hypercube | same value reproduced by several runs |
| Villaverde 2019 | 100 (10 for eSS) | not noted | below a preset target within a time limit |
| Hass 2019 | 1000 | log-scale sampling inside wide bounds | within 0.1 of the best of all runs |
| Fides 2022 | 1000 | taken from Hass 2019 | within 2 of the best (checked 0.05 and 5) |

Sources: the entries above. Objective scalings differ between studies, so the thresholds are not directly comparable.

### Inferences
- MIGRAD is a quasi-Newton method, so the Fides result suggests it may reach the best minimum from fewer starts than a Gauss-Newton method on least-squares problems. This is testable with iminuit's least-squares costs, and is an argument for a Gauss-Newton start (Fumili-like) followed by MIGRAD.
- A minimal multistart report would contain: number of starts, number that reached the best value within a tolerance, the next-best distinct value, and the spread of parameters among the best starts.
- If 10 % of starts succeed, independent starts need about 29 runs for a 95 % chance of at least one success (1 - 0.9^n). Own arithmetic, useful for a default.
- Log scale helps for positive parameters spanning orders of magnitude. It is not a general rule for physics parameters such as peak positions.

### Gaps
- No comparison of this quality was found for physics or astronomy fits with 1 to 30 parameters, chi-square or unbinned likelihood, and MINUIT as a competitor.
- No evidence-based rule for the number of starts was found; 100 and 1000 are conventions.

## 2. Which global or hybrid methods are state of the art at 1 to 100 parameters, and when are they worth it?

### Takeaway
On black-box benchmarks, restarted CMA-ES is the strongest at large budgets on difficult functions, while local model-based and multistart methods win at small budgets. With usable gradients and a smooth likelihood, multistart or scatter search with a local fit is better. Stochastic methods are worth their cost when the objective is noisy or gradients fail; cosmology offers a documented case where Minuit stayed in the wrong mode.

### Cited Findings

**Hansen, Auger, Ros, Finck, Pošík 2010, "Comparing results of 31 algorithms from the black-box optimization benchmarking BBOB-2009", GECCO [F]** — [HAL](https://hal.science/hal-00545727), [DOI](https://doi.org/10.1145/1830761.1830790)
- 31 algorithms, 24 noise-free functions, dimension 2 to 40.
- Below about 500 x D evaluations (D = dimension), NEWUOA, MCS and GLOBAL were best. Beyond that, restarted CMA-ES variants. In very low dimension one Nelder-Mead variant was superior.
- Even the best need patience: 100 x D evaluations solved only 25 % of the 10-D problems. In 20-D with 100,000 x D evaluations the best algorithm solved about 75 % of functions to 1e-6, the median one about 30 %; for multimodal functions about 50 % and below 20 %.
- Meaning here: the global-search budget is far above a typical MIGRAD fit.

**Hansen, Auger, Ros, Mersmann, Tušar, Brockhoff 2021 (online 2020), "COCO: a platform for comparing continuous optimizers in a black-box setting", Optimization Methods and Software [F, in part]** — [arXiv:1603.08785](https://arxiv.org/abs/1603.08785), [DOI](https://doi.org/10.1080/10556788.2020.1808977)
- Describes the platform and its fixed-target view: measure evaluations needed to reach a target. The companion note, "COCO: The Experimental Procedure" **[F, in part]** ([arXiv:1603.08776](https://arxiv.org/abs/1603.08776)), encourages restarts and repeated runs with budgets of 3, 10, 30, 100, ... x D.
- Reuse: [numbbo/coco](https://github.com/numbbo/coco) **[R]**, 3-clause BSD with stated exceptions, active. Functions have no statistical meaning, so it cannot test HESSE or MINOS.

**Hansen 2009, "Benchmarking a BI-population CMA-ES on the BBOB-2009 function testbed", GECCO [F, in part]** — [HAL](https://hal.science/inria-00382093), [DOI](https://doi.org/10.1145/1570256.1570333)
- Alternates restarts with doubled population size and restarts with small populations. Solved 23, 22 and 20 of 24 functions in 10, 20 and 40 dimensions, within fewer than 1e6 x D evaluations.
- Design idea: default CMA-ES is described as a robust *local* method. The restart schedule makes it global.
- Reuse: [CMA-ES/pycma](https://github.com/CMA-ES/pycma) **[R]**, BSD-3-Clause, active.

**Varelas & Dahito 2019, "Benchmarking multivariate solvers of SciPy on the noiseless testbed", GECCO Companion [A]** — [DOI](https://doi.org/10.1145/3319619.3326891)
- Eight SciPy local solvers plus differential evolution on BBOB. A longer L-BFGS-B memory than the default helps; adaptive parameters are crucial for Nelder-Mead as dimension grows.
- Meaning here: directly relevant to the SciPy audit, and worth checking for iminuit's SIMPLEX fallback. Results beyond the abstract were not read.

**Pál 2013, "Benchmarking a hybrid multi level single linkage algorithm on the BBOB noiseless testbed", GECCO Companion [A]** — [DOI](https://doi.org/10.1145/2464576.2482692)
- Adding Sobol sampling and a differential-evolution step to MLSL gave a higher success rate and usually more speed than plain MLSL or DE on 24 functions.

**Rios & Sahinidis 2013 (online 2012), "Derivative-free optimization: a review of algorithms and comparison of software implementations", J. Global Optimization 56 [A]** — [DOI](https://doi.org/10.1007/s10898-012-9951-y)
- 22 implementations, 502 problems. All solvers get worse with size. The leading global solvers beat local derivative-free solvers within 2,500 evaluations, even on convex problems. Solver names were missing from the abstract text retrieved.

**Ugray et al. 2007, "Scatter Search and Local NLP Solvers: A Multistart Framework for Global Optimization", INFORMS J. Computing 19 [A]** — [DOI](https://doi.org/10.1287/ijoc.1060.0175)
- Scatter search picks starts for a gradient-based solver. 155 problems, some with over 100 variables; global solutions for almost all, often after one or two local solves. Precursor of the "advanced multistart" idea. Uses a commercial component.

**Egea et al. 2014, "MEIGO: an open-source software suite based on metaheuristics for global optimization in systems biology and bioinformatics", BMC Bioinformatics 15 [A]** — [PMC4025564](https://pmc.ncbi.nlm.nih.gov/articles/PMC4025564/), [DOI](https://doi.org/10.1186/1471-2105-15-136)
- Reference implementation of enhanced scatter search in MATLAB and R. GPLv3 per the abstract, so it can be run for comparison but not copied into iminuit. The [GitHub mirror](https://github.com/gingproc-IIM-CSIC/MEIGO64) **[R]** shows no licence file.

**Balázs et al. (DarkMachines) 2021, "A comparison of optimisation algorithms for high-dimensional particle and astrophysics applications", JHEP 05 (2021) 108 [F, in part]** — [arXiv:2101.04525](https://arxiv.org/abs/2101.04525), [DOI](https://doi.org/10.1007/JHEP05%282021%29108)
- Physics evidence: differential evolution, particle swarm, CMA-ES, Bayesian optimization, AMPGO and others on four analytic functions and a 12-parameter supersymmetry likelihood (a neural-network approximation).
- Differential evolution was consistently good; AMPGO was mostly worse than random sampling. Consistent performers on analytic functions were not the best on the physics case. The authors note a possible bias towards their DE code Diver there.
- No gradient-based multistart or MINUIT appears in the authors' list of algorithms, so it does not answer our main question.
- Reuse: test framework [high-dimensional-sampling](https://github.com/DarkMachines/high-dimensional-sampling/), MIT according to the paper.

**Martinez et al. (GAMBIT) 2017, "Comparison of statistical sampling methods with ScannerBit, the GAMBIT scanning module", Eur. Phys. J. C 77 [F, in part]** — [arXiv:1705.07959](https://arxiv.org/abs/1705.07959), [DOI](https://doi.org/10.1140/epjc/s10052-017-5274-y)
- For profile likelihoods on a dark-matter likelihood, Diver and MultiNest were similar below about 10 dimensions; at 10 and above Diver was best on all metrics.
- Licence: ScannerBit 3-clause BSD. Diver is free only for academic and non-profit use.

**Karwal et al. 2024, "Procoli: Profiles of cosmological likelihoods", arXiv [F, in part]** — [arXiv:2401.14225](https://arxiv.org/abs/2401.14225)
- **Direct test of Minuit (through `iminuit.minimize`)** against simulated annealing for an early-dark-energy model (3 model parameters plus 6 standard ones, plus any nuisance parameters).
- Mock data with a true chi-square minimum near 0: annealing reached below 0.001 from both poor starts, Minuit stopped at 255.9 and 266.7.
- On Planck data the Minuit minimum was 0.89 higher in chi-square. Its whole profile followed a second mode, because it started there. Restricting annealing to that mode reproduced Minuit's curve.
- The authors say this is an unusual setup and does not use all of Minuit's functions. They do not claim a general result.
- Meaning here: exactly the reported problem "a smooth-looking profile in the wrong valley". Worth contacting or reproducing: was the returned fit flagged as valid? The paper sections read do not say.

**Holm et al. 2024, "PROSPECT: a profile likelihood code for frequentist cosmological parameter inference", MNRAS 535 [F, in part]** — [arXiv:2312.02972](https://arxiv.org/abs/2312.02972), [DOI](https://doi.org/10.1093/mnras/stae2555)
- Each profile point is optimized 2-3 times independently by annealing, started from MCMC samples, and the best is kept. Motivation: noisy likelihoods with many local optima. Code: [prospect_public](https://github.com/AarhusCosmology/prospect_public) (licence not established).

**Gavana, "Global Optimization Benchmarks" (web page, copyright 2020) [R, introduction only]** — [infinity77.net/go_2021](http://infinity77.net/go_2021/)
- 13 solvers including SciPy's basin hopping, DE, dual annealing and SHGO; 16 suites with 6,825 problems, mostly 2-6 variables; success = within 1e-6 of the minimum for budgets of 100 to 10,000 evaluations. Not peer reviewed; no licence on the page. Useful because it covers SciPy and includes the NIST regression set. The ranking was not read.

**Classics**
- Wales & Doye 1997, "Global Optimization by Basin-Hopping and the Lowest Energy Structures of Lennard-Jones Clusters Containing up to 110 Atoms" **[F, in part]** — [arXiv:cond-mat/9803344](https://arxiv.org/abs/cond-mat/9803344), [DOI](https://doi.org/10.1021/jp970984n). Random steps with a local minimization after each. Found all known lowest structures up to 110 atoms (330 coordinates), a very structured landscape.
- Rinnooy Kan & Timmer 1987, "Stochastic global optimization methods part II: Multi level methods" **[B]** — [DOI](https://doi.org/10.1007/BF02592071). Origin of multi-level single linkage.
- Egea, Martí, Banga 2010, "An evolutionary method for complex-process optimization" **[B]** — [DOI](https://doi.org/10.1016/j.cor.2009.05.003). Enhanced scatter search.

### Inferences

| Situation | Reasonable choice | Support |
|---|---|---|
| Smooth objective, usable gradient | multistart of the local fit; eSS-like start selection if costly | Raue, Villaverde, TikTak |
| Few evaluations affordable | model-based local method or MCS-type search | BBOB-2009 |
| Noise or failing gradients | CMA-ES with restarts, or annealing | Schälte, Procoli, PROSPECT |
| Known separate modes | start in each mode; repeat profile points from several starts | Procoli, PROSPECT |

- A wrapper does not need its own global algorithm. Multistart plus an optional bridge to `pycma` or SciPy's DE, followed by MIGRAD and HESSE, covers the supported cases.

### Gaps
- No recent study was found that compares multistart gradient fits, CMA-ES and modern DE variants at equal cost on real likelihood fits.
- Modern DE variants, dual annealing and SHGO were not evaluated in depth here. IPOP-CMA-ES (Auger & Hansen 2005) was not opened.

## 3. Identifiability: how is non-identifiability detected and reported?

### Takeaway
The profile likelihood is the accepted numerical test: a flat profile means structural, a profile that stays below the threshold on at least one side means practical non-identifiability. Eigenvalues of the Hessian or Fisher matrix are a cheap first warning for exact degeneracy but can give a finite, wrong error for a practically non-identifiable parameter. "Sloppy" is not the same as non-identifiable.

### Cited Findings

**Raue et al. 2009, "Structural and practical identifiability analysis of partially observed dynamical models by exploiting the profile likelihood", Bioinformatics 25 [A]** — [DOI](https://doi.org/10.1093/bioinformatics/btp358). *Key reference.*
- Uses the profile to find structural non-identifiability (functionally related parameters), practical non-identifiability (too little data) and confidence intervals in one step.

**Maiwald et al. 2016, "Driving the Model to Its Limit: Profile Likelihood Based Model Reduction", PLoS ONE [F, in part]** — [PMC5010240](https://pmc.ncbi.nlm.nih.gov/articles/PMC5010240/), [DOI](https://doi.org/10.1371/journal.pone.0162366)
- States the three profile shapes clearly: near-parabolic, flat, and with a minimum but never crossing the threshold on at least one side. In the third case Hessian-based intervals are inappropriate since they are finite by construction.
- How the *other* parameters move along the profile tells the user which are coupled and how to simplify the model (four scenarios). Toy examples in Data2Dynamics and dMod. CC BY.

**Wieland, Hauber, Rosenblatt, Tönsing, Timmer 2021, "On structural and practical identifiability", Curr. Opin. Systems Biology 25 [F, in part]** — [arXiv:2102.05100](https://arxiv.org/abs/2102.05100), [DOI](https://doi.org/10.1016/j.coisb.2021.03.005)
- Review. Shows five real parameters where the Fisher-matrix interval is too wide, too narrow, finite although the parameter is practically non-identifiable, or flat although it is not structural. Calls the Fisher matrix misleading for this purpose.
- Update: Heinrich et al. 2025, "On structural and practical identifiability: Current status and update of results" **[A]** — [DOI](https://doi.org/10.1016/j.coisb.2025.100546). Practical identifiability still lacks benchmarks with real data.

**Kreutz 2018, "An easy and efficient approach for testing identifiability", Bioinformatics [A]** — [DOI](https://doi.org/10.1093/bioinformatics/bty035)
- ITRP, the "identifiability test by radial penalization": add a penalty that pulls the solution away from the optimum and refit; if the objective hardly rises, something is non-identifiable. Tested on 11 ODE models; also used for the Hass collection. Works with any optimizer.
- Meaning here: **the cheapest test found that fits into a wrapper**, one extra fit instead of N profiles. Read the full paper before implementing.

**Gutenkunst et al. 2007, "Universally sloppy parameter sensitivities in systems biology models", PLoS Computational Biology [F, in part]** — [PMC2000971](https://pmc.ncbi.nlm.nih.gov/articles/PMC2000971/), [DOI](https://doi.org/10.1371/journal.pcbi.0030189)
- All 17 models had sensitivity eigenvalues spread roughly evenly over many decades. Individual parameters stay poorly constrained while predictions can be good.

**Transtrum, Machta, Sethna 2010, "Why are Nonlinear Fits to Data so Challenging?", PRL 104 [F, in part]** — [arXiv:0909.3884](https://arxiv.org/abs/0909.3884), [DOI](https://doi.org/10.1103/PhysRevLett.104.060201); and **2011, "Geometry of nonlinear least squares with applications to sloppy models and optimization", PRE 83 [F, in part]** — [arXiv:1010.1449](https://arxiv.org/abs/1010.1449), [DOI](https://doi.org/10.1103/PhysRevE.83.036701)
- Explanation of stuck fits: the set of model predictions is a thin, bounded ribbon. The fit runs into its edge, parameters drift to extreme values ("evaporate") and the model stops responding.
- Remedies: weak priors that remove the edges; Levenberg-Marquardt with "geodesic acceleration", which costs one or two extra function calls per step and no extra derivatives. Fides notes it was not widely adopted.
- Warning sign: a parameter running towards infinity, zero or a limit while chi-square barely changes.

**Transtrum et al. 2015, "Perspective: Sloppiness and emergent theories in physics, biology, and beyond", J. Chem. Phys. [A]** — [arXiv:1501.07668](https://arxiv.org/abs/1501.07668), [DOI](https://doi.org/10.1063/1.4923066). Review by the same group, including model reduction along the ribbon's edge.

**Critical replies**
- Chis, Villaverde, Banga, Balsa-Canto 2016, "On the relationship between sloppiness and identifiability", Math. Biosciences **[A]** — [DOI](https://doi.org/10.1016/j.mbs.2016.10.009): sloppy models can be identifiable, so a wide eigenvalue range alone is a misleading warning.
- Tönsing, Timmer, Kreutz 2014, "Cause and cure of sloppiness in ordinary differential equation models", PRE 90 **[A]** — [DOI](https://doi.org/10.1103/PhysRevE.90.023303): sloppiness comes from model structure and experimental design, and a better design can remove it.

**How tools report it**
- LikelihoodProfiler returns a status per interval end: `BORDER_FOUND_BY_SCAN_TOL` or `SCAN_BOUNDS_REACHED`, and defines "practically identifiable within the bounds" explicitly — [Borisov & Metelkin 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7785248/)
- pyPESTO (main branch) warns when other parameters hit a bound during profiling, because the profile is then limited by the bound and not only by the data — [pyPESTO source](https://github.com/ICB-DCM/pyPESTO/blob/main/pypesto/profile/profile.py)

### Inferences
- For an exact degeneracy, show the user the *direction*: the eigenvector of the scaled Hessian with near-zero eigenvalue, such as "only a*b is determined". Scale first (for example to a correlation matrix), otherwise the eigenvalues depend on units.
- Use two levels: "degenerate" for a near-zero eigenvalue confirmed by refitting or ITRP; "not bounded by the data on this side" when a MINOS scan reaches the limit or a large distance below the threshold. Do not warn on the condition number alone.

### Gaps
- No published, validated eigenvalue cut-off for declaring a degeneracy was found.
- No user study was found on which warnings people understand or act on.

## 4. Profile likelihood: numerical methods beyond root finding along one parameter

### Takeaway
There are three families: stepwise re-optimization, integration along the profile path, and direct search for the interval end as a constrained problem. The best published reliability figures belong to a trust-region version of Venzon-Moolgavkar (success never below 90 %, next best as low as 52 %), and to a hybrid of integration and re-optimization on ODE models. Pure integration and the original Venzon-Moolgavkar method are fast but fragile.

### Cited Findings

**Venzon & Moolgavkar 1988, "A Method for Computing Profile-Likelihood-Based Confidence Intervals", Applied Statistics 37 [A]** — [DOI](https://doi.org/10.2307/2347496). *Classic.* Solves for the interval end directly with a modified Newton-Raphson iteration on the equations "likelihood at threshold, derivatives for all other parameters zero", instead of repeated maximization.

**Fischer & Lewis 2021, "A robust and efficient algorithm to find profile likelihood confidence intervals", Statistics and Computing 31 [F, preprint version]** — [arXiv:2004.00231](https://arxiv.org/abs/2004.00231), [DOI](https://doi.org/10.1007/s11222-021-10012-y)
- **The most useful comparison for MINOS.** "RVM" adds a trust region to Venzon-Moolgavkar and handles parameters that cannot be estimated.
- Evidence: 7 alternatives (including Wald), logistic-regression models with 3 and 11 parameters, several data sizes, 200 simulated data sets each.
- Success never below 90 %. Binary search, second best on this measure, fell to 52 %; the original Venzon-Moolgavkar fell to about 10 % with little data; Wald (Hessian) intervals never exceeded 17 % in the models with transformed covariates. With large data sets RVM often needed three iterations. In the 11-parameter transformed case it needed about three times the evaluations of the fastest method.
- Methods that repeatedly evaluate the profile, which is the MINOS family, came second in robustness. The authors suspect failures of the inner optimization.
- Limits: needs gradient and Hessian, less suited to very many parameters, assumes no competing local solutions. "Success" means solving the numerical problem, not statistical coverage. The authors benchmarked their own method.
- Reuse: [`ci-rvm` on PyPI](https://pypi.org/project/ci-rvm/) **[R]**, Python, LGPLv3, version 0.10.1b3. Run it as a comparison; do not copy code. The benchmark model is simple to re-implement.

**Chen & Jennrich 2002, "Simple Accurate Approximation of Likelihood Profiles", J. Comput. Graph. Stat. 11 [A]** — [DOI](https://doi.org/10.1198/106186002493). *Classic.* Follows the profile by integrating a differential equation. Unlike their earlier method it needs only the gradient, and a theorem gives any desired accuracy. (The title differs from the one often quoted from memory.)

**Stapor, Fröhlich, Hasenauer 2018, "Optimization and profile calculation of ODE models using second order adjoint sensitivity analysis", Bioinformatics [F]** — [PMC6022646](https://pmc.ncbi.nlm.nih.gov/articles/PMC6022646/), [DOI](https://doi.org/10.1093/bioinformatics/bty230)
- Hybrid: integrate along the path; if steps get too small or the remaining gradient too large, re-optimize and restart the integration; pseudo-inverse if the matrix is singular.
- Evidence: profiles for 2 models. On the 28-parameter RAF/MEK/ERK model, **pure integration failed** despite tuning and several ODE solvers, and the least-squares optimizer gave inaccurate results for 11 of 28 profiles, possibly because tolerances were too loose. The hybrid with *exact* Hessians was accurate for all and more than 2x faster than the best reliable competitor. With the Fisher matrix instead of the Hessian it failed.
- Finite-difference Hessians had errors that depended unpredictably on step size and solver accuracy. Relevant to HESSE.
- Reuse: PESTO and AMICI, BSD. Article CC BY-NC.

**Borisov & Metelkin 2020, "Confidence intervals by constrained optimization—An algorithm and software package for practical identifiability analysis in systems biology", PLOS Computational Biology [F]** — [PMC7785248](https://pmc.ncbi.nlm.nih.gov/articles/PMC7785248/), [DOI](https://doi.org/10.1371/journal.pcbi.1008495)
- CICO: minimize or maximize the parameter itself subject to "likelihood above threshold" (augmented Lagrangian in NLopt). The path need not stay on the profile.
- Evidence: 2 models (5 and 9 parameters). Evaluations for both ends, examples: 886 against 2,000 (a0) and 1,019 against 13,190 (kd, one side unbounded) for a stepwise method; 1,017 against 1,716 and 311 against 1,959 for dMod. One exception favoured dMod.
- Caution (own reading of Table 1): some ends differ by more than the stated tolerance, such as 6.76 against 7.9-8.3 for a0. The paper says the values correspond; treat the accuracy claim carefully. Times compare Julia with MATLAB or R and are not a fair speed test.
- Here dMod's default integration did not produce all profiles because of Hessian problems and needed re-optimization, which agrees with Stapor et al.

**Boiger, Hasenauer, Hroß, Kaltenbacher 2016, "Integration based profile likelihood calculation for PDE constrained parameter estimation problems", Inverse Problems 32 [F, in part]** — [arXiv:1604.02894](https://arxiv.org/abs/1604.02894), [DOI](https://doi.org/10.1088/0266-5611/32/12/125009). Extends integration to PDE models; exact if Hessian-vector products are available.

**Hass, Kreutz, Timmer, Kaschek 2016, "Fast integration-based prediction bands for ordinary differential equation models", Bioinformatics [A]** — [DOI](https://doi.org/10.1093/bioinformatics/btv743). Integration with correction steps, for bands on predictions; 3 models.

**Deville 2024, "Profile Likelihood via Optimisation and Differential Equations", arXiv [F, in part]** — [arXiv:2404.02774](https://arxiv.org/abs/2404.02774). Clear derivation of the constrained form, and differential equations for interval ends as a function of confidence level and for two-parameter contours. The contour idea could be an alternative for `mncontour`. Assumes a single, well-shaped maximum; extreme-value models in R. Preprint.

**Simpson & Maclaren 2023, "Profile-Wise Analysis", PLOS Computational Biology [F, in part]** — [PMC10566698](https://pmc.ncbi.nlm.nih.gov/articles/PMC10566698/), [DOI](https://doi.org/10.1371/journal.pcbi.1011515). Carries profile intervals over to predictions, showing which parameter drives which uncertainty; 3 case studies; Julia code on GitHub.

**Adaptive stepping in practice**
- Data2Dynamics: the step is adapted so that the objective rises by at most 0.1 x 3.84 before refitting. By default only the profiled parameter moves. Moving all parameters along the last direction gave a "massive" speed gain in the developers' tests, with rare instabilities. Jumps in a profile are attributed to local optima, and `pleSmooth` repairs them — [D2D wiki, PLE settings](https://github.com/Data2Dynamics/d2d/wiki/Adapting-the-PLE-Settings) **[R]**
- pyPESTO: default is a first-order adaptive step — [pyPESTO API](https://pypesto.readthedocs.io/en/latest/api/pypesto.profile.html) **[R]**. A failed point is retried up to 10 times from random starts, and optionally each point gets several starts — [source](https://github.com/ICB-DCM/pyPESTO/blob/main/pypesto/profile/walk_along_profile.py) **[R]**

**A lower minimum found during the scan**
- Data2Dynamics has `pleIterativeUntilConvergence`, which repeats profiling until no better optimum appears — [D2D wiki, optimization](https://github.com/Data2Dynamics/d2d/wiki/How-to-check-and-improve-optimization) **[R]**
- pyPESTO (main branch, 2026-12-28) lists per parameter how much lower the value was, says that the thresholds are not anchored at the true optimum, and suggests re-optimization — [source](https://github.com/ICB-DCM/pyPESTO/blob/main/pypesto/profile/profile.py) **[R]**. This warning and the one about other parameters hitting bounds are in the main branch only; the latest release, v0.8.0 (November 2026), does not contain them in this file.

**Intervals at parameter limits**
- Feldman & Cousins 1998, "Unified approach to the classical statistical analysis of small signals", PRD 57 **[A]** — [arXiv:physics/9711021](https://arxiv.org/abs/physics/9711021), [DOI](https://doi.org/10.1103/PhysRevD.57.3873). *Classic.* Correct coverage for a Gaussian near a physical bound and for Poisson with background, where naive intervals fail.
- Herold, Ferreira, Heinrich 2025, "Profile likelihoods in cosmology: When, why, and how ...", PRD 111 **[F, in part]** — [arXiv:2408.07700](https://arxiv.org/abs/2408.07700), [DOI](https://doi.org/10.1103/PhysRevD.111.083504). Tests whether the chi-square threshold is valid in three models on Planck data: fine for the standard model; near a boundary for neutrino mass, so a boundary-corrected construction is needed; signs of violation for dark energy. Good teaching example.
- Cowan, Cranmer, Gross, Vitells 2011, "Asymptotic formulae for likelihood-based tests of new physics", EPJC 71 **[B]** — [arXiv:1007.1727](https://arxiv.org/abs/1007.1727), [DOI](https://doi.org/10.1140/epjc/s10052-011-1554-0). Standard HEP reference; content not reviewed here.

### Inferences
- Cheap gains for MINOS, in order: (1) tighter tolerance for the inner fits; (2) start each inner fit from a prediction along the path; (3) on a lower minimum, stop, refit and restart automatically with a limit on repetitions; (4) retry a failed point from other starts.
- A Venzon-Moolgavkar step with a trust region and fallback to the present root finding is the best-supported algorithmic upgrade. HESSE already supplies the starting Hessian, but the method needs Hessians along the way, so cost grows with parameter number if they are numerical.
- A profile better solves the *shape* problem, not the *threshold* problem. At a limit, a numerically perfect MINOS interval can still have wrong coverage. These deserve separate messages.

### Gaps
- No published comparison includes MINOS itself. Testing it on the Fischer & Lewis models would be new and cheap.
- No speed or reliability figures were found for the D2D or pyPESTO stepping rules beyond the developers' statement.

## 5. Which software could be studied or wrapped?

### Takeaway
pyPESTO (reporting, multistart, profile safeguards) and Fides (trust-region optimizer) are the best Python targets, both BSD. LikelihoodProfiler.jl has the cleanest set of profile methods with status codes, MIT. Data2Dynamics has the most practical experience, but its licence does not clearly allow copying.

### Cited Findings

| Software | Language, licence | Worth studying | Source |
|---|---|---|---|
| pyPESTO | Python, BSD-3 | waterfall with clusters, profile warnings, one interface to many optimizers, works with black-box objectives | [repo](https://github.com/ICB-DCM/pyPESTO) [R]; [Schälte et al. 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10689677/) [F] |
| Fides | Python, BSD-3 | trust region with bounds, Hessian switching, logging of each iteration | [repo](https://github.com/fides-dev/fides) [R] |
| AMICI | C++/Python, BSD-3 | ODE gradients; only needed to run the benchmark collection | [repo](https://github.com/AMICI-dev/AMICI) [R]; [Fröhlich et al. 2021](https://doi.org/10.1093/bioinformatics/btab227) [A] |
| PESTO | MATLAB, BSD-3, last push 2020 | hybrid profile method | [repo](https://github.com/ICB-DCM/PESTO) [R]; [Stapor et al. 2018, online 2017](https://doi.org/10.1093/bioinformatics/btx676) [A] |
| Data2Dynamics | MATLAB, **no licence file; the wiki says both "all rights reserved" and "open source and freely available"** | adaptive profile steps, repeat-until-converged, ITRP, wiki advice | [repo](https://github.com/Data2Dynamics/d2d), [copyright page](https://github.com/Data2Dynamics/d2d/wiki/Copyright) [R]; [Raue et al. 2015](https://doi.org/10.1093/bioinformatics/btv405) [A] |
| dMod | R, GPL >= 2 | integration profiles with optional re-optimization | [repo](https://github.com/dkaschek/dMod) [R]; [Kaschek et al. 2019](https://doi.org/10.18637/jss.v088.i10) [A] |
| LikelihoodProfiler.jl | Julia, MIT | optimization, integration and CICO behind one interface, result codes, profiles of functions of parameters | [repo](https://github.com/insysbio/LikelihoodProfiler.jl) [R]; [Borisov et al. 2026](https://doi.org/10.21105/joss.09501) [F] |
| CICOBase.py | Python, MIT (formerly LikelihoodProfiler.py) | CICO in Python | [repo](https://github.com/insysbio/CICOBase.py) [R] |
| ProfileLikelihood.jl | Julia, MIT, last push 2024 | stepwise profiles; two-parameter profiles | [repo](https://github.com/DanielVandH/ProfileLikelihood.jl) [R] |
| ci-rvm | Python, LGPLv3 | trust-region Venzon-Moolgavkar | [PyPI](https://pypi.org/project/ci-rvm/) [R] |
| COPASI | C++, Artistic-2.0 | many optimizers in one GUI program; not examined further | [repo](https://github.com/copasi/COPASI) [R] |
| RooStats | C++, in ROOT | `ProfileLikelihoodCalculator` documentation states openly that it relies on Wilks' theorem | [class page](https://root.cern.ch/doc/master/classRooStats_1_1ProfileLikelihoodCalculator.html) [R]; [Moneta et al.](https://arxiv.org/abs/1009.1003) [B] |

- pyPESTO groups sorted final values into one cluster until a gap exceeds 0.1. This is simple enough to copy as an idea — [pyPESTO source](https://github.com/ICB-DCM/pyPESTO/blob/main/pypesto/util.py)
- The LikelihoodProfiler.jl paper points out that existing tools are often tied to one modelling ecosystem or offer a single method — [Borisov et al. 2026](https://doi.org/10.21105/joss.09501)

### Inferences
- iminuit could be added to pyPESTO as an optimizer, or its profile code run on iminuit cost functions, as an independent cross-check of MINOS. pyPESTO's optimizer module has no iminuit interface today (main branch: SciPy, Ipopt, Dlib, pyswarm, CMA-ES, SciPy DE, pyswarms, NLopt, Fides) — [source](https://github.com/ICB-DCM/pyPESTO/blob/main/pypesto/optimize/optimizer.py).

### Gaps
- COPASI's and RooStats' methods were not reviewed in depth. Exact licences of Procoli and PROSPECT were not established.

## 6. Deciding that a fit has converged, and warning signs of a wrong result

### Takeaway
No source offers a test that proves a fit is right, and Kreutz says explicitly that none exists. The literature agrees on evidence by reproduction: several starts reaching the same value, and smooth profiles that have their minimum at the reported estimate.

### Cited Findings

| Warning sign | Likely meaning | Source |
|---|---|---|
| Final values of several starts scatter without plateaus | premature stop or rugged landscape, not distinguishable from this alone | [Fides](https://pmc.ncbi.nlm.nih.gov/articles/PMC9312381/), [Kreutz 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6915982/) |
| Best value found by only one start | result not confirmed (Hass et al. excluded such cases from one analysis) | [Hass 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6735869/) |
| Same value, different parameters | non-identifiability, or equal optima | [Kreutz 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6915982/) |
| Profile goes below the reported minimum | the fit had not converged or was in the wrong place; all thresholds are wrong | [pyPESTO](https://github.com/ICB-DCM/pyPESTO/blob/main/pypesto/profile/profile.py), [D2D wiki](https://github.com/Data2Dynamics/d2d/wiki/How-to-check-and-improve-optimization) |
| Jumps or peaks in a profile | inner fits end in different optima | [D2D wiki](https://github.com/Data2Dynamics/d2d/wiki/Adapting-the-PLE-Settings) |
| Many iterations without progress, then a sudden large gain; or tiny gains over more than 100 iterations | convergence problem | [D2D wiki](https://github.com/Data2Dynamics/d2d/wiki/How-to-check-and-improve-optimization) |
| Estimate on a non-physical bound | bounds too narrow | [Protocol 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC8769694/) |
| Other parameters reach bounds during a profile | interval limited by the bound, not only by data | [pyPESTO](https://github.com/ICB-DCM/pyPESTO/blob/main/pypesto/profile/profile.py) |
| Parameter drifts to an extreme value while the fit hardly improves | edge of the model manifold | [Transtrum 2011](https://arxiv.org/abs/1010.1449) |
| Finite symmetric error but one-sided open profile | practical non-identifiability missed by the Hessian | [Wieland 2021](https://arxiv.org/abs/2102.05100) |

- **A smooth profile is not proof.** In the Procoli example the Minuit profile looked regular but belonged to the wrong mode throughout — [Karwal et al. 2024](https://arxiv.org/abs/2401.14225)
- Numerical noise in the objective can fake convergence, because good steps are rejected — [Fides](https://pmc.ncbi.nlm.nih.gov/articles/PMC9312381/)

### Inferences
Proposal for the iminuit discussion (own synthesis, not taken from a source). Report graded evidence rather than one "valid" flag:

1. *Local check*: gradient, positive-definite Hessian, distance to minimum. What MIGRAD and HESSE do today.
2. *Restart check*: a second fit from a displaced point returns to the same value. One extra fit; catches premature stops.
3. *Multistart check*: "best value reached by k of n starts; next distinct minimum is x higher".
4. *Profile check*: MINOS found no lower value, both sides closed, no other parameter on a limit.

Each message should name the observation and the next action, as pyPESTO does, for example: "MINOS found a value 3.2 lower than the reported minimum while scanning `mu`; the errors are not valid; run `migrad()` again from that point."

### Gaps
- No measured false-alarm or detection rates for any of these warning signs were found. The maintainers could measure them on their own fit collection.

## Unverified or not opened
- **Bibliographic record only [B]**: Rinnooy Kan & Timmer 1987; Egea et al. 2010; Cowan et al. 2011; Moneta et al. (RooStats); James & Roos 1975, "Minuit - a system for function minimization and analysis of the parameter errors and correlations" ([DOI](https://doi.org/10.1016/0010-4655%2875%2990039-9)).
- **Seen only as citations, not opened**: Chen & Jennrich 1996 (the Hessian-based predecessor); Auger & Hansen 2005 (IPOP-CMA-ES); Kreutz et al. 2012 (prediction profiles).
- **Year differences**: Villaverde, COCO, Rios & Sahinidis and PESTO appeared online a year before the printed volume; both years are given where relevant.
