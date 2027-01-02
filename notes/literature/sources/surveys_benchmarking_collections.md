# Surveys, benchmarking methodology and test-problem collections

How to read the verification tags (checked 2 January 2027):

- **[read]**: I opened the full text and took the statements from it.
- **[page]**: I opened the abstract, project or repository page, not the full text.
- **[record]**: title, authors and year checked in the Crossref record of the DOI, in most cases also the abstract in OpenAlex. The publisher page itself was **not opened** (paywall or bot protection), so contents beyond the abstract are **unverified**.

Counts of files and parameters marked "own count" come from the GitHub repositories on that date.

## Which textbooks and survey papers summarize the field well?

### Takeaway
For MIGRAD-type work the base is still Nocedal-Wright, Dennis-Schnabel and Conn-Gould-Toint. The best modern additions are Larson-Menickelly-Wild 2019 (derivative-free, free on arXiv), Björck 2024 (least squares) and Shi et al. 2021/2022, which directly supports quasi-Newton methods with carefully chosen numerical derivatives. I found no recent, broad survey of nonlinear least squares for data fitting; the one dedicated survey (2019) is short and mainly about structured quasi-Newton methods.

### Cited Findings

**Standard references (older, still the basis of the field)**

- **Nocedal, Wright: Numerical Optimization, 2nd ed., 2006.** General textbook, with chapters from unconstrained fundamentals to large-scale methods. Not free. *For the readers:* first reference for line search, BFGS updates and trust regions when MIGRAD code is reviewed. No code. — [Springer, doi:10.1007/978-0-387-40065-5](https://doi.org/10.1007/978-0-387-40065-5) [record]
- **Dennis, Schnabel: Numerical Methods for Unconstrained Optimization and Nonlinear Equations, 1996 (SIAM reprint of an older book).** The table of contents includes finite-precision arithmetic, measurement of error, finite-difference derivatives and updating of matrix factorizations. Not free. *For the readers:* the closest textbook to what Minuit does (quasi-Newton plus numerical derivatives plus stopping in finite precision). — [SIAM, doi:10.1137/1.9781611971200](https://doi.org/10.1137/1.9781611971200) [record]
- **Conn, Gould, Toint: Trust Region Methods, 2000.** Describes itself as the first comprehensive reference on the topic; unconstrained and constrained problems, a bibliography of 972 references, and a chapter on software and implementation. It also has a chapter on nonlinear equations and nonlinear fitting (chapter 16). Not free. *For the readers:* reference if a trust region replaces or complements MIGRAD's line search, and for FUMILI-like methods. — [SIAM, doi:10.1137/1.9780898719857](https://doi.org/10.1137/1.9780898719857), [chapter 16](https://doi.org/10.1137/1.9780898719857.ch16) [record]
- **Fletcher: Practical Methods of Optimization (Wiley online edition 2000).** Emphasis on practical aspects and heuristics, with comparative numerical studies. Not free. *For the readers:* background of the variable-metric methods; the Planck paper below describes MIGRAD as based on Fletcher's switching algorithm. — [Wiley, doi:10.1002/9781118723203](https://doi.org/10.1002/9781118723203) [record]
- **Gill, Murray, Wright: Practical Optimization (SIAM Classics reprint 2019).** Not free; contents not checked. — [SIAM, doi:10.1137/1.9781611975604](https://doi.org/10.1137/1.9781611975604) [record]
- **Seber, Wild: Nonlinear Regression, 1989.** The statistical side of nonlinear fits, with more than 700 references. Not free. *For the readers:* relevant to HESSE and MINOS rather than to MIGRAD. — [Wiley, doi:10.1002/0471725315](https://doi.org/10.1002/0471725315) [record]
- **James, Roos: Minuit, 1975.** The original paper, to be cited with every comparison. — [Comput. Phys. Commun. 10, 343-367, doi:10.1016/0010-4655(75)90039-9](https://doi.org/10.1016/0010-4655(75)90039-9) [record]
- **Dennis, Gay, Welsch: NL2SOL, 1981.** Adaptive nonlinear least-squares algorithm. *For the readers:* still competitive as a local solver: it is one of three local methods in the 2019 study of Villaverde et al. (below). — [ACM TOMS 7, 369-383, doi:10.1145/355958.355966](https://doi.org/10.1145/355958.355966) [record]

**Least squares and data fitting**

- **Björck: Numerical Methods for Least Squares Problems, 2nd ed., 2024.** Chapter 8 (pages 389-429) is on nonlinear least squares. Not free. *For the readers:* the most recent authoritative book on the linear algebra below `least_squares`, lmfit and FUMILI. — [SIAM, doi:10.1137/1.9781611977950](https://doi.org/10.1137/1.9781611977950), [chapter 8](https://doi.org/10.1137/1.9781611977950.ch8) [record]
- **Hansen, Pereyra, Scherer: Least Squares Data Fitting with Applications, 2012.** Linear and nonlinear fitting, explicitly linking the computation with the statistical interpretation of the solution. Not free. *For the readers:* the best match in spirit, because it treats fit and statistical evaluation together. — [doi:10.1353/book.21076](https://doi.org/10.1353/book.21076) [record]
- **Madsen, Nielsen, Tingleff: Methods for Non-Linear Least Squares Problems, 2nd ed., 2004.** Lecture note of 60 pages with a free PDF on the page. *For the readers:* the quickest free introduction to Gauss-Newton, Levenberg-Marquardt and dog-leg methods (list of methods from memory, PDF not opened). — [DTU](https://www2.imm.dtu.dk/pubdb/pubs/3215-full.html) [page]
- **Mohammad, Waziri, Santos: A brief survey of methods for solving nonlinear least-squares problems, 2019.** 13 pages, open access. Mostly structured quasi-Newton methods, which keep the Gauss-Newton part of the Hessian and approximate the rest. *For the readers:* a pointer to what lies between FUMILI (Gauss-Newton) and MIGRAD (full quasi-Newton). — [Numer. Algebra Control Optim. 9, 1-13, doi:10.3934/naco.2019001](https://doi.org/10.3934/naco.2019001) [record]
- **Transtrum, Sethna: Improvements to the Levenberg-Marquardt algorithm, 2012.** Geodesic acceleration, controlled uphill steps and Broyden updates of the Jacobian. Result: changes that speed up convergence tend to reduce robustness against the start point, and the other way round. Open-source code is mentioned (licence not checked). *For the readers:* a published example of exactly their dilemma, that a change helps on one criterion and hurts on another. — [arXiv:1201.5885](https://arxiv.org/abs/1201.5885) [page]
- **Gould, Rees, Scott: regularized tensor-Newton method for nonlinear least squares, 2019.** Convergence and complexity analysis of a method of the group that develops RALFit. — [Comput. Optim. Appl. 73, 1-35, doi:10.1007/s10589-019-00064-2](https://doi.org/10.1007/s10589-019-00064-2) [record]

**Derivative-free optimization**

- **Larson, Menickelly, Wild: Derivative-free optimization methods, Acta Numerica 28, 287-404, 2019.** The standard survey: deterministic and randomized methods, problems with structure (including compositions such as least squares), noisy output, constraints. Free on arXiv. *For the readers:* the single best overview to read for costs without analytic derivatives. — [arXiv:1904.11585](https://arxiv.org/abs/1904.11585) [page]
- **Conn, Scheinberg, Vicente: Introduction to Derivative-Free Optimization, 2009.** Sampling and model-based methods, including a modified Nelder-Mead with convergence analysis. Not free. *For the readers:* background for SIMPLEX. — [SIAM, doi:10.1137/1.9780898718768](https://doi.org/10.1137/1.9780898718768) [record]
- **Audet, Hare: Derivative-Free and Blackbox Optimization, 2017; a new edition is registered for 2026.** Not free. It contains the warning that accuracy profiles ignore the number of calls (quoted in Fasano et al., below). — [2026 edition, doi:10.1007/978-3-032-00906-7](https://doi.org/10.1007/978-3-032-00906-7), [2017 edition, chapter 1](https://doi.org/10.1007/978-3-319-68913-5_1) [record]
- **Dzahini, Rinaldi, Royer, Zeffiro: Direct-search methods in the year 2025.** Survey with emphasis on theory, line-search variants, probabilistic methods and noise. Free on arXiv. *For the readers:* only relevant for a successor of SIMPLEX with convergence guarantees. — [arXiv:2403.05322](https://arxiv.org/abs/2403.05322) [page], [EURO J. Comput. Optim. 13, 100110](https://doi.org/10.1016/j.ejco.2025.100110) [record]
- **Rios, Sahinidis: Derivative-free optimization: a review of algorithms and comparison of software implementations, 2012/2013.** 22 implementations, 502 problems with bounds, 112 448 solved instances; all solvers get worse with growing dimension. Open access. *For the readers:* a model for large comparisons with limits on the parameters, but the focus is on global solutions within 2500 calls. — [J. Glob. Optim. 56, 1247-1293, doi:10.1007/s10898-012-9951-y](https://doi.org/10.1007/s10898-012-9951-y) [record]
- **Cartis, Roberts: A derivative-free Gauss-Newton method, 2019.** DFO-GN builds linear models of the residuals by interpolation; comparable in calls to solvers with quadratic models. Open access. *For the readers:* the modern alternative for expensive least-squares costs without derivatives. — [Math. Prog. Comp. 11, 631-674, doi:10.1007/s12532-019-00161-7](https://doi.org/10.1007/s12532-019-00161-7) [record]

**Numerical derivatives (directly relevant to MIGRAD)**

- **Shi, Xuan, Oztoprak, Nocedal: numerical performance of finite-difference-based methods, 2021/2022.** Standard solvers with finite differences, whose interval is set from the noise level and a bound on higher derivatives, are compared with NEWUOA, DFO-LS and COBYLA. The authors conclude that finite differences were dismissed too quickly. *For the readers:* the strongest recent support for the basic design of MIGRAD, and a recipe for its step sizes. — [arXiv:2102.09762](https://arxiv.org/abs/2102.09762) [page], [Optim. Methods Softw. 38, 289-311](https://doi.org/10.1080/10556788.2022.2121832) [record]
- **Moré, Wild: Estimating Computational Noise, 2011; Estimating Derivatives of Noisy Simulations, 2012.** *For the readers:* the source for choosing a difference step from a measured noise level. — [SIAM J. Sci. Comput. 33, 1292-1314](https://doi.org/10.1137/100786125), [ACM TOMS 38, 1-21](https://doi.org/10.1145/2168773.2168777) [record]
- **Berahas, Cao, Choromanski, Scheinberg: A Theoretical and Empirical Comparison of Gradient Approximations in Derivative-Free Optimization, 2021.** — [Found. Comput. Math. 22, 507-560, doi:10.1007/s10208-021-09513-z](https://doi.org/10.1007/s10208-021-09513-z) [record]

**Other recent overviews**

- **Yuan: Recent advances in trust region algorithms, 2015.** Survey, 33 pages. Not free at the publisher. *For the readers:* short update to Conn-Gould-Toint. — [Math. Program. 151, 249-281, doi:10.1007/s10107-015-0893-2](https://doi.org/10.1007/s10107-015-0893-2) [record]
- **Cartis, Gould, Toint: Evaluation Complexity of Algorithms for Nonconvex Optimization, 2022.** Worst-case numbers of evaluations. *For the readers:* theory, little help for deciding between variants in practice. — [SIAM, doi:10.1137/1.9781611976991](https://doi.org/10.1137/1.9781611976991) [record]
- **Kochenderfer, Wheeler: Algorithms for Optimization, 2019; second edition dated January 2027.** Free PDF of both editions under CC BY-NC-ND. *For the readers:* a readable free introduction. — [algorithmsbook.com](https://algorithmsbook.com/optimization/) [page]
- **Bottou, Curtis, Nocedal: Optimization Methods for Large-Scale Machine Learning, 2018.** Free on arXiv. It states that large-scale machine learning is a setting where conventional gradient-based methods typically falter and stochastic gradients dominate. *For the readers:* explains why advice from machine learning does not carry over to fits with at most 100 parameters. — [SIAM Review 60, 223-311, doi:10.1137/16M1080173](https://doi.org/10.1137/16m1080173) [record]

### Inferences
- Reading order for a maintainer: Dennis-Schnabel (numerical derivatives and stopping), Nocedal-Wright (updates and globalization), Shi et al. (step sizes), Larson et al. (alternatives).
- None of the optimization surveys listed here advertises parameter uncertainties as a topic in its abstract. That part is covered by the regression literature (Seber-Wild, Hansen et al.) and by the profile-likelihood literature, for example [Raue et al. 2009, doi:10.1093/bioinformatics/btp358](https://doi.org/10.1093/bioinformatics/btp358) [record].

### Gaps
- No survey dedicated to bound-constrained local optimization was found. Starting points are single-method papers, for example [Hager, Zhang 2006, doi:10.1137/050635225](https://doi.org/10.1137/050635225) and [Byrd, Lu, Nocedal, Zhu 1995 (L-BFGS-B), doi:10.1137/0916069](https://doi.org/10.1137/0916069) [record].
- The paywalled books were not opened. The remarks on their content rest on tables of contents, abstracts and general knowledge.

## What is the accepted methodology for benchmarking optimizers, and how does one decide that a change is an improvement?

### Takeaway
Performance profiles are the standard for speed plus robustness, data profiles for a limited number of function calls. The literature has one direct answer to the readers' question: to compare a new version of an algorithm with the old one, use about 100 or more problems (20 are enough only for comparing different algorithms). No source gives a formal acceptance rule. What can be combined from them is: two versions at a time, paired per problem, several perturbed starts, fixed settings, several tolerances, and a resampling of the problem set to see whether the result is stable.

### Cited Findings

**Profiles**

- **Dolan, Moré: Benchmarking optimization software with performance profiles, 2002.** For every solver, the fraction of problems solved within a factor τ of the best solver on that problem. Free on arXiv. — [Math. Program. 91, 201-213, doi:10.1007/s101070100263](https://doi.org/10.1007/s101070100263) [record], [arXiv:cs/0102001](https://arxiv.org/abs/cs/0102001) (link not opened, found by search). Definition as described in [Beiranvand et al.](https://arxiv.org/pdf/1709.08242) [read]
- **Dolan, Moré, Munson: Optimality Measures for Performance Profiles, 2006.** Requires scale invariance and arrives at a convergence test that mixes absolute and relative errors. *For the readers:* supports one common test applied to all solvers in place of each solver's own stopping rule. — [SIAM J. Optim. 16, 891-909, doi:10.1137/040608015](https://doi.org/10.1137/040608015) [record]
- **Moré, Wild: Benchmarking Derivative-Free Optimization Algorithms, 2009.** Introduces data profiles for a limited budget of calls, together with a convergence test based on the decrease of the function value, on smooth, noisy and piecewise-smooth problems. Code and problems: BSD-3-Clause. *For the readers:* the right standard for expensive costs. — [SIAM J. Optim. 20, 172-191, doi:10.1137/080724083](https://doi.org/10.1137/080724083) [record], [BenDFO repository](https://github.com/POptUS/BenDFO) [page]
- Data profiles count calls in units of n+1, one simplex gradient. The curve of one solver does not depend on the other solvers, unlike in performance profiles. — [Beiranvand et al.](https://arxiv.org/pdf/1709.08242) [read]
- **Gould, Scott: A Note on Performance Profiles for Benchmarking Software, 2016.** Uses a real application and a small artificial example to show that relative performance must be read from profiles with caution. — [ACM TOMS 43, 1-5, doi:10.1145/2950048](https://doi.org/10.1145/2950048) [record]. The consequence, as reported by [Beiranvand et al.](https://arxiv.org/pdf/1709.08242) [read]: only comparisons with the best solver are valid; the order of the second and third can switch when the best is removed, so a new profile without it is needed.
- Further criticism: the definition of "solved" can change the picture substantially, and performance profiles make no sense for runs with a fixed budget. — [Beiranvand et al.](https://arxiv.org/pdf/1709.08242) [read]
- **Fasano, Piermarini, Roma: Quality Profiles and Test Set Profiles, 2026 (preprint, v2 December 2026).** Quality profiles compare the final function values and keep problems on which solvers end in different minima. Test set profiles resample the problem set by bootstrap and plot the variance of the profile: a large variance means that a small change of the problem set can change the ranking. They repeat the warning that accuracy profiles ignore the cost in calls. MATLAB code under GPL-3.0. *For the readers:* the bootstrap over problems is simple to rewrite and answers "is this difference real?". — [arXiv:2607.16798](https://arxiv.org/pdf/2607.16798) [read]

**Best-practice papers**

- **Beiranvand, Hare, Lucet: Best practices for comparing optimization algorithms, 2017.** The most practical general guide; free on arXiv. — [arXiv:1709.08242](https://arxiv.org/pdf/1709.08242) [read], [Optim. Eng. 18, 815-848](https://doi.org/10.1007/s11081-017-9366-1) [record]. Its advice:
  - *Number of problems:* at least 20 for a benchmark; fewer is a case study. For a new version against the previous version, significantly more, in the order of 100 or more.
  - *Kind of problems:* an easy and a hard group; part of them with known solutions; real problems if the goal is one application, although such sets are often small and hard to generalize from.
  - *Hidden structure:* about half of the Moré-Garbow-Hillstrom problems have solutions at integer coordinates. Shift the problem by a random vector and check that the result stays the same.
  - *Start points:* identical for all solvers, stored outside the test, with small random perturbations. Example: a compass search needs 4 iterations from (0.5, 0.5) on the Beale function and 63 from (0.51, 0.51).
  - *Repeated runs:* treat each run as its own test problem and keep the raw data, rather than storing averages.
  - *Stopping:* use a fixed target or a fixed budget and switch off the solvers' own rules; if that is impossible, name it as a source of error.
  - *Tuning:* not acceptable to tune some solvers and leave others at their defaults.
  - *Unknown minimum:* replace it by the best value found by any solver.
  - *Reporting:* full tables in an appendix, plus at least one of the three profile types.
- **Bartz-Beielstein et al.: Benchmarking in Optimization: Best Practice and Open Issues, 2020 (17 authors).** Eight topics from goals to reproducibility. Statistics: for two algorithms on many problems use paired data and the Wilcoxon signed-rank test (or a paired t-test if its conditions hold), correct for multiple comparisons, and separate statistical from practical significance. Free on arXiv. *For the readers:* the source to cite for the statistical part, written from the perspective of randomized algorithms. — [arXiv:2007.03488](https://arxiv.org/pdf/2007.03488) [read, statistical sections only]
- **Hansen, Auger, Ros, Mersmann, Tušar, Brockhoff: COCO, 2016/2021.** Problems exist as random instances of a function; the measure is the number of calls until given target values are reached. *For the readers:* the idea of random instances (shifted, rotated) of the same problem carries over to fits. — [arXiv:1603.08785](https://arxiv.org/abs/1603.08785) [page], [Optim. Methods Softw. 36, 114-144](https://doi.org/10.1080/10556788.2020.1808977) [record]
- **Hooker: Testing heuristics: We have it all wrong, 1995.** Older classic, listed for the criticism of competitive testing; content not checked. — [J. Heuristics 1, 33-42, doi:10.1007/BF02430364](https://doi.org/10.1007/bf02430364) [record]

**Guidelines from fitting in systems biology (closest to the readers' problems)**

- **Kreutz: Guidelines for benchmarking of optimization-based approaches for fitting mathematical models, 2019.** Four pitfalls and eight guidelines; CC BY. — [Genome Biology 20, doi:10.1186/s13059-019-1887-9](https://doi.org/10.1186/s13059-019-1887-9) [read, through [Europe PMC](https://europepmc.org/article/PMC/PMC6915982)]
  - *Pitfalls:* unrealistic setup; ignored covariates; only case studies; failed convergence cannot be told from a local minimum.
  - Real data are strongly preferred to simulated data, which lack systematic errors and wrong models.
  - It lists 15 covariates that can cause an observed difference, among them the scale of the parameters, limits, start points, tolerances, kind of derivatives and stopping rule.
  - Tuning on the performance measure itself must be avoided; settings are fixed beforehand, by rules that a user could also apply.
  - "Converged" is a threshold on the function value relative to the best known value. Its size should correspond to statistical agreement with the data, and its influence must be tested. Distances between parameters are not suitable when parameters are not identifiable.
  - The expected run time per converged fit combines speed and reliability in one number.
  - Results should become rules such as "method A in case X, otherwise B". If that is not possible, good methods can be run one after the other.
- **Villaverde, Fröhlich, Weindl, Hasenauer, Banga: Benchmarking optimization methods for parameter estimation in large kinetic models, 2019.** Seven models with 36 to 383 parameters, 16 methods, one measure that balances success rate and time. Logarithmic parameters were at least twice as efficient as linear ones; gradient-based local searches beat the gradient-free one. Code on Zenodo. *For the readers:* the scale of a parameter can matter more than the algorithm. — [Bioinformatics 35, 830-838](https://academic.oup.com/bioinformatics/article/35/5/830/5075519) [read, page text partly], [doi:10.1093/bioinformatics/bty736](https://doi.org/10.1093/bioinformatics/bty736)
- **Hass et al. 2019** (collection, see below): 1000 starts per problem. MATLAB's trust-region-reflective method had more converged starts per time than the interior-point method in 18 of 20 problems, and was the only one to find the optimum in 9; the interior-point method was the only one in 2. *For the readers:* even a clear winner loses on some problems, and the authors still recommend it with the other as an alternative. — [Bioinformatics 35, 3073-3082](https://academic.oup.com/bioinformatics/article/35/17/3073/5280731) [read]
- **Raue et al.: Lessons Learned from Quantitative Dynamical Modeling in Systems Biology, 2013.** 15 methods on two models. Multi-start least squares with derivatives from sensitivity equations was best; finite differences gave unreliable results because of the noise of the ODE solver. CC BY. *For the readers:* a counterweight to Shi et al.: numerical derivatives fail when the step is not matched to the noise. — [PLoS ONE 8, e74335, doi:10.1371/journal.pone.0074335](https://doi.org/10.1371/journal.pone.0074335) [read]

**Statistical pitfalls and the decision itself**

- **Liu, Gehrlein, Wang et al.: Paradoxes in Numerical Comparison of Optimization Algorithms, 2020.** Treats problems as voters. Comparing more than two algorithms can give a cycle (A beats B, B beats C, C beats A) or an overall winner that loses each pairwise comparison. How often depends on the number of algorithms and problems. Open access. *For the readers:* with several candidate changes, "wins on most problems" can be contradictory. — [IEEE Trans. Evol. Comput. 24, 777-791, doi:10.1109/TEVC.2019.2955110](https://doi.org/10.1109/tevc.2019.2955110) [record]
- **Paradox-Free Analysis for Comparing the Performance of Optimization Algorithms (Yan, Liu, Li), 2022.** If the test for "solved" does not depend on the set of compared algorithms, several profile methods, including a modified data profile, avoid these paradoxes. *For the readers:* fix the reference minimum of each problem once and do not recompute it from the solvers in the current comparison. — [doi:10.1109/TEVC.2022.3199647](https://doi.org/10.1109/tevc.2022.3199647) [record]
- **Porcelli, Toint: A Note on Using Performance and Data Profiles for Training Algorithms, 2019.** Uses the area of the profiles as an objective to tune the internal parameters of a solver. Gains are possible but not guaranteed. Free on arXiv. *For the readers:* a published way to choose constants in MIGRAD systematically, not one by one. — [arXiv:1711.09407](https://arxiv.org/pdf/1711.09407) [read], [ACM TOMS 45, 1-10](https://doi.org/10.1145/3310362) [record]
- **Practice in mixed-integer programming**, where solver versions are compared routinely: Gurobi advises never to conclude from one run per alternative, but to vary the random seed and compare distributions. In its example the setting with the fastest single run was the worse choice, with a higher median and more variance. — [Gurobi support article](https://support.gurobi.com/hc/en-us/articles/26992650628369) [page]
- **Adegbindin, Dietrich, Pender, Lodi: When Solvers Get Moody, 2026 (preprint).** 100 randomized runs per MIPLIB instance: most are stable, a minority vary strongly. — [arXiv:2610.12876](https://arxiv.org/abs/2610.12876) [page]

**Tools**

- **OptiProfiler** (BSD-3-Clause, Python and MATLAB): draws performance and data profiles and computes scores for any set of solvers, with the S2MPJ problems built in. Its first example compares SciPy's BFGS and Powell. *For the readers:* iminuit could be plugged in with a few lines. — [repository](https://github.com/optiprofiler/optiprofiler), [website](https://www.optprof.com/latest/index.html) [page]. The accompanying preprint could not be opened.
- **BenchmarkProfiles.jl / SolverBenchmark.jl**: the same for Julia; GitHub does not recognize the licence. — [BenchmarkProfiles.jl](https://github.com/JuliaSmoothOptimizers/BenchmarkProfiles.jl) [repository metadata]

### Inferences
A procedure for the readers' decisions, put together from these sources. It is **my synthesis, not a published standard**:

1. State the goal and the acceptance rule before the run, for example "no loss of reliability, fewer calls".
2. Compare only old and new, in pairs on the same problem and start (avoids switching and cycles).
3. Use at least 100 problems. The about 340 CUTEst problems and 620 own fits satisfy this. Count related problems (same model, other data) as one group, otherwise the effective number is overstated.
4. Use 5 to 20 slightly perturbed starts per problem. A deterministic solver has no seed, and the perturbation plays that role: a win that disappears under a 1 % shift is noise.
5. Judge convergence by one outside test: cost minus best known cost, in units of the error definition (for chi-square a small fraction of 1), at several tolerances. Keep the reference values fixed. This is the "statistical agreement" of Kreutz.
6. Report reliability and cost separately: counts of fits gained and lost (sign or McNemar test), and the distribution of the ratio of calls where both succeed (median and tails, Wilcoxon test). Add a data profile.
7. Bootstrap over problem groups for an interval of each number. If it contains zero, the change is not shown to be an improvement; then simpler code wins.
8. Keep a part of the problems for the final check only. Constants tuned on all 620 fits are otherwise judged on their own training data.
9. If gains and losses fall into recognizable classes (limits, noise, degenerate parameters), choose by class or run methods in sequence, in place of one global switch.
10. Check covariance and MINOS results as a separate measure. None of the methodology papers read here defines one.

### Gaps
- No source with a formal acceptance rule for a changed deterministic local solver was found.
- No methodology for benchmarking the quality of parameter uncertainties was found.
- [MIPLIB 2017, doi:10.1007/s12532-020-00194-3](https://doi.org/10.1007/s12532-020-00194-3) [record] selects its problems by a data-driven optimization for diversity and balance. This could help to thin out 620 similar fits, but the full text could not be opened.
- Gould-Scott was not accessible in full; its argument is taken from Beiranvand et al.

## Which test-problem collections exist beyond those already used?

### Takeaway
For fits with real data, limits and up to about 100 parameters, the PEtab benchmark collection is the most valuable addition: 35 problems, 30 of them with at most 100 parameters, BSD-3-Clause, but it needs an ODE simulator. posteriordb is the most interesting source for likelihoods with known uncertainties. Most classic sets (Moré-Garbow-Hillstrom, Hock-Schittkowski, S2MPJ, Ceres, RALFit) overlap with what the readers already have. NIST remains the only collection found that publishes reference parameter errors for classical fits.

### Cited Findings

| Collection | Number and kind | Parameters | Published minimum / errors | Format, access | Licence | Advice |
|---|---|---|---|---|---|---|
| [PEtab benchmark problems](https://github.com/PEtab-dev/petab-benchmark-problems) [page] | 35 ODE models with real data ([overview](https://petab-dev.github.io/petab-benchmark-problems/)) | 3 to 4231; 30 of 35 have ≤ 100 (own count) | nominal values for all estimated parameters (own count); no errors seen | SBML plus TSV tables, Python package in the repository | BSD-3-Clause | **add**, with stored data or a simulator |
| [Hass et al. 2019, original files](https://github.com/Benchmarking-Initiative/Benchmark-Models) [repository metadata] | 20 ODE models with real data; [paper](https://academic.oup.com/bioinformatics/article/35/17/3073/5280731) [read] | 9 to 269 in the text, 260 in the table | fitted parameters yes; identifiability analysed, most models not fully identifiable | Excel, SBML, MATLAB | BSD-3-Clause | use the PEtab version |
| [1100 synthetic ODE problems](https://github.com/niklasneubrand/1100SyntheticBenchmarksODE) [page], Neubrand et al. 2026 | 1100 simulated data sets from 22 published models | not stated on the pages read | identifiability and fits analysed | Data2Dynamics (MATLAB); automatic PEtab export, not checked by the authors | CC BY 4.0 | later; useful for coverage of errors, since the truth is known |
| [BioPreDyn-bench 2015](https://doi.org/10.1186/s12918-015-0144-4) [record] | 6 kinetic models | medium to large | results of specific solvers | several formats | not checked | skip: Hass et al. say most have only simulated data |
| [posteriordb](https://github.com/stan-dev/posteriordb) [page] | 148 posteriors (statistical models with data) | not listed centrally | **57 with reference draws** and means (own count); standard deviations follow from the draws | Stan code plus JSON; R and Python access | BSD-3-Clause, single models may differ | **try**, through Stan's log density |
| [S2MPJ](https://github.com/GrattonToint/S2MPJ) [page]; Gratton, Toint, [arXiv:2407.07812](https://arxiv.org/abs/2407.07812) | most of CUTEst in pure Python, MATLAB, Julia: about 1100 problem files (own count) | as CUTEst, many adjustable | not checked | plain Python files with derivatives, no Fortran | BSD-3-Clause | **use as an easy route** to more CUTEst problems and as a cross-check |
| [OptimizationProblems.jl](https://github.com/JuliaSmoothOptimizers/OptimizationProblems.jl) [page] | 395 problems; 93 marked least squares, 78 of them without constraint functions; 133 with bounds (own count from metadata) | default size ≤ 100 for 363 | best known value for 279 | Julia (JuMP, ADNLPModels) | MPL-2.0 | use the metadata to check minima |
| [NLSProblems.jl](https://github.com/JuliaSmoothOptimizers/NLSProblems.jl) [page] | about 150 files: Moré-Garbow-Hillstrom, Hock-Schittkowski, Lukšan-Vlček in residual form (own count) | mostly small | not checked | Julia | MPL-2.0 | only if residual forms are missing |
| [Moré, Garbow, Hillstrom 1981](https://doi.org/10.1145/355934.355936) [record] | 35 standard functions, most of them sums of squares (number from memory) | small or adjustable | in the paper | Fortran, [Algorithm 566](https://doi.org/10.1145/355934.355943) | ACM algorithm terms, not checked | covered by Moré-Wild and CUTEst |
| [Hock, Schittkowski 1981](https://doi.org/10.1007/978-3-642-48320-2) [record]; [Schittkowski 1987](https://doi.org/10.1007/978-3-642-61582-5) [record] | small nonlinear programs, mostly with constraints | small | in the books | Fortran; many in CUTEst and Julia | no statement found | only the few with limits alone |
| [MINPACK-2, 1992](https://doi.org/10.2172/79972) [record] | problems from real applications (chemical kinetics, elasticity and others) | partly large | in the report (not checked) | Fortran | no statement found | skip |
| [BBOB / COCO](https://coco-platform.org/) [page] | 24 functions in the `bbob` suite, random instances; further suites `bbob-noisy`, [`bbob-boxed`](https://coco-platform.org/testsuites/bbob-boxed/overview.html), `bbob-constrained` | scalable; standard runs 2 to 40 (from memory) | optimum known by construction | C library with Python interface | BSD-3-Clause with exceptions | optional: separates effects of conditioning and noise; not fits |
| [Ceres Solver](https://github.com/ceres-solver/ceres-solver) [page] | example programs for NIST (data shipped), Moré-Garbow-Hillstrom, bundle adjustment | small, or far too large | from the sources | C++ | BSD-style | skip: nothing new |
| [RALFit](https://github.com/ralna/RALFit) [page] | example and unit tests; no separate problem collection in the repository | small | n/a | Fortran, C, Python | BSD-style, 3 clauses | use the solver as a competitor, not as a source |
| [Nevergrad](https://github.com/facebookresearch/nevergrad) [page] | artificial functions and applied black-box problems (photonics, power systems, games, tuning) | varies | mostly unknown | Python | MIT | skip: mostly global, noisy or discrete |
| [Solar, RS13 adapters for OptiProfiler](https://github.com/optiprofiler/optiprofiler) [page] | further libraries for derivative-free solvers | not checked | not checked | Python packages | not checked | optional |
| [EASY-FIT, Schittkowski 2002](https://doi.org/10.1007/s00158-002-0174-6) [record], [book](https://doi.org/10.1007/978-1-4419-5762-7) [record] | data fitting in dynamical systems | not checked | not checked | software system | not checked | availability today unclear |
| [HDS, DarkMachines](https://github.com/DarkMachines/high-dimensional-sampling) [page], [arXiv:2101.04525](https://arxiv.org/abs/2101.04525) | 4 analytic functions (2 to 7 dimensions) and a 12-parameter supersymmetry likelihood as a neural network | 2 to 12 | n/a | Python | MIT | one realistic HEP likelihood, worth a look |

**NIST StRD as reference for errors**

- Each data set comes with two or three start points, values to 11 digits, computed in 128-bit arithmetic and confirmed by at least two programs. A good program should reproduce at least 4 to 5 digits. Parameter standard deviations are listed in the data files. NIST calls the sets an aid to software development and states no licence on the page. — [NIST FAQ](https://itl.nist.gov/div898/strd/general/faq.html) [page]; start points and standard deviations seen in search excerpts of the data files only, for example [MGH10](https://svn.r-project.org/R-packages/trunk/Old/NISTnls/inst/original/MGH10.dat)

**FitBenchmarking** (already used) — Markvardsen et al. 2021, [JOSS 6, 3127, doi:10.21105/joss.03127](https://doi.org/10.21105/joss.03127) [record], [BSD-3-Clause](https://github.com/fitbenchmarking/fitbenchmarking)

### Inferences
- Order of work by benefit per effort: (1) S2MPJ for missing CUTEst problems, no build step; (2) small PEtab models such as Perelson (3 parameters), Salazar-Cavazos (6), Bertozzi (8), Boehm (9), Blasi (9), Rahman (9); (3) the posteriordb cases with reference draws.
- PEtab fills real gaps of the existing sets: limits over many orders of magnitude, estimated noise parameters (a true likelihood, not a plain sum of squares), numerical noise from the ODE solver, and parameters that the data do not determine.
- posteriordb gives a check of HESSE and MINOS that NIST cannot give, because its models are not all least squares. Two cautions: the draws describe a posterior including priors, and densities are often defined in transformed parameters, so the mode and the standard deviation must be compared in the same coordinates.
- For uncertainties the best benchmark is probably self-made: simulate data from known parameters for existing problems and measure the coverage of HESSE and MINOS intervals. The 1100 synthetic problems follow this idea.
- The readers' earlier notes put PEtab aside because it needs a simulator. That cost is real, but it is the only large public set found with real data and limits.

### Gaps
- No collection was found that publishes certified asymmetric (MINOS-like) intervals.
- No public collection of astronomy or particle-physics likelihoods for benchmarking optimizers was found.
- Licences of Hock-Schittkowski, MINPACK-2, BioPreDyn-bench and EASY-FIT stay open.
- The sizes of the posteriordb models were not counted.

## Are there published comparisons that include MINUIT or MIGRAD next to other optimizers?

### Takeaway
Few, all small, and they disagree. No systematic, peer-reviewed comparison of MIGRAD with least-squares solvers and SciPy on a large set of fits was found. The most substantial one is FastFit (preprint, October 2026), where BFGS with exact derivatives is 1.4 to 9 times faster than MIGRAD on three likelihood fits at equal precision.

### Cited Findings

- **Elmarassy, Schmitt, Smith: Accelerating fits in high-energy physics and beyond (FastFit), 2026.** Newton, BFGS and MIGRAD with four ways to set the first Hessian, on three maximum-likelihood models, 1000 fits each, single thread. — [arXiv:2610.35927](https://arxiv.org/pdf/2610.35927) [read]

  | Model (start Hessian "estimate") | BFGS, trust region | MIGRAD, strategy 0 | Ratio | Gradient calls BFGS / MIGRAD | Extra value calls of MIGRAD |
  |---|---:|---:|---:|---:|---:|
  | Gaussian | 85.1 µs | 117 µs | 1.4 | 2.64 / 2.67 | 6.7 |
  | Bs → φμμ, time-independent | 2.26 ms | 10.9 ms | 4.8 | 3.00 / 3.00 | 23 |
  | Bs → φμμ, time-dependent | 7.32 ms | 65.7 ms | 9.0 | 4.87 / 4.86 | 84 |

  - The abstract says "about ten times faster" for some variants. That holds for the hardest of the three models, not for all.
  - Strategy 2 costs much more: 782 ms in place of 65.7 ms on the last model.
  - With an identity matrix as first Hessian, MIGRAD strategy 0 reaches the tolerance in 73 % and 82 % of the two Bs fits; with "exact" or "estimate" in 99.6 to 100 %. The authors point out that this is not a failure to converge, because MIGRAD accepts an EDM up to ten times the goal.
  - Plain BFGS suffers more from an identity start in speed: 931 ms with line search on the last model.
  - The code of the FastFit library was not located.
- **Weinrich et al.: Combined analysis of AMS-02 data, 2020, appendix C.** iminuit against SciPy Powell and conjugate gradient in cosmic-ray chi-square fits, ten start points, growing number of nuisance parameters. MINUIT always reached the minimum with the fewest calls. All got stuck in local minima at times, and the authors use about 100 starts. — [arXiv:2002.11406](https://arxiv.org/pdf/2002.11406) [read]
- **Moneta, Rembser, Zapata: New Developments in Minuit2 (slides, April 2024).** One kind of binned likelihood fit, 7 parameters, 1000 repetitions: Minuit2 better than the SciPy methods, which got worse without gradients (TNC failed in more than 80 %). Fumili2 was fast, with 0 and 1 failures for near and far starts. By the developers of Minuit2, few details. — [CERN Indico](https://indico.cern.ch/event/1388327/contributions/5900878/attachments/2835675/4955370/Minuit2_APR2024.pdf) [read]
- **iminuit documentation, benchmark page.** Minuit2 against NLopt and SciPy on one artificial cost function with 1 to 100 parameters: average in efficiency and accuracy; Powell and CG of SciPy most efficient. — [scikit-hep.org](https://scikit-hep.org/iminuit/benchmark.html) [page]
- **iminuit documentation, SciPy notebook.** 200 toy fits: L-BFGS-B failed less often than MIGRAD, which ran into negative densities; MIGRAD was the fastest in the timing (1.9 ms against 18.5 ms, the latter with a very large spread). — [scikit-hep.org](https://scikit-hep.org/iminuit/notebooks/scipy_and_constraints.html) [page]
- **Planck Collaboration: Planck intermediate results XVI, 2013/2014.** No comparison of optimizers, but a documented use of MIGRAD with about 40 parameters and a noisy cost: the precision of the Boltzmann code had to be raised until the noise was far below 1 in chi-square. *For the readers:* a good realistic test scenario. — [arXiv:1311.1657](https://arxiv.org/pdf/1311.1657) [read]
- **FitBenchmarking** contains MINUIT as one of its packages; its paper describes the tool. — [repository](https://github.com/fitbenchmarking/fitbenchmarking), [doi:10.21105/joss.03127](https://doi.org/10.21105/joss.03127) [record]

**Comparisons that look relevant but do not include MINUIT**

- Varelas, Dahito 2019: eight local SciPy methods and differential evolution on BBOB, with different settings. A larger memory than the default improved L-BFGS-B. — [doi:10.1145/3319619.3326891](https://doi.org/10.1145/3319619.3326891) [record]
- DarkMachines 2021: global optimizers for particle and astrophysics. Differential evolution was consistently good; the best method depends on the function. — [arXiv:2101.04525](https://ar5iv.labs.arxiv.org/html/2101.04525) [read in large part; no MINUIT among the methods]
- Mantid documentation: eight minimizers on NIST, CUTEst and neutron data. Levenberg-Marquardt is recommended as default and a trust-region method where accuracy matters. — [Mantid](https://mantidproject.github.io/docs-nightly/concepts/FittingMinimizers.html) [page]
- Minion (Forschungszentrum Jülich, MIT licence with a restriction on included CEC functions): according to search results its documentation has a notebook with MIGRAD, SciPy's L-BFGS-B and its own version on CEC2017 functions. Not opened, **unverified**. — [repository](https://github.com/khoirulmuzakka/Minion) [page]

### Inferences
- In FastFit, MIGRAD and BFGS need the same number of gradient calls. The gap is the extra value calls of MIGRAD, 23 and 84 per fit. So when a gradient is available, the thing to examine in Minuit2 is where it still evaluates the cost, not its update formula. This explanation is mine, read off the tables.
- That also limits the result: it applies to fits with analytic or automatic derivatives. For the usual numerical derivatives of iminuit users, the value calls of the line search are a small part of the total.
- The earlier notes of the readers quote "strategy 0: only 73 % and 82 % reach the tolerance". This should be qualified: only with an identity start matrix, and partly by design of MIGRAD's stopping rule.
- The contradictions follow the pitfalls described above: one function (documentation page), one kind of fit (ROOT slides), one application (AMS-02), different stopping rules (SciPy notebook). By the criterion of at least 20 problems, all of these are case studies.
- A comparison on several hundred problems, with a common convergence test and data profiles, would fill a real gap in the literature.

### Gaps
- The search for comparisons was limited to a few queries. Comparisons hidden in appendices, as in the AMS-02 paper, are easy to miss.
- No comparison was found that evaluates the uncertainties from HESSE or MINOS against other tools.
