# Derivative-free / model-based optimization, and the HEP and astronomy literature on likelihood minimization

How to read this file. Compiled 2027-01-02. Each entry has a verification level:

- **[F]** full text (or the relevant documentation page) opened and read in the relevant parts
- **[A]** abstract page opened (arXiv, or the abstract in the Crossref/RePEc record); title, authors, year checked; claims limited to the abstract
- **[M]** only the bibliographic record was checked (Crossref by DOI); **content unverified**, so no claim about content is made from it
- **[S]** only seen through a search result; **treat as unverified**

Years: where online and issue year differ, both are given. Licences were read from the GitHub API on 2027-01-02; "NOASSERTION" means GitHub could not classify the licence file, so read it before reuse. "Readers" are the maintainers of iminuit.

## A1. Which model-based derivative-free (DFO) methods exist, and how do they compare with Nelder-Mead and with finite-difference quasi-Newton methods?

### Takeaway
The evidence that quadratic-interpolation trust-region methods (NEWUOA/BOBYQA family) beat Nelder-Mead on smooth and noisy problems is good. The evidence that they beat a quasi-Newton method with finite differences is mixed: on noiseless functions they do not (Shi et al.), on noisy functions they do, clearly against fixed tiny difference steps (PDFO paper) and modestly against noise-aware steps (Shi et al.). So BOBYQA/COBYQA is a well-supported candidate to replace SIMPLEX as **fallback**; the literature does not support replacing MIGRAD as the general **default**.

### Cited Findings

**Benchmarks (the core evidence)**

- **Moré and Wild, "Benchmarking Derivative-Free Optimization Algorithms", SIAM J. Optim. 20 (2009) 172-191** [F, 2008 Argonne preprint]. Classic.
  - Claims: introduces data profiles (fraction of problems solved vs. budget in units of n+1 evaluations) and a convergence test based on decrease relative to the best known value. Compares NEWUOA (model-based), NMSMAX (Nelder-Mead) and APPSPACK (pattern search). — [preprint](https://optimization-online.org/wp-content/uploads/2008/01/1883.pdf), [DOI](https://doi.org/10.1137/080724083)
  - Evidence: smooth problems, accuracy 1e-5: with 10 simplex gradients NEWUOA solves almost 35 % of problems, the other two about 10 %; to solve 50 % of problems the solvers need about 20 (NEWUOA), 35 (Nelder-Mead), 55 (pattern search) simplex gradients. With 100 simplex gradients the gap NEWUOA vs. Nelder-Mead is below 10 %. Deterministic noise of relative size 1e-3: NEWUOA still fastest on about 60 % of problems (about 70 % on smooth ones). On piecewise-smooth problems Nelder-Mead eventually solves *more* problems than NEWUOA. — [preprint](https://optimization-online.org/wp-content/uploads/2008/01/1883.pdf)
  - Limits stated by the authors: at most 12 variables; the Nelder-Mead result deteriorates clearly when the initial simplex is small. — [preprint](https://optimization-online.org/wp-content/uploads/2008/01/1883.pdf)
  - For the readers: directly relevant to the "valid but far from minimum" finding. Part of it may be the initial simplex size, which can be tested cheaply. Data profiles are the right plot for an iminuit benchmark. The problem set is the Moré-Wild least-squares set, so it fits chi-square users. Licence of the original problem code not checked.

- **Rios and Sahinidis, "Derivative-free optimization: a review of algorithms and comparison of software implementations", J. Global Optim. 56 (2013, online 2012) 1247-1293** [A].
  - Claims/evidence: 22 implementations, 502 problems, 112,448 runs, bound-constrained. Within 2,500 evaluations the commercial/global codes TOMLAB/MULTIMIN, GLCCLUSTER, MCS and LGO gave the best average solution quality, on convex problems too. For *refining a near-optimal point* NEWUOA is among the three best. All solvers get worse with increasing dimension. — [RePEc abstract](https://ideas.repec.org/a/spr/jglopt/v56y2013i3p1247-1293.html), [DOI](https://doi.org/10.1007/s10898-012-9951-y)
  - For the readers: supports "multistart/global stage + local refinement", and NEWUOA-type methods as the refinement stage. Problems (GAMS, C, Fortran) and the raw results of every solver are downloadable, without a stated licence. — [data page](https://sahinidis.coe.gatech.edu/dfo)

- **Shi, Xuan, Oztoprak, Nocedal, "On the numerical performance of finite-difference-based methods for derivative-free optimization", Optim. Methods Softw. 38 (2023, online 2022) 289-311; arXiv:2102.09762** [F]. **The most important paper for the "better default?" question.** (The arXiv title is slightly different.)
  - Claims: finite differences inside standard optimizers were dismissed too early by the DFO literature.
  - Evidence, noiseless: forward-difference L-BFGS needs *fewer* function evaluations than NEWUOA on the majority of the unconstrained problems, although it pays n evaluations per gradient. For least squares, DFO-LS and finite-difference Levenberg-Marquardt (LMDER code) are comparable; DFO-LS is better early, LM has much lower overhead (for n=m=5: 0.002 s vs. 0.127 s). — [arXiv](https://arxiv.org/abs/2102.09762)
  - Evidence, noisy (additive uniform noise 1e-1 to 1e-7): NEWUOA is more efficient and more accurate than finite-difference L-BFGS, "not by a wide margin" in the authors' summary, and it needs no knowledge of the noise level. DFO-LS is more accurate than LM with fixed curvature estimates, but LM wins on most problems once the curvature estimates used for the step size are ideal. — [arXiv](https://arxiv.org/abs/2102.09762)
  - Stated limits: one established code per class, one noise model, default options, no nonsmooth problems, no restarts.
  - For the readers: MIGRAD is exactly an "FD quasi-Newton" method. The result says (i) keep it as default, (ii) the gap under noise is caused by the *difference step*, hence improving step selection in Minuit2 is an alternative to changing the algorithm. Finite differences also parallelize trivially; NEWUOA does not.

- **Ragonneau and Zhang, "PDFO: a cross-platform package for Powell's derivative-free optimization solvers", Math. Program. Comput. 16 (2024) 535-559; arXiv:2302.13246** [F].
  - Claims: Python/MATLAB interface to COBYLA, UOBYQA, NEWUOA, BOBYQA, LINCOA, with bug fixes; good readable overview of all five methods.
  - Evidence vs. finite differences (SciPy 1.11.3 BFGS and CG, multiplicative Gaussian noise): noiseless, PDFO is more efficient, BFGS solves slightly more problems. At relative noise of only 1e-10 and 1e-8, SciPy's default BFGS/CG deteriorate strongly; noise-adapted steps help a lot but stay behind PDFO. — [arXiv](https://arxiv.org/abs/2302.13246)
  - Bugs fixed in Powell's Fortran: endless loops when NaN appears, memory errors from uninitialized indices. They were seen with CUTEst problems including DANWOODLS and GAUSS1LS, which are *fitting* problems. — [arXiv](https://arxiv.org/abs/2302.13246)
  - **Conflict to report:** PDFO paper says the DFO advantage under noise is significant; Shi et al. say modest. Differences: noise model (multiplicative vs. additive), SciPy BFGS vs. own L-BFGS with noise-aware steps.
  - For the readers: the noise level 1e-10 to 1e-8 is the range that matters for sums over many events. This is also evidence for the scipy.optimize audit: the fixed step `sqrt(eps)` is the weak point. Code BSD-3-Clause ([repo](https://github.com/pdfo/pdfo)).

- **Brockhoff and Villain, "Benchmarking Powell's Legacy: Performance of Five Derivative-Free Solvers in pdfo on the bbob Test Suite", GECCO Companion 2025, 1833-1841** [M; content S]. Bibliographic data checked ([DOI](https://doi.org/10.1145/3712255.3734343)); the publisher page refused access. According to the abstract as shown by a search result: BOBYQA, LINCOA and NEWUOA behave alike and are about five times slower than SciPy SLSQP and BFGS; UOBYQA (full quadratic model) is the best of the five and beats SLSQP/BFGS at larger budgets; COBYLA is clearly worst. **Get the paper before citing these numbers.** If right, it agrees with Shi et al. for noiseless functions.

- **Arnoud, Guvenen, Kleineberg, "Benchmarking Global Optimizers", NBER WP 26340 (2019)** [A]. Seven global optimizers plus three local methods on test functions and on a real moment-based estimation. The multistart method TikTak was best overall; success depends strongly on problem and budget. — [RePEc](https://econpapers.repec.org/RePEc:nbr:nberwo:26340). A 2023 revision appears to rank the methods differently [S]. For the readers: independent support for multistart with a good local method.

**The methods**

- **Powell, "The NEWUOA software for unconstrained optimization without derivatives" (2006), pp. 255-297** [M]. Classic. — [DOI](https://doi.org/10.1007/0-387-30065-1_16)
- **Powell, "The BOBYQA algorithm for bound constrained optimization without derivatives", report DAMTP 2009/NA06, posted 2010** [A]. Quadratic model interpolating typically 2n+1 points; remaining freedom fixed by the smallest change of the second-derivative matrix; lower bound on the trust-region radius keeps the points apart and limits damage from rounding errors; RESCUE procedure after severe loss of accuracy; tests with 10 to 320 variables. — [Optimization Online](https://optimization-online.org/2010/05/2616/). For the readers: needs only about one new evaluation per iteration after 2n+1 initial ones, and handles limits **without** a variable transformation.
- **Powell, "A direct search optimization method that models the objective and constraint functions by linear interpolation" (COBYLA, 1994), 51-67** [M]. — [DOI](https://doi.org/10.1007/978-94-015-8330-5_4). Linear models only; see the benchmark above for why it is not a good general fallback.
- **PRIMA, Zhang, software, 2023, DOI 10.5281/zenodo.8052654** [F, project page]. Modernized reference implementation of Powell's five solvers. Lists problems of the F77 originals: endless loops, segmentation faults, COBYLA not returning the best point. States better solutions with fewer evaluations in general (profiles, no numbers), but also that F77 may be *faster in wall time when evaluations are cheap*. SciPy 1.16 replaced the F77 COBYLA by the Python translation of PRIMA. Interfaces: Fortran, C, Python, MATLAB, Julia. BSD-3-Clause. — [repo](https://github.com/libprima/prima). There is no PRIMA paper that I could find; the "Zhang 2023" reference is the software. For the readers: a C interface under BSD is technically the easiest route to a compiled BOBYQA.
- **Ragonneau, "Model-Based Derivative-Free Optimization Methods and Software", PhD thesis 2022, arXiv:2210.12018 (COBYQA)** [A]. Trust-region SQP with quadratic interpolation models for general constraints; always respects bounds; experiments show advantages over Powell's solvers and the thesis calls it a successor to COBYLA. — [arXiv](https://arxiv.org/abs/2210.12018), [project](https://www.cobyqa.com/stable/). BSD-3-Clause, pure Python. In SciPy since 1.14 as `minimize(method="COBYQA")`; defaults: initial radius 1.0, final radius 1e-6, at most 500 n evaluations. — [SciPy docs](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyqa.html). For the readers: **can be tried today through `Minuit.scipy(method="COBYQA")`, since that function takes SciPy method names (I did not run it)**; the default radius 1.0 assumes well-scaled parameters, so scale by the step sizes.
- **Ragonneau and Zhang, "An optimal interpolation set for model-based derivative-free optimization methods", Optim. Methods Softw. 39 (2024) 898-910; arXiv:2302.09992** [A]. Proves that the usual initial set (x0 and steps along the axes) is optimal in a well-poisedness sense. — [arXiv](https://arxiv.org/abs/2302.09992). For the readers: MIGRAD's seed already evaluates x0 ± step along each axis, so a fallback could reuse these points.
- **Cartis, Fiala, Marteau, Roberts, "Improving the Flexibility and Robustness of Model-based Derivative-free Optimization Solvers", ACM TOMS 45 (2019) 32; arXiv:1804.00154 (DFO-LS and Py-BOBYQA)** [F]. Details in A3. — [arXiv](https://arxiv.org/abs/1804.00154), [DOI](https://doi.org/10.1145/3338517). Both codes are **GPL-3.0** ([dfols](https://github.com/numericalalgorithmsgroup/dfols), [pybobyqa](https://github.com/numericalalgorithmsgroup/pybobyqa)): usable as optional comparison or plugin, not for copying into iminuit.
- **Cartis and Roberts, "A derivative-free Gauss-Newton method", Math. Program. Comput. 11 (2019) 631-674; arXiv:1710.11005 (DFO-GN)** [A]. Linear interpolation model for each residual inside a trust region; similar number of evaluations as the Zhang-Conn-Scheinberg method with quadratic residual models, but much faster and better scaling. — [arXiv](https://arxiv.org/abs/1710.11005). For the readers: this is the derivative-free analogue of FUMILI; superseded by DFO-LS.
- **Zhang, Conn, Scheinberg, "A Derivative-Free Algorithm for Least-Squares Minimization", SIAM J. Optim. 20 (2010) 3555-3576** [A]. Framework with one interpolation model per residual, global convergence, numerical advantage over codes that ignore the structure and over finite-difference codes. — [DOI](https://doi.org/10.1137/09075531X)
- **Wild, "POUNDERS in TAO: Solving Derivative-Free Nonlinear Least-Squares Problems with POUNDERS" (2017), ch. 40, 529-539** [M]. — [DOI](https://doi.org/10.1137/1.9781611974683.ch40). Maintained descendants are in [POptUS/IBCDFO](https://github.com/POptUS/IBCDFO), licence file MIT.
- **Larson, Menickelly, Wild, "Derivative-free optimization methods", Acta Numerica 28 (2019) 287-404; arXiv:1904.11585** [F, Nelder-Mead and model sections]. The standard modern review; covers deterministic, randomized, noisy and constrained problems. — [arXiv](https://arxiv.org/abs/1904.11585). Best single citation for a design document.
- **Conn, Scheinberg, Vicente, "Introduction to Derivative-Free Optimization", SIAM 2009** [M]. Textbook. — [DOI](https://doi.org/10.1137/1.9780898718768)
- **Cartis and Roberts, "Scalable subspace methods for derivative-free nonlinear least-squares optimization", Math. Program. 199 (2023, online 2022) 461-524** [M]. Lead for 100 or more parameters. — [DOI](https://doi.org/10.1007/s10107-022-01836-1)
- **Audet and Dennis, "Mesh Adaptive Direct Search Algorithms for Constrained Optimization", SIAM J. Optim. 17 (2006) 188-217** [A]. MADS: polling in an asymptotically dense set of directions; convergence theory for nonsmooth functions; constraints by treating infeasible points as infinite. — [DOI](https://doi.org/10.1137/040603371)
- **Audet, Le Digabel, Rochon Montplaisir, Tribes, "Algorithm 1027: NOMAD Version 4", ACM TOMS 48 (2022) 1-22; arXiv:2104.11627** [A]. Redesign with parallel evaluations and restarts; performance kept at the level of version 3. LGPL-3.0. — [arXiv](https://arxiv.org/abs/2104.11627), [repo](https://github.com/bbopt/nomad). For the readers: designed for expensive, nonsmooth black boxes; smooth chi-square fits are not its target.
- **Kelley, "Implicit Filtering", SIAM 2011** [M]. — [DOI](https://doi.org/10.1137/1.9781611971903). Idea relevant here (from general knowledge, not checked in the book): quasi-Newton with differences whose step is reduced gradually.

### Inferences
- For a fallback after MIGRAD fails, BOBYQA-type methods look better than Nelder-Mead on every criterion the readers care about: evaluation count, accuracy, explicit model, native bounds, sensible behaviour under noise. The quadratic model also gives a predicted decrease, which could be turned into a *meaningful* EDM; that is my inference, no source tests it.
- As default for noiseless, cheap likelihoods there is no published advantage over finite-difference quasi-Newton, and wall-time overhead can be higher.
- For chi-square fits with access to residuals, a structured method (LM, FUMILI, DFO-LS) is the right comparison, not BOBYQA.

### Gaps
- No published benchmark includes MIGRAD together with NEWUOA/BOBYQA/COBYQA. The readers' own test fits would fill a real gap.
- Published tests mostly measure decrease of the function, not whether EDM < 0.002 or whether the covariance is right.
- Rios-Sahinidis full text, Brockhoff-Villain full text and the POUNDERS chapter were not accessible.

## A2. What is known about failures of Nelder-Mead, and about better simplex variants?

### Takeaway
Failure of Nelder-Mead on smooth, strictly convex functions of two variables is proven, and its usual stopping tests cannot detect it. Remedies exist (sufficient-decrease test with oriented restart, dimension-dependent coefficients, embedding in a convergent method), but benchmarks favour model-based methods over repaired simplex methods. MINUIT's own manual has warned for decades about SIMPLEX.

### Cited Findings
- **Nelder and Mead, "A Simplex Method for Function Minimization", Comput. J. 7 (1965) 308-313** [M]. Classic. — [DOI](https://doi.org/10.1093/comjnl/7.4.308). The review states that they stop when the standard error of the function values at the vertices is small, while others use the size of the simplex. — [Larson et al.](https://arxiv.org/abs/1904.11585)
- **McKinnon, "Convergence of the Nelder-Mead Simplex Method to a Nonstationary Point", SIAM J. Optim. 9 (1998) 148-158** [A]. Family of two-variable functions, some strictly convex with up to three continuous derivatives. The method repeats inside contractions with the best vertex fixed; the simplex collapses to a line orthogonal to steepest descent. Cannot happen *in this way* for functions with more than three continuous derivatives. — [DOI](https://doi.org/10.1137/S1052623496303482). Usable as a test: the function is a one-line formula.
- **Lagarias, Reeds, Wright, Wright, "Convergence Properties of the Nelder-Mead Simplex Method in Low Dimensions", SIAM J. Optim. 9 (1998) 112-147** [A]. Convergence to the minimizer proven in one dimension for strictly convex functions; only limited results in two. — [DOI](https://doi.org/10.1137/S1052623496303470)
- **Lagarias, Poonen, Wright, "Convergence of the restricted Nelder-Mead algorithm in two dimensions", SIAM J. Optim. 22 (2012) 501-532; arXiv:1104.0350** [A]. *Without expansion steps*, convergence in two dimensions for twice-differentiable functions with positive-definite Hessian and bounded level sets. — [arXiv](https://arxiv.org/abs/1104.0350)
- **Kelley, "Detection and Remediation of Stagnation in the Nelder-Mead Algorithm Using a Sufficient Decrease Condition", SIAM J. Optim. 10 (1999) 43-55** [A]. A cheap test for sufficient decrease detects stagnation; remedy is an *oriented restart* with a small orthogonal simplex; also covers small noise on a smooth function. — [DOI](https://doi.org/10.1137/S1052623497315203). The review notes that restarts still do not guarantee convergence. — [Larson et al.](https://arxiv.org/abs/1904.11585). For the readers: the smallest change that addresses "reports valid, is not at the minimum".
- **Price, Coope, Byatt, "A Convergent Variant of the Nelder-Mead Algorithm", J. Optim. Theory Appl. 113 (2002) 5-19** [M]; embeds the simplex steps in a convergent method with positive spanning sets according to [Larson et al.](https://arxiv.org/abs/1904.11585). — [DOI](https://doi.org/10.1023/A:1014849028575)
- **Gao and Han, "Implementing the Nelder-Mead simplex algorithm with adaptive parameters", Comput. Optim. Appl. 51 (2012, online 2010) 259-277** [M; content partly from the review and a search result]. Expansion, contraction and shrink coefficients depend on the dimension; descent property of expansion/contraction for uniformly convex functions; better than standard for high dimension. — [record](https://econpapers.repec.org/RePEc:spr:coopap:v:51:y:2012:i:1:p:259-277), [DOI](https://doi.org/10.1007/s10589-010-9329-3)
- **Audet and Tribes, "Mesh-based Nelder-Mead algorithm for inequality constrained optimization", Comput. Optim. Appl. 71 (2018) 331-352** [M]. — [DOI](https://doi.org/10.1007/s10589-018-0016-0)
- **Galántai, "Convergence of the Nelder-Mead method", Numer. Algorithms 90 (2022, online 2021) 1043-1072** [A]. Matrix formulation, examples of different failure modes, convergence theorem for the *simplex sequence*, key assumption proven up to 8 dimensions. — [DOI](https://doi.org/10.1007/s11075-021-01221-7). **Galántai, "A Stochastic Convergence Result for the Nelder-Mead Simplex Method", Mathematics 11 (2023) 1998** [A]: vertices converge to a common limit point with probability one. — [DOI](https://doi.org/10.3390/math11091998). Note for the readers: convergence to a common point is *not* convergence to the minimum; a small simplex therefore proves nothing about validity.
- **MINUIT on its own SIMPLEX (James, reference manual D506, v94.1, 1994)** [F]. SIMPLEX is usually much slower than MIGRAD, tolerates gross fluctuations, gives no reliable errors, cannot be expected to converge accurately in finite time, and its EDM is "largely fantasy". The manual also says that calling SIMPLEX after MIGRAD has failed is seldom of any use. SIMPLEX's default tolerance is 0.1 UP in EDM, compared with 0.001 · 0.1 · UP for MIGRAD. — [manual on INSPIRE](https://inspirehep.net/files/6dc93850d19776251caffa506d4e7c27). The current ROOT page repeats the warning about the EDM. — [ROOT 6.40](https://root.cern.ch/doc/v640/Minuit2Page.html)
- **Sherpa's documentation** says of its own neldermead that both stopping criteria (close function values, small simplex) can mislead for badly scaled functions. — [ahelp](https://cxc.cfa.harvard.edu/sherpa/ahelp/neldermead.html) [F]

### Inferences
- The readers' "about half of the fits" finding is consistent with what the author of MINUIT wrote. The defensible fix is not to let SIMPLEX alone claim validity: always follow with MIGRAD or HESSE, or report "not verified".
- iminuit's `migrad(iterate=5, use_simplex=True)` runs SIMPLEX between attempts. This is precisely the step that the manual calls seldom useful, so it is the natural place to try BOBYQA/COBYQA.
- If SIMPLEX stays: larger initial simplex, Kelley test, restart from the best point with a fresh simplex, adaptive coefficients above roughly 5-10 parameters.

### Gaps
- No study of the false-success *rate* of Nelder-Mead on likelihood fits was found.
- No direct benchmark of adaptive or restarted Nelder-Mead against BOBYQA/COBYQA was found.

## A3. How do these methods handle noise, bounds and restarts, and what stopping tests do they use?

### Takeaway
Powell-type methods stop when the trust-region radius reaches a user-set final value, i.e. on a *parameter scale*, not on an estimated distance in function value. Restarts from the best point with an enlarged radius are the most effective remedy for noise. Finite-difference methods can be made competitive if the step follows a measured noise level, and this technique is directly transferable to Minuit2.

### Cited Findings

**Model-based methods**
- **DFO-LS / Py-BOBYQA paper (Cartis et al. 2019)** [F]: under noise the trust region shrinks although the minimum is not reached (shown on Osborne 1 with 1 % noise). Restarts triggered by automatically detected stagnation beat sample averaging and regression models, cost little, and do not slow the early phase; "soft" restarts keep most interpolation points. Termination: small objective (least squares), radius ≤ rho_end, slow progress, all interpolation values within the noise level; give up after 10 restarts without improvement. — [arXiv](https://arxiv.org/abs/1804.00154)
- **Py-BOBYQA user guide** [F]: default `rhobeg` = 0.1 max(|x0|,1), `rhoend` = 1e-8; `objfun_has_noise=True` switches on restarts and a full quadratic model; bounds are never violated; optional scaling to the bounds; `seek_global_minimum` restarts with growing radius; separate exit flags for budget, slow progress and "false success". — [guide](https://numericalalgorithmsgroup.github.io/pybobyqa/build/html/userguide.html). For the readers: the separate "false success" status is a good model for structured status reporting.
- **Cartis, Roberts, Sheridan-Methven, "Escaping local minima with local derivative-free methods: a numerical investigation", Optimization 71 (2022) 2343-2373; arXiv:1812.11343** [A]: Py-BOBYQA with restarts competes with global solvers on small test problems, with and without noise, and is best for high accuracy. — [arXiv](https://arxiv.org/abs/1812.11343)
- **Hough and Roberts, "Model-Based Derivative-Free Methods for Convex-Constrained Optimization", SIAM J. Optim. 32 (2022) 2552-2579; arXiv:2111.05443** [A]: uses feasible points only; convergence theory; good results for least squares. — [arXiv](https://arxiv.org/abs/2111.05443)

**Noise-aware finite differences (alternative to changing the algorithm)**
- **Moré and Wild, "Estimating Computational Noise", SIAM J. Sci. Comput. 33 (2011) 1292-1314** [A]: ECnoise measures the noise of a deterministic computed function from a few evaluations (difference table). — [DOI](https://doi.org/10.1137/100786125)
- **Moré and Wild, "Estimating Derivatives of Noisy Simulations", ACM TOMS 38 (2012) 19** [A]: provably near-optimal step from that noise level. — [DOI](https://doi.org/10.1145/2168773.2168777)
- **Moré and Wild, "Do you trust derivatives or differences?", J. Comput. Phys. 273 (2014) 268-277** [M; content S]: accuracy limits of derivatives and differences as function of noise. — [DOI](https://doi.org/10.1016/j.jcp.2014.04.056)
- **Gill, Murray, Saunders, Wright, "Computing Forward-Difference Intervals for Numerical Optimization", SIAM J. Sci. Stat. Comput. 4 (1983) 310-321** [A]. Classic: standard steps fail for badly scaled problems; algorithm to compute one step per parameter. — [DOI](https://doi.org/10.1137/0904025)
- **Shi, Xie, Xuan, Nocedal, "Adaptive Finite-Difference Interval Estimation for Noisy Derivative-Free Optimization", SIAM J. Sci. Comput. 44 (2022) A2302-A2321; arXiv:2110.06380** [A]: bisection on a ratio of truncation to noise error, no explicit higher derivatives, works for any difference formula; robust with L-BFGS on noisy CUTEst problems. — [arXiv](https://arxiv.org/abs/2110.06380). **Most directly implementable idea for Minuit2's numerical gradient.**
- **Berahas, Byrd, Nocedal, "Derivative-Free Optimization of Noisy Functions via Quasi-Newton Methods", SIAM J. Optim. 29 (2019) 965-993; arXiv:1803.10173** [A]: finite-difference BFGS with ECnoise-based steps and a *recovery procedure when the line search fails*; compared with an interpolating trust-region method. — [arXiv](https://arxiv.org/abs/1803.10173)
- **Xie, Byrd, Nocedal, "Analysis of the BFGS Method with Errors", SIAM J. Optim. 30 (2020) 182-209; arXiv:1901.09063** [A]: with bounded errors, slightly modified BFGS converges to a neighbourhood whose size is set by the errors. — [arXiv](https://arxiv.org/abs/1901.09063)
- **Shi, Xie, Byrd, Nocedal, "A Noise-Tolerant Quasi-Newton Algorithm for Unconstrained Optimization", SIAM J. Optim. 32 (2022) 29-55; arXiv:2010.04352** [A]: noise can corrupt the BFGS update and the line search; cure is to lengthen the interval over which gradient differences are taken. — [arXiv](https://arxiv.org/abs/2010.04352). For the readers: explains how MIGRAD's matrix can go bad close to the minimum.
- **Berahas, Cao, Choromanski, Scheinberg, "A Theoretical and Empirical Comparison of Gradient Approximations in Derivative-Free Optimization", Found. Comput. Math. 22 (2022) 507-560; arXiv:1905.01332** [A]: conditions for finite differences, interpolation and smoothing; the smoothing methods satisfy them only with some probability. — [arXiv](https://arxiv.org/abs/1905.01332)
- **Byatt, Coope, Price, "Effect of limited precision on the BFGS quasi-Newton algorithm", ANZIAM J. 45 (2004) C283-C295** [M; content S]: how the BFGS update is implemented matters with limited precision. — [DOI](https://doi.org/10.21914/anziamj.v45i0.888)

### Inferences
- A physics fallback needs the radius translated: start radius about one user step (≈1σ), final radius about 1e-2 σ to 1e-3 σ, then a MIGRAD/HESSE pass for EDM and covariance. (Cobaya uses a relaxed final radius of 0.05, see B3.)
- Measured noise could replace or complement the user-set `precision`. Minuit2 assumes double precision unless told otherwise (see B1), which is wrong for functions with integration or simulation inside.

### Gaps
- No source treats rounding noise of large likelihood sums specifically in the DFO context.

## B1. Primary references for MINUIT/Minuit2, and papers that analyse or criticize its algorithms

### Takeaway
The manual itself is the best critical source: it names the dependence on accurate first derivatives, blocking at limits, and the meaningless SIMPLEX EDM. Independent quantitative criticism is rare; the three strong sources are Pumplin et al. 2001 (HESSE misled by noise), Procoli 2024 (Minuit caught in local minima/bad starts) and Elmarassy et al. 2026 (MIGRAD slower than modern BFGS, EDM can claim convergence too early).

### Cited Findings

**Primary references**
- **James and Roos, "Minuit - a system for function minimization and analysis of the parameter errors and correlations", Comput. Phys. Commun. 10 (1975) 343-367** [M]. — [DOI](https://doi.org/10.1016/0010-4655(75)90039-9). iminuit's documentation recommends it for the algorithms.
- **James, "MINUIT: Function Minimization and Error Analysis, Reference Manual, Version 94.1", CERN Program Library D506 (1994)** [F]. — [PDF on INSPIRE](https://inspirehep.net/files/6dc93850d19776251caffa506d4e7c27). Key statements (paraphrased):
  - MIGRAD is the best choice for nearly all functions; its main weakness is the dependence on first derivatives and it fails badly if they are inaccurate.
  - Stop when EDM < 0.001 · tolerance · UP, default tolerance 0.1.
  - MINUIT assumes that the function is as accurate as the arithmetic it was compiled with; otherwise it takes rounding noise for signal.
  - Two-sided limits use an arcsine transformation. It turns linear problems into nonlinear ones, adds rounding error, and makes the gradient zero at a limit, so MIGRAD can be **blocked** there. The error matrix transformation is linear and meaningless close to a limit. Advice: avoid limits, or remove them for the error analysis.
- **James, "MINUIT Tutorial: Function Minimization", reprint (2004) from the 1972 CERN Computing and Data Processing School, CERN 72-21** [S, **unverified**: the copy at [riken mirror](https://ftp.riken.jp/Linux/gentoo/distfiles/a7/mntutorial.pdf) did not answer]. Existence confirmed by the reference list of the [ROOT Minuit2 page](https://root.cern.ch/doc/v640/Minuit2Page.html).
- **James and Winkler, "Minuit2 User's Guide"** [F, HTML version]. Same warnings as the manual; square-root transformation for one-sided limits; strategy 0/1/2; `setPrecision` for functions computed less accurately, typical values 1e-5 to 1e-14; the combined minimizer runs MIGRAD and, on failure, SIMPLEX. — [guide](https://root.cern.ch/root/htmldoc/guides/minuit2/Minuit2.html)
- **Hatlo, James, Mato, Moneta, Winkler, Zsenei, "Developments of mathematical software libraries for the LHC experiments", IEEE Trans. Nucl. Sci. 52 (2005) 2818-2822** [M]. The usual citation for Minuit2. — [DOI](https://doi.org/10.1109/TNS.2005.860152)
- **iminuit: Dembinski, Ongmongkolkul et al., Zenodo, DOI 10.5281/zenodo.3949207** [F, docs]. — [docs](https://scikit-hep.org/iminuit/)
- Algorithmic ancestors [M]: **Davidon, "Variable metric method for minimization" (1959)** ([DOI](https://doi.org/10.2172/4252678)); **Davidon, "Variance algorithm for minimization", Comput. J. 10 (1968) 406-410** ([DOI](https://doi.org/10.1093/comjnl/10.4.406)); **Fletcher, "A new approach to variable metric algorithms", Comput. J. 13 (1970) 317-322** ([DOI](https://doi.org/10.1093/comjnl/13.3.317)), cited by the Planck paper as the basis of MIGRAD's switching between updates.
- **James, "Interpretation of the shape of the likelihood function around its minimum", Comput. Phys. Commun. 20 (1980) 29-35** [M]. Cited by CAMEL for the point that the second-derivative matrix is not an error matrix for strongly nonlinear parameters. — [DOI](https://doi.org/10.1016/0010-4655(80)90103-4)

**Analyses and criticism**
- **Pumplin, Stump, Tung, "Multivariate Fitting and the Error Matrix in Global Analysis of Data", arXiv:hep-ph/0008191 (2000, v3 2001)** [F]. **Key source for HESSE.**
  - Claim: with many parameters and numerical noise, MINUIT's Hessian is unreliable.
  - Evidence: global parton-distribution fit, 1295 data points, 16 parameters. Moving from the minimum in 1000 random directions by a distance that should give Δχ² = 5: their iterative Hessian gives 5.4 ± 0.6 for the central 68 %, HESSE gives a very broad distribution, with *negative* Δχ² in some directions. Reason given: HESSE's small steps are misled by small discontinuities of χ²; off-diagonal elements use only one of four corners.
  - Remedy: iterate along eigenvectors, choose steps by a target Δχ², use all four corners (four times the cost for off-diagonals). They report an advantage even without noise. Code was offered at a university URL (not tested). — [arXiv](https://arxiv.org/abs/hep-ph/0008191)
  - For the readers: current Minuit2 (checked in the local iminuit source, `MnHesse.cxx`, `MnStrategy.cxx`) still uses the one-corner formula at strategies 0-2; the four-corner formula exists only at **strategy 3**. The "target Δχ² step" and the random-direction test are directly usable as an accuracy test for HESSE.
- **Fischler and Sachs, "An Object-Oriented Minimization Package for HEP", CHEP 2003, arXiv:hep-ph/0306054** [F]. Argues for a C++ successor (Fermilab project, parallel to Minuit2): MINUIT was hard to maintain and had had no major algorithmic improvement for about a decade; names one-sided limits and a better finite-difference step as useful small changes. No benchmark. — [arXiv](https://arxiv.org/abs/hep-ph/0306054)
- **Moneta, "Floating Point Issues in Data Analysis", CERN/Intel workshop, May 2013 (slides)** [F]. Numerical errors cost iterations, may prevent convergence or lead to another minimum; sensitivity is greatest near the minimum where the gradient vanishes; no Monte Carlo integration inside a likelihood; per-channel offsets and Kahan summation added to RooFit, with "much better" convergence after the offset (no numbers). — [slides](https://indico.cern.ch/event/247985/sessions/138818/attachments/427196/592956/LM-FPDataAnalysis_May2013.pdf)
- **Moneta, Zapata, Deminsky, "New Developments in Minuit2", CHEP 2023 (slides)** [F]. Lists weaknesses: needs a fairly good initial Hessian, sensitive to start values and to poor numerical precision, not for very many parameters (shown to work for about 1000). Benchmark with 1000 binned-likelihood fits (1000 bins, 7 parameters): Minuit2 about 270 calls, Fumili2 about 10 calls, a factor 4 in time. With starting points further away Fumili2 fails much more often (labels on the plots: 133 and 188 failures in 1000, vs. 8 and 9 for Minuit2 near the minimum; the extracted text does not explain the pair of numbers). In another benchmark SciPy Nelder-Mead needed 537 calls vs. 186 for Minuit2 with equal fit quality; SciPy Powell and CG did worse. — [slides](https://indico.cern.ch/event/1279438/contributions/5383385/attachments/2640182/4568768/Minuit2_CHEP2023.pdf)
- **Elmarassy, Schmitt, Smith, 2026**: see B2, quantitative criticism of MIGRAD.

### Inferences
- "Blocked at a limit" follows from the transformation and is avoided by box-constrained methods (BOBYQA, L-BFGS-B, projected methods). This supports work on a native box treatment in MIGRAD.
- The stopping rule itself is rarely attacked; what is attacked is the EDM *estimate* when the matrix or gradient is poor.

### Gaps
- No peer-reviewed paper dedicated to the EDM rule or to the limit transformation of MINUIT was found.
- No journal version of the CHEP 2023 Minuit2 talk was found.

## B2. Papers that compare minimizers or propose replacements and improvements in HEP

### Takeaway
Almost all HEP work makes the *likelihood and its gradient* faster (parallel, SIMD, GPU, automatic differentiation) and keeps Minuit2. Only one recent paper (2026) benchmarks the minimizer itself carefully, and ATLAS now explicitly lists alternatives or improvements to Minuit among its needs.

### Cited Findings

**Comparisons of minimizers**
- **Elmarassy, Schmitt, Smith, "Accelerating fits in high-energy physics and beyond", arXiv:2610.35927 (Oct 2026)** [F]. **Most relevant new physics paper.**
  - Setup: unbinned fits with 1e5 events: Gaussian, a 10-parameter and a 37-parameter angular analysis, plus Rosenbrock; 1000 fits each; *analytic (AD) gradients for all methods*; true distance to the minimum checked against a strict Newton fit; tolerance 1e-6.
  - Results: the best BFGS variants are up to about 10× faster than MIGRAD at equal precision. Loss evaluations are the difference: 37 parameters, diagonal start: BFGS line search 22 gradients, 33.5 ms; MIGRAD strategy 0: 104 losses + 14 gradients, 92 ms; strategy 2: about 1930 losses, 1330 ms.
  - Initial Hessian: reusing one exact Hessian for all toys is fastest; with no start information MIGRAD strategy 0 was valid in only 732/1000 (10 parameters) and 818/1000 (37 parameters) fits, strategy 2 in 988 and 985. They recommend accurate `errors` as start values for MIGRAD.
  - EDM: MIGRAD may accept an EDM up to 10× the goal; quasi-Newton EDMs are less reliable than exact ones. On Rosenbrock about 3 % of quasi-Newton fits ended at wrong points, except MIGRAD strategy 2 (100 % valid).
  - Noise: comparing loss *values* limits the position accuracy to about sqrt(noise); a line search that compares only *gradients* (Hager-Zhang approximate Wolfe conditions) avoids this, if gradients are analytic. With it, single precision biases the parameters by only about 1e-4 σ.
  - [arXiv](https://arxiv.org/abs/2610.35927). Code: library FastFit in Rust; I found no licence or repository link in the text.
  - For the readers: (1) warm start of covariance for toys and MINOS/profile scans, (2) strategy 2 overhead with user gradients is large, (3) approximate Wolfe test is a concrete improvement for users with AD gradients. It does **not** test numerical gradients, the main iminuit case.
- **DarkMachines (Balázs et al.), "A comparison of optimisation algorithms for high-dimensional particle and astrophysics applications", arXiv:2101.04525 (2021)** [F, abstract and conclusions]. Global optimizers on analytic functions and a supersymmetry likelihood. Best algorithm depends on the function; differential evolution consistently good; AMPGO worse than random sampling in most cases; analytic test functions predict real performance poorly. MINUIT is cited, not tested. MIT-licensed [framework](https://github.com/DarkMachines/high-dimensional-sampling) with test functions. — [arXiv](https://arxiv.org/abs/2101.04525)

**Automatic differentiation and parallel gradients around RooFit**
- **Lazzaro and Moneta, "MINUIT package parallelization and applications using the RooFit package", J. Phys. Conf. Ser. 219 (2010) 042044** [M]. — [DOI](https://doi.org/10.1088/1742-6596/219/4/042044)
- **Bos, Burgard, Croft, (Hageboeck, Moneta,) Pelupessy, Attema, Verkerke, "Faster RooFitting: Automated parallel calculation of collaborative statistical models"**, J. Phys. Conf. Ser. 1525 (2020) 012041 [A] and EPJ Web Conf. 245 (2020) 06027 [M]. Parallelizes existing RooFit models automatically, goal at least a factor ten; identifies three bottlenecks. — [DOI](https://doi.org/10.1088/1742-6596/1525/1/012041), [DOI](https://doi.org/10.1051/epjconf/202024506027)
- **Hageboeck, "A Faster, More Intuitive RooFit", EPJ Web Conf. 245 (2020) 06007; arXiv:2003.12875** [A]. Batch and SIMD evaluation: 4-16× faster unbinned likelihoods. — [arXiv](https://arxiv.org/abs/2003.12875)
- **Singh, Rembser, Moneta, Lange, Vassilev, "Automatic Differentiation of Binned Likelihoods With Roofit and Clad", arXiv:2304.02650 (2023), J. Phys. Conf. Ser. 3206 (2026) 012112** [F]. Generates C++ for the model and differentiates it with Clad; 5.5× faster minimization at about 1000 parameters. States the difficulty of choosing one step size for numerical derivatives. — [arXiv](https://arxiv.org/abs/2304.02650)
- **Rembser, "Automatic differentiation in RooFit with Clad", ROOT blog, 23 March 2025** [F]. Gradient costs 6-7 function evaluations independent of the number of parameters; factor about 10 on the ATLAS Higgs benchmark; worthwhile from about 30 parameters, no gain for five; afterwards Minuit2's *line search with function values* dominates. — [blog](https://root.cern/blog/roofit-ad/)
- **Galli, "Status and Prospects of the HEP Statistical Inference Ecosystem", arXiv:2609.19761 (2026)** [F]. ATLAS Higgs workspace with 739 parameters: about 10× with AD; CMS model with 672 parameters: smaller gain. The seeding step (numerical second derivatives) is now a visible bottleneck; analytic Hessians on the ROOT plan for 2026. — [arXiv](https://arxiv.org/abs/2609.19761)
- **Feickert and Galli, "IRIS-HEP 2026 Statistical Ecosystem Blueprint White Paper", arXiv:2609.19992 (2026)** [F]. ATLAS priorities include alternatives or improvements to Minuit and better Hessian computation. CMS Higgs combination has more than 10,000 parameters. "everwillow" uses Optimistix (JAX) and is described as supporting BFGS, L-BFGS, MIGRAD and SIMPLEX. — [arXiv](https://arxiv.org/abs/2609.19992). For the readers: best evidence of demand.
- **CMS Collaboration, "The CMS statistical analysis and combination tool: COMBINE", arXiv:2404.06614, DOI 10.1007/s41781-024-00121-4 (2024)** [F, minimizer section]. Default machinery Minuit/Minuit2, GSL as alternative; "CascadeMinimizer" runs a *sequence* of algorithms; Barlow-Beeston-lite for template statistics. Apache-2.0. — [arXiv](https://arxiv.org/abs/2404.06614)

**Other fitting frameworks**
- **Andreassen et al., "GooFit: A library for massively parallelising maximum-likelihood fits", J. Phys. Conf. Ser. 513 (2014) 052003; arXiv:1311.1753** [A]: 200-300× on GPUs. — [arXiv](https://arxiv.org/abs/1311.1753). **Schreiner et al., "GooFit 2.0", arXiv:1710.08826 (2017)** [A]. — [arXiv](https://arxiv.org/abs/1710.08826)
- **Eschle, Puig Navarro, Silva Coutinho, Serra, "zfit: scalable pythonic fitting", SoftwareX 11 (2020) 100508; arXiv:1910.13429** [A]. TensorFlow backend; BSD-3. — [arXiv](https://arxiv.org/abs/1910.13429)
- **Heinrich, Feickert, Stark, Cranmer, "pyhf: pure-Python implementation of HistFactory statistical models", JOSS 6 (2021) 2823** [M]. Apache-2.0. — [DOI](https://doi.org/10.21105/joss.02823)
- **Langenbruch, "MoreFit: A More Optimised, Rapid and Efficient Fit", Eur. Phys. J. C 86 (2026) 105; arXiv:2505.12414** [F]. Code generation for CPU/GPU; keeps Minuit2; Kahan summation by default on both; about 7-11× faster than RooFit's SIMD backend on a CPU in the angular example, 32-48× faster than zfit on a GPU. GPL-3.0. — [arXiv](https://arxiv.org/abs/2505.12414), [repo](https://github.com/langenbruch/morefit)
- **Chilikin, "VecAmpFit: vectorized amplitude-analysis fitting library", Comput. Phys. Commun. 331 (2027) 110471; arXiv:2603.20066** [A]: explicit gradients for amplitude fits. — [arXiv](https://arxiv.org/abs/2603.20066)
- **Xiang, Fang, Liu, "A High Performance Partial Wave Analysis Framework for Hadron Spectroscopy" (CTPWA), Chin. Phys. C 51 (2027) 013003; arXiv:2608.25963** [A]: likelihood *and minimization* on the GPU, two orders of magnitude faster than autograd-based programs. — [arXiv](https://arxiv.org/abs/2608.25963)
- **Dong et al., "PWACG: Partial Wave Analysis Code Generator supporting Newton-conjugate gradient method", arXiv:2403.09225 (2024)** [A]: JAX with Newton-CG, claims better search for the global optimum. — [arXiv](https://arxiv.org/abs/2403.09225)
- Code leads without a paper found: [rabbit](https://github.com/WMass/rabbit) (MIT; name suggests the CMS W-mass group), [evermore](https://github.com/pfackeldey/evermore) (BSD-3, JAX binned likelihoods).

### Inferences
- Once gradients are analytic, the remaining cost in Minuit2 is seeding, line-search function calls, and strategy ≥ 1 checks. This is where improvements in Minuit2 pay off.
- For users without derivatives none of this helps; there the step-size work of A3 and better fallbacks are the open field.

### Gaps
- No HEP paper tests model-based DFO methods for likelihood fits.
- Whether CHEP/ACAT 2024-2026 proceedings contain a written version of the CERN Minuit2 or everwillow benchmarks could not be established.

## B3. Cosmology and astronomy: experience with MINUIT on noisy likelihoods

### Takeaway
Cosmology is the best documented "no derivatives, noisy function, 20-40 parameters" case. MINUIT works there if the noise of the model is reduced first and bad points are rejected by EDM; several groups moved to BOBYQA (Cobaya default) or simulated annealing because of local minima and noise.

### Cited Findings
- **Planck Collaboration, "Planck intermediate results. XVI. Profile likelihoods for cosmological parameters", arXiv:1311.1657 (2013)** [F].
  - Minuit2/MIGRAD with about 40 parameters. First they *measured* the noise of χ² in a one-dimensional scan and reduced it from 0.02 to 0.005 rms by tighter settings of the Boltzmann code. Then profile likelihoods with 36-parameter fits, rejecting EDM outliers, asymmetric intervals from third-order polynomial fits to the profile.
  - Evidence: χ² lower by about 1.0 than the published MCMC best fit (10508.9 vs. 10509.9); about 1e4 iterations, 10 h per minimization; about a factor 2 in time per call for the higher precision. — [arXiv](https://arxiv.org/abs/1311.1657)
  - For the readers: a published recipe for noisy functions, usable in the documentation.
- **Henrot-Versillé et al., "Agnostic cosmology in the CAMEL framework", arXiv:1607.02964 (2016)** [F]. MIGRAD with 23 parameters, about 3000 iterations. Tells users not to worry about "Minuit did not converge" (caused by discontinuities), to run about 10 random starts and take the lowest χ², and not to trust the Hessian because of noise. — [arXiv](https://arxiv.org/abs/1607.02964). For the readers: a warning example; users are being taught to ignore the convergence flag.
- **Karwal et al., "Procoli: Profiles of cosmological likelihoods", arXiv:2401.14225 (2024)** [F]. Simulated annealing vs. iminuit. Planck data, early-dark-energy model: Minuit's best χ² is higher by 0.89, which matters when intervals use Δχ² = 1. In the profile, Minuit stays in the wrong one of two minima. With a deliberately bad start and covariance, Minuit misses the minimum clearly. The authors state that they used `iminuit.minimize` with its reduced functionality. — [arXiv](https://arxiv.org/abs/2401.14225). Licence of the [code](https://github.com/tkarwal/procoli): NOASSERTION. For the readers: the comparison concerns one start through the SciPy-like interface, not multistart; still the main published "Minuit loses" case.
- **Herold, Ferreira, Heinrich, "Profile Likelihoods in Cosmology: When, Why and How ...", Phys. Rev. D 111 (2025) 083504; arXiv:2408.07700** [F]. Says annealing often outperforms "gradient-based" methods on noisy likelihoods, and counts BOBYQA among these, **which is wrong** (BOBYQA uses no gradients). Coverage: fine for the standard model; near the neutrino-mass boundary a boundary-corrected or Feldman-Cousins construction is needed. — [arXiv](https://arxiv.org/abs/2408.07700)
- **Holm et al., "PROSPECT: A profile likelihood code for frequentist cosmological parameter inference", arXiv:2312.02972 (2023)** [A]. Annealing-based according to Herold et al. — [arXiv](https://arxiv.org/abs/2312.02972)
- **Cobaya documentation, `minimize` sampler** [F]. Choice of Py-BOBYQA (**default**), SciPy, iminuit; says BOBYQA tends to work better than SciPy for cosmology at default settings; final radius relaxed to 0.05 because likelihoods are noisy; parameters rescaled with the chain covariance; best of several starts (default 2). No numbers, and no statement about iminuit. — [docs](https://cobaya.readthedocs.io/en/latest/sampler_minimize.html)
- **Prasad, "Revisiting Cosmological parameter estimation", arXiv:1412.3298 (2014)** [A]. Implements Nelder-Mead and BOBYQA next to particle swarm for CMB data. — [arXiv](https://arxiv.org/abs/1412.3298)
- **Balkenhol et al., "candl: Cosmic Microwave Background Analysis with a Differentiable Likelihood", A&A 686 (2024) A10; arXiv:2401.13433** [A]. JAX likelihood; stable derivatives without tuned finite differences. — [arXiv](https://arxiv.org/abs/2401.13433)

### Inferences
- The recipe "scale by covariance, relaxed final radius, two or more starts, then refine" from Cobaya is a ready-made design for a BOBYQA/COBYQA fallback.

### Gaps
- No controlled benchmark MIGRAD vs. BOBYQA vs. annealing on the same noisy cosmological likelihood with equal numbers of evaluations was found.

## B4. Numerical and statistical practice for likelihood fits

### Takeaway
Documented good practice: subtract an offset and sum with compensation; use Poisson likelihoods instead of χ² for counts; treat template statistics explicitly; quote profile (MINOS) intervals when the likelihood is not parabolic; do not use either Hessian or MINOS errors naively when the estimate is at a boundary.

### Cited Findings

**Summation and offsets**
- RooFit: per-channel offset and Kahan summation (slides of Moneta 2013, B1). MoreFit: Kahan by default (B2). FastFit: compensated or double-precision accumulation assumed; with 1e6 events of O(1) and single precision the loss uncertainty is about 0.06 even *with exact summation*, because each term is rounded. — [Elmarassy et al.](https://arxiv.org/abs/2610.35927). So compensated summation alone is not a cure.

**Binned fits and counts**
- **Baker and Cousins, "Clarification of the use of chi-square and likelihood functions in fits to histograms", NIM 221 (1984) 437-442** [M]. Classic. — [DOI](https://doi.org/10.1016/0167-5087(84)90016-4). PDG gives the corresponding Poisson likelihood-ratio form, whose minimum also serves as goodness of fit. — [PDG review](https://pdg.lbl.gov/2025/reviews/rpp2025-rev-statistics.pdf)
- **Cash, "Parameter estimation in astronomy through application of the likelihood ratio", ApJ 228 (1979) 939** [M]. — [DOI](https://doi.org/10.1086/156922)
- **Humphrey, Liu, Buote, "χ² and Poissonian Data: Biases Even in the High-Count Regime and How to Avoid Them", ApJ 693 (2009) 822-829; arXiv:0811.2796** [A]. The usual χ² approximations bias parameters by an amount comparable to the statistical error unless the number of bins is far below sqrt(total counts), however many counts per bin. — [arXiv](https://arxiv.org/abs/0811.2796). For the readers: good citation to recommend `BinnedNLL`/Poisson costs over `LeastSquares` for histograms.
- **Kaastra, "On the use of C-stat in testing models for X-ray spectra", A&A 605 (2017) A51; arXiv:1707.09202** [A]. Expected value and variance of the C statistic, so it can be used as goodness of fit, already from about 30 counts. — [arXiv](https://arxiv.org/abs/1707.09202). Formulae could be used for a p-value of Poisson costs.

**Template fits and finite simulation**
- **Barlow and Beeston, "Fitting using finite Monte Carlo samples", CPC 77 (1993) 219-228** [M]. Classic. — [DOI](https://doi.org/10.1016/0010-4655(93)90005-W)
- **Conway, "Incorporating Nuisance Parameters in Likelihoods for Multisource Spectra", PHYSTAT 2011, arXiv:1103.0354** [A]. Origin of the "lite" approximation with one nuisance parameter per bin. — [arXiv](https://arxiv.org/abs/1103.0354)
- **Argüelles, Schneider, Yuan, "A binned likelihood for stochastic models", JHEP 06 (2019) 030; arXiv:1901.04645** [A]. Analytic likelihood with simulation uncertainty, better coverage than earlier ones. — [arXiv](https://arxiv.org/abs/1901.04645)
- **Dembinski and Abdelmotteleb, "A new maximum-likelihood method for template fits", Eur. Phys. J. C 82 (2022); arXiv:2206.12346** [A]. Approximation derived from the exact Barlow-Beeston likelihood, extended to weights; results comparable to exact, faster for many bins. Basis of iminuit's `Template`. — [arXiv](https://arxiv.org/abs/2206.12346)
- **Alexe, Bendavid, Bianchini, Bruschini, "Under-coverage in high-statistics counting experiments with finite MC samples", arXiv:2401.10542 (2024), DOI 10.1016/j.nima.2026.171360** [F]. Two nearly degenerate templates, 200 bins, 2e6 events, simulation the same size as data. Nominal 68.3 % intervals cover 52 % without treatment; with *full* Barlow-Beeston 44 % (Hessian) and 45 % (profile likelihood); BB-lite 68 % at the nominal point but 10-26 % at signal strengths 5σ away; a heuristic correction 66-72 %. — [arXiv](https://arxiv.org/abs/2401.10542). For the readers: **MINOS does not repair this**; the toy model is a good warning example and test for `Template`.

**Errors: Hessian, MINOS, asymmetric, weighted**
- **PDG "Statistics" review, revised June 2025 by Cowan and Lista** [F, parts]. MLE asymptotics require that the true value is *not at the boundary* of the allowed range; for non-Gaussian estimators or physical boundaries use interval procedures instead of estimate ± standard deviation. — [PDF](https://pdg.lbl.gov/2025/reviews/rpp2025-rev-statistics.pdf)
- **Barlow, "Asymmetric Errors", PHYSTAT 2003, arXiv:physics/0401042** and **"Asymmetric Statistical Errors", arXiv:physics/0406120 (2004)** [A]. The common way to combine asymmetric errors has no basis and is wrong; alternatives given. — [arXiv](https://arxiv.org/abs/physics/0401042), [arXiv](https://arxiv.org/abs/physics/0406120)
- **Barlow, Brazzale, Volobouev, "Asymmetric errors", NIM A 1082 (2026) 170857; arXiv:2411.15499** [F, parts]. Modern treatment; separates errors from likelihoods and from distributions; recommends using at least two models to see the sensitivity. C++/Python and R code ([C++](https://github.com/igvgit/AsymmetricErrors), [Python](https://github.com/igvgit/AsymmetricErrorsPy); licence not classified). — [arXiv](https://arxiv.org/abs/2411.15499). Good link for the iminuit docs on what to do with MINOS errors afterwards.
- **Langenbruch, "Parameter uncertainties in weighted unbinned maximum likelihood fits", Eur. Phys. J. C 82 (2022) 393; arXiv:1911.01303** [A]. The plain inverse Hessian has wrong coverage with event weights; correct asymptotic expressions derived, several common recipes shown to be wrong. — [arXiv](https://arxiv.org/abs/1911.01303)
- **Pinto et al., "Uncertainty components in profile likelihood fits", arXiv:2307.04007 (2023)** [A]. "Impacts" are not uncertainty components; gives correct methods. — [arXiv](https://arxiv.org/abs/2307.04007)

**Limits on parameters, tests, general advice**
- **Feldman and Cousins, "Unified approach to the classical statistical analysis of small signals", PRD 57 (1998) 3873-3889; arXiv:physics/9711021** [A]. Correct coverage near physical boundaries, no empty intervals. — [arXiv](https://arxiv.org/abs/physics/9711021)
- **Cowan, Cranmer, Gross, Vitells, "Asymptotic formulae for likelihood-based tests of new physics", Eur. Phys. J. C 71 (2011) 1554 (erratum 73 (2013) 2501); arXiv:1007.1727** [A]. — [arXiv](https://arxiv.org/abs/1007.1727)
- **Protassov et al., "Statistics, Handle with Care: Detecting Multiple Model Components with the Likelihood Ratio Test", ApJ 571 (2002) 545-559** [M]. — [DOI](https://doi.org/10.1086/339856)
- **Cowan, "Statistical Models with Uncertain Error Parameters", Eur. Phys. J. C 79 (2019) 133; arXiv:1809.05778** [A]. Errors on errors; intervals grow with poor goodness of fit, less sensitivity to outliers. — [arXiv](https://arxiv.org/abs/1809.05778)
- **Dauncey et al., "Handling uncertainties in background shapes: the discrete profiling method", JINST 10 (2015) P04015; arXiv:1408.6865** [A]. Minimization over discrete choices; used in COMBINE. — [arXiv](https://arxiv.org/abs/1408.6865)
- **James, "Statistical Methods in Experimental Physics", 2nd ed., World Scientific 2006** [M] (first edition by Eadie, Drijard, James, Roos, Sadoulet). — [DOI](https://doi.org/10.1142/6096)
- Introductions [A]: **Cranmer, "Practical Statistics for the LHC", arXiv:1503.07622 (2015)** ([arXiv](https://arxiv.org/abs/1503.07622)); **Cousins, "Lectures on Statistics in Theory", arXiv:1807.05996 (2018, later updated)** ([arXiv](https://arxiv.org/abs/1807.05996)); **Hogg, Bovy, Lang, "Data analysis recipes: Fitting a model to data", arXiv:1008.4686 (2010)** ([arXiv](https://arxiv.org/abs/1008.4686)); **Buchner and Boorman, "Statistical Aspects of X-ray Spectral Analysis", arXiv:2309.05705 (2023)**, with exercises and data ([arXiv](https://arxiv.org/abs/2309.05705)).

### Inferences
- For iminuit documentation, three cautionary examples are well sourced: χ² on counts (Humphrey), finite templates (Alexe), weighted events (Langenbruch).

### Gaps
- No paper was found that *measures* how offsets or compensated summation change MINUIT's convergence rate. Only the unquantified statement in the 2013 slides exists. The readers could publish this.
- No dedicated PHYSTAT paper on minimizer failures was found; Lyons' articles were not checked.

## B5. What do astronomy packages document?

### Takeaway
All four packages offer a local default, a simplex or MINUIT alternative and a global method, and all tell users to cross-check with a second method or several starts. XSPEC's current manual has the most detailed published advice on MINUIT limits and false convergence.

### Cited Findings
- **Sherpa** (GPL-3.0) [F]:
  - Default `levmar` = MINPACK lmdif; `neldermead` = variation of Lagarias et al. and Wright; `moncar` = differential evolution. — [methods page](https://cxc.cfa.harvard.edu/sherpa/methods/opt_methods.html)
  - General advice: never accept a single optimization run, test the minimum with another method, start from several points, scale parameters (e.g. fit log10 of a column density), distrust fits that end at the edge. Newer versions also offer SciPy and optimagic methods. — [docs](https://sherpa.readthedocs.io/en/latest/optimisers/index.html)
  - `neldermead` options: `finalsimplex` chooses among 14 combinations of stopping tests, `iquad` fits a quadratic surface at the end, `reflect` handles limits, step default 0.4 per parameter, 1024·n evaluations. — [ahelp](https://cxc.cfa.harvard.edu/sherpa/ahelp/neldermead.html). The quadratic check after the simplex is an idea worth copying (see A2).
  - `conf` (profile, like MINOS) finds the crossing with Muller's root finder; `covar` is the Hessian method. Both need a roughly parabolic surface and a best fit at least about 3σ from any boundary; otherwise reparametrize or simulate. — [ahelp conf](https://cxc.cfa.harvard.edu/sherpa/ahelp/conf.html)
  - Papers: **Freeman, Doe, Siemiginowska, "Sherpa: a mission-independent data analysis application", Proc. SPIE 4477 (2001) 76-87** [M] ([DOI](https://doi.org/10.1117/12.447161)); **Refsdal et al., "Fitting and Estimating Parameter Confidence Limits with Sherpa", SciPy Proc. 2011, 10-16** [M] ([DOI](https://doi.org/10.25080/Majora-ebaa42b7-001)).
- **XSPEC** (manual of version 13) [F]:
  - Default `leven` (modified Levenberg-Marquardt after Bevington), stops on the absolute change of the statistic; `migrad` and `simplex` from Minuit2 (version of ROOT 5.34), default **strategy 2**, tolerance 0.1; `error` then uses MINOS. — [method](https://heasarc.gsfc.nasa.gov/docs/software/xspec/manual/node150.html)
  - On limits: wide hard limits cost resolution in Minuit's internal coordinate and degrade the errors, so XSPEC passes limits only when they span ≤ 100, and advises tight limits. A fit "converged" with a parameter at a limit has usually not converged. Separate warnings for "out of calls" (fit again) and "no direction of improvement" (fitting again does not help). — [method](https://heasarc.gsfc.nasa.gov/docs/software/xspec/manual/node150.html)
  - Simplex is described as of historical interest and nearly always outperformed by migrad. — [method](https://heasarc.gsfc.nasa.gov/docs/software/xspec/manual/node150.html)
  - Version 13.0.1: analytic gradients for most models; `fit global` = differential evolution plus polishing, which never returns a worse fit; fixed a bug that gave **half the true derivative for a parameter at its limit**. — [release notes](https://heasarc.gsfc.nasa.gov/docs/software/xspec/manual/node3.html). For the readers: check the same one-sided-difference error in scipy/lmfit wrappers and for box-constrained MIGRAD.
- **3ML** (BSD-3) [F docs]: Minuit is the default local minimizer; grid and Pagmo as global ones, always followed by a local minimizer that also gives the error matrix. — [docs](https://threeml.readthedocs.io/en/stable/notebooks/Minimization_tutorial.html). Paper: **Vianello et al., "The Multi-Mission Maximum Likelihood framework (3ML)", arXiv:1507.08343 (2015)** [A] ([arXiv](https://arxiv.org/abs/1507.08343)).
- **Gammapy** (BSD-3) [F docs]: iminuit is the default and the only backend with covariance; SciPy and Sherpa backends exist; a pre-fit with another optimizer may help; strategy 2 recommended for the final errors; check parameters near limits and look at the profiles. — [docs](https://docs.gammapy.org/dev/tutorials/details/fitting.html). Papers: **Donath et al., A&A 678 (2023) A157; arXiv:2308.13584** [A] ([arXiv](https://arxiv.org/abs/2308.13584)); **Gammapy team, "Gammapy v2.0", arXiv:2611.40885 (2026)** [A], which adds uncertainty estimates by parameter sampling and discusses upper limits for very weak sources ([arXiv](https://arxiv.org/abs/2611.40885)).

### Inferences
- "Never regress" (return the best point seen) and distinct messages for the two ways MIGRAD stops early are cheap features with precedent in XSPEC.
- Experts' defaults differ: XSPEC strategy 2, Gammapy strategy 1 with 2 for the final errors. Elmarassy et al. show what strategy 2 costs when the user supplies gradients.

### Gaps
- None of these documentations gives failure rates or benchmark numbers for its optimizers.

## Overall answer for the maintainers

### Takeaway
Better fallback: **yes, well supported**. Better default: **not supported in general**; plausible only for noisy or expensive functions.

### Cited Findings
- Fallback: NEWUOA-type beats Nelder-Mead on smooth and noisy problems ([Moré and Wild](https://doi.org/10.1137/080724083)); SIMPLEX after a failed MIGRAD is seldom useful and its EDM is meaningless ([MINUIT manual](https://inspirehep.net/files/6dc93850d19776251caffa506d4e7c27)); Cobaya uses BOBYQA by default for noisy likelihoods ([docs](https://cobaya.readthedocs.io/en/latest/sampler_minimize.html)).
- Default: finite-difference quasi-Newton is at least as efficient without noise ([Shi et al.](https://arxiv.org/abs/2102.09762)).

### Inferences
Suggested order of experiments (my ranking):
1. Replace SIMPLEX between MIGRAD attempts by COBYQA from SciPy (optional dependency, BSD) with radii derived from the step sizes; compare false-valid rate and number of calls on the existing test fits. PRIMA's C BOBYQA (BSD) if it wins.
2. Measure the noise of the cost function (ECnoise) and derive the gradient step from it; compare with the fixed precision assumption.
3. HESSE: evaluate strategy 3 (four corners) and steps chosen by a target Δχ² with the Pumplin random-direction test.
4. Reuse the covariance between toys, MINOS and profile points.
5. For users with gradients: line search on gradients (approximate Wolfe) close to the minimum.

Code that can be taken over by licence: PRIMA, COBYQA, PDFO (BSD-3), IBCDFO (MIT). For comparison only: DFO-LS, Py-BOBYQA, Sherpa, MoreFit (GPL-3), NOMAD (LGPL-3).

### Gaps
- All of the above rests on general test sets; nobody has published the comparison on likelihood fits with MIGRAD included.
- Unverified items are marked [M], [S] in the lists; before publication, open at least Brockhoff-Villain 2025, Gao-Han 2012, Hatlo et al. 2005, Baker-Cousins 1984 and the 1972/2004 MINUIT tutorial.
