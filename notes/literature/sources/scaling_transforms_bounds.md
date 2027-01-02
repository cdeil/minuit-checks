# Parameter scaling, parameter transformations and bounds in optimization for data fitting

Compiled 2027-01-02. How far each source was checked is marked:

- **[T]** opened, and the relevant part of the text, documentation or source code was read (not always the whole document)
- **[A]** abstract read (arXiv page, publisher abstract in the Crossref record, or catalogue abstract); title, authors and year checked
- **[M]** only the Crossref record was opened: title, authors, year and DOI are right, the content was **not** read, so no claim rests on it alone

Statements marked "own check" are small runs made for these notes, with the script at the end. They are not literature.

## 1. Bounds: what are the alternatives to a sine or similar transformation, and what are the drawbacks of transformations?

### Takeaway
The blocking at a limit is a known property of every smooth map from free to bounded parameters, documented by MINUIT itself and covered by a general theorem; it is not a bug of one implementation. The dedicated alternatives (projected quasi-Newton, active set, Coleman-Li, box dogleg) keep the original parameters and use the real gradient at the limit, but no published benchmark was found that compares them directly with a sine transformation on fitting problems.

### Comparison of techniques

"Own analysis" in this table means that it follows from the formulas, not from a cited benchmark.

| Technique | Behaviour at a limit | Scale invariant? | Uncertainties | Used in |
|---|---|---|---|---|
| Sine (two limits), sqrt (one limit) | Limit is reached at a finite internal value; internal slope is exactly zero there, also if the real slope is not | Yes for the map itself; depends on the minimizer | Linear error propagation gives 0 at the limit | MINUIT, lmfit |
| Logistic, exp/log | Limit is only reached at infinity; slope gets exponentially small | As above | Undefined if the optimum is at the limit | Stan, NumPyro, TFP |
| Square x = v^2 | Same type as sine: zero slope at the limit | As above | As sine | Ding and Wright study |
| Projected gradient / L-BFGS-B / projected Newton | Parameter sits exactly on the limit and can leave it when the gradient points inwards | Plain projected gradient no; quasi-Newton depends on start matrix | Free parameters: normal covariance with the active ones fixed | SciPy L-BFGS-B |
| Active set (BVLS, ASA, dogbox) | As above, explicit list of active limits | Depends on trust-region shape | As above | SciPy `lsq_linear`, `dogbox` |
| Coleman-Li reflective | Iterates stay strictly inside; distance to the limit shapes the trust region | Only with Jacobian scaling | Not exactly on the limit | SciPy `trf`, MATLAB, fides |

### Cited Findings

**Drawbacks of transformations: documentation and theory**

- **James, MINUIT Reference Manual, version 94.1 (CERN D506) [T]** — [root.cern.ch/download/minuit.pdf](https://root.cern.ch/download/minuit.pdf)
  - Claims: limits turn a linear problem into a non-linear one and should be avoided unless needed (section 1.2.1). Section 5.3.1 states the blocking mechanism explicitly: by the chain rule the derivative seen by the minimizer is zero at a limit whatever the real derivative is, so MIGRAD may become blocked; a stepping method such as SIMPLEX seldom has this problem. Remedy given: move the parameter well away from the limit and restart, perhaps with it fixed at first.
  - Also: with very wide limits such as (0, 1e10), the values 0 and 1 cannot be told apart numerically.
  - Uncertainties: the transformed error matrix is only a linear approximation and has no meaning for a parameter very close to a limit; MINOS is still meaningful in principle if MIGRAD does not get blocked.
  - Evidence: derivation, no benchmark. Code: Minuit2 in ROOT (LGPL, licence not re-checked here).
- **Minuit2 documentation [T]** — [ROOT Minuit2 page](https://root.cern.ch/doc/master/Minuit2Page.html). Repeats the same warning and formula; adds one-sided limits, which the Fortran version did not have.
- **Levin, Kileel, Boumal, "The effect of smooth parametrizations on nonconvex optimization landscapes", Math. Programming 209 (2024) 63-111 [T, main theorems]** — [arXiv:2207.03512](https://arxiv.org/abs/2207.03512), [DOI](https://doi.org/10.1007/s10107-024-02058-3)
  - Claims: whether stationary points and local minima carry over between the original and the reparameterized problem depends almost only on the map, not on the cost function. Theorem 2.4: every stationary point maps to a stationary point only if the image of the map's derivative equals the tangent cone of the feasible set. They note this is rarely satisfied: if the tangent cones are not all linear subspaces, every smooth map has some linear cost function for which it creates a false stationary point.
  - Evidence: proofs. Code: none needed.
  - Meaning: a box has half-line tangent cones at its limits, so no smooth replacement of the sine removes the false stationary points at finite internal values. Searching for a better bounded function is not the way out.
- **Ding, Wright, "On Squared-Variable Formulations" (2023, v2 2024) [T]** — [arXiv:2310.01784](https://arxiv.org/abs/2310.01784)
  - Claims: for x = v^2, first-order points may be false because the multiplier can have the wrong sign, but points that satisfy second-order conditions correspond under stated conditions. Plain gradient descent then avoids the false points from almost any start.
  - Evidence: proofs plus tests. For bounded convex quadratic problems, projected gradient was still faster than gradient descent on the squared form, by a factor of about 1.2 to 3. The gap was smaller for small problems, large condition numbers and high accuracy. For linear programs, squared variables did not beat the state of the art and had low success rates at high accuracy.
  - Meaning: the strongest recent evidence that a transformation is not hopeless, and that **second-order information identifies false points**. Code: no licence information found.
- **Stan Reference Manual, Optimization [T]** — [mc-stan.org](https://mc-stan.org/docs/reference-manual/optimization.html)
  - Claims: for a positive parameter it can be much more efficient to declare **no** constraint, so that the optimizer can approach 0 without the logarithm going to minus infinity. Recommends trying both ways. Evidence: advice, no numbers. Stan is BSD-3 (not re-checked).
- **Stan Reference Manual, Constraint Transforms [T]** — [mc-stan.org](https://mc-stan.org/docs/reference-manual/transforms.html)
  - Claims: in floating-point arithmetic the inverse transform can round to the limit itself although it is excluded mathematically, which can cause errors elsewhere in the model.
- **lmfit, Bounds Implementation [T]** — [lmfit documentation](https://lmfit.github.io/lmfit-py/bounds.html)
  - Claims: uses the MINUIT formulas and rescales the Jacobian with the derivative of the map to get the covariance; says tests show that this works quite well, but that uncertainties are not reliable very close to a limit. Limits can cost more function calls and cause instabilities; clearly outlandish limits do not matter much according to "preliminary tests". Evidence: no numbers shown. It does **not** mention the blocking mechanism. lmfit is BSD-3 (not re-checked).
  - Conflict: the remark about very wide limits contrasts with the MINUIT manual's warning on lost precision.
- **NLopt algorithms [T]** — [NLopt documentation](https://nlopt.readthedocs.io/en/latest/NLopt_Algorithms/)
  - PRAXIS gets bounds only through a variable transformation, in contrast to COBYLA and BOBYQA, which support them natively. For Nelder-Mead, points are moved onto the bound; the author warns that the simplex can collapse into a subspace.
  - Code: NLopt is a collection with mixed licences; check per algorithm.
- **Biedrzycki, "Handling bound constraints in CMA-ES: An experimental study", Swarm and Evolutionary Computation 52 (2020) 100627 [T, results part]** — [author's copy](https://staff.elka.pw.edu.pl/~rbiedrzy/publ/RBSWEVO_CMA_BCHMs.pdf), [DOI](https://doi.org/10.1016/j.swevo.2019.100627)
  - The only controlled comparison found that includes a transformation. 22 methods for one optimizer. Most methods fail as the optimum approaches the bound. The transformation used is the identity in about 90 % of the range and quadratic only near the limits.
  - Result: mixed. The transformation was fastest on three simple functions with the optimum near a bound, third in one comparison, and in the weak group in the aggregated benchmark. Resampling was the best overall.
  - Meaning: a map that is the **identity away from the limits** avoids the needless non-linearity of the sine for parameters that are not near a limit. The author warns that conclusions do not carry over between optimizers, and CMA-ES uses no derivatives.

**Classic papers on transformations**

- **Box, "A Comparison of Several Current Optimization Methods, and the use of Transformations in Constrained Problems", Computer Journal 9 (1966) 67-77 [M]** — [DOI](https://doi.org/10.1093/comjnl/9.1.67). Early reference for the idea by its title; content not opened.
- **Sisser, "Elimination of bounds in optimization problems by transforming variables", Math. Programming 20 (1981) 110-121 [M]** — [DOI](https://doi.org/10.1007/bf01589336). Directly on the topic; the publisher page could not be opened. Worth getting.
- **James, Roos, "Minuit", Comput. Phys. Commun. 10 (1975) 343-367 [M]** — [DOI](https://doi.org/10.1016/0010-4655(75)90039-9).

**Projected and active-set methods**

- **Bertsekas, "Projected Newton Methods for Optimization Problems with Simple Constraints", SIAM J. Control Optim. 20 (1982) 221-246 [A]** — [DOI](https://doi.org/10.1137/0320018). Classic. Projection works with a second-derivative matrix only if that matrix is made partly diagonal. Superlinear convergence; tests with up to 10,000 variables. Meaning: simply clipping MIGRAD's step to the box is **not** safe; the coupling between active and free parameters has to be removed first.
- **Conn, Gould, Toint, "Global Convergence of a Class of Trust Region Algorithms for Optimization with Simple Bounds", SIAM J. Numer. Anal. 25 (1988) 433-460 [A]** — [DOI](https://doi.org/10.1137/0725029); a correction exists ([DOI](https://doi.org/10.1137/0726044)). Under strict complementarity the set of active limits is found after finitely many steps and the method then behaves as an unconstrained one.
- **Byrd, Lu, Nocedal, Zhu, "A Limited Memory Algorithm for Bound Constrained Optimization", SIAM J. Sci. Comput. 16 (1995) 1190-1208 [A]** — [DOI](https://doi.org/10.1137/0916069). L-BFGS-B: gradient projection plus a limited-memory BFGS matrix.
- **Morales, Nocedal, "Remark on Algorithm 778", ACM TOMS 38 (2011) [A]** — [DOI](https://doi.org/10.1145/2049662.2049669). A simple change in the subspace minimization improves L-BFGS-B significantly, and an error in the machine-precision estimate is corrected. Meaning: when auditing, check that the code is version 3.0 or later in behaviour.
- **Hager, Zhang, "A New Active Set Algorithm for Box Constrained Optimization", SIAM J. Optim. 17 (2006) 526-557 [A]** — [DOI](https://doi.org/10.1137/050635225). ASA: gradient projection plus unconstrained steps, tested on CUTEr and MINPACK-2; proven to end in pure unconstrained steps, also at degenerate solutions under a strong second-order condition.
- **Kim, Sra, Dhillon, "Tackling Box-Constrained Optimization via a New Projected Quasi-Newton Approach", SIAM J. Sci. Comput. 32 (2010) 3548-3563 [A]** — [DOI](https://doi.org/10.1137/08073812X). Two projected quasi-Newton methods for strictly convex problems; competitive at medium size, often better at large size. Limited to convex problems.
- **Stark, Parker, "Bounded-Variable Least-Squares: an Algorithm and Applications" [T, introduction]** — [author's copy](https://www.stat.berkeley.edu/~stark/Preprints/bvls.pdf). BVLS: active-set solver for **linear** least squares with limits, based on QR, with warm start. The Crossref search did not return the journal record (cited elsewhere as Computational Statistics 1995), so volume and year are unverified. Code: Fortran 77, [R package `bvls`](https://doi.org/10.32614/cran.package.bvls), and SciPy `lsq_linear`.
- **Voglis, Lagaris, "A Rectangular Trust Region Dogleg Approach for Unconstrained and Bound Constrained Nonlinear Optimization" (2004, year and conference from SciPy's reference) [T, abstract and introduction]** — [author's copy](https://www.cs.uoi.gr/~lagaris/papers/PREPRINTS/dogbox.pdf). The intersection of a box-shaped trust region and the limits is again a box, which makes limits simple. This is the source of SciPy `dogbox`.
- **SciPy `dogbox` source [T]** — [dogbox.py](https://raw.githubusercontent.com/scipy/scipy/main/scipy/optimize/_lsq/dogbox.py). Comments say it is not good for many constraints, because variables enter and leave the active set at each iteration. BSD-3.
- **Ceres Solver [T]** — [documentation source](https://raw.githubusercontent.com/ceres-solver/ceres-solver/master/docs/source/nnls_solving.rst), [trust_region_minimizer.cc](https://github.com/ceres-solver/ceres-solver/blob/master/internal/ceres/trust_region_minimizer.cc). Limits are handled by projection: a projected line search after the trust-region step, and a convergence test on the **projected** gradient. Limits work only with the trust-region minimizer, not with line search. BSD-type licence per project (GitHub reports no standard identifier). **Warning:** `ceres-solver.org` served an unrelated pharmacy page on 2027-01-02; link to GitHub instead.
- **Cartis, Fiala, Marteau, Roberts, "Improving the Flexibility and Robustness of Model-based Derivative-free Optimization Solvers", ACM TOMS 45 (2019) [A]** — [DOI](https://doi.org/10.1145/3338517). DFO-LS (least squares) and Py-BOBYQA with native limits. Restarting on stagnation is a cheap and effective way to robustness. Both are GPL-3.0, so the code cannot be copied into MIT or BSD projects.

**Interior and reflective methods**

- **Coleman, Li, "An Interior Trust Region Approach for Nonlinear Minimization Subject to Bounds", SIAM J. Optim. 6 (1996) 418-445 [A]** — [DOI](https://doi.org/10.1137/0806023). Iterates stay strictly inside; no quadratic program with inequality constraints; global and local quadratic convergence. Only preliminary tests.
- **Branch, Coleman, Li, "A Subspace, Interior, and Conjugate Gradient Method for Large-Scale Bound-Constrained Minimization Problems", SIAM J. Sci. Comput. 21 (1999) 1-23 [A]** — [DOI](https://doi.org/10.1137/S1064827595289108). Large-scale version and the reference for SciPy `trf`.
- **Heinkenschloss, Ulbrich, Ulbrich, "Superlinear and quadratic convergence of affine-scaling interior-point Newton methods for problems with simple bounds without strict complementarity assumption", Math. Programming 86 (1999) 615-635 [M]** — [DOI](https://doi.org/10.1007/s101070050107). Title shows that degenerate optima (at a limit with zero slope) need special treatment in this family. Content not read.
- **Kanzow, Yamashita, Fukushima, "Levenberg-Marquardt methods with strong local convergence properties for solving nonlinear equations with convex constraints", J. Comput. Appl. Math. 172 (2004) 375-397 [M]** — [DOI](https://doi.org/10.1016/j.cam.2004.02.013); erratum exists. Projected Levenberg-Marquardt.
- **Fröhlich, Sorger, "Fides: Reliable trust-region optimization for parameter estimation of ordinary differential equation models", PLOS Comput. Biol. 18 (2022) e1010322 [T, in part]** — [DOI](https://doi.org/10.1371/journal.pcbi.1010322)
  - Claims: four implementations of the **same** Coleman-Li algorithm (MATLAB `fmincon` and `lsqnonlin`, SciPy `least_squares` with `trf`, and fides) behave very differently. Earlier failures blamed on rugged cost functions are likely caused by stopping too early.
  - Details at limits: SciPy and MATLAB allow one reflection, fides any number. `trf` does not automatically reject a step if the predicted decrease is negative.
  - Evidence: benchmark models with real data. Code: [fides](https://github.com/fides-dev/fides), BSD-3-Clause, Python, can be used directly.
  - Meaning: a concrete checklist for the `trf` audit.
- **SciPy `least_squares` documentation [T]** — [scipy.org](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html). `trf` shapes the trust region by the distance from the limits, to avoid steps directly into them. `dogbox` is not recommended for rank-deficient Jacobians.
- **SciPy Powell with one-sided limits [T]** — [_optimize.py](https://raw.githubusercontent.com/scipy/scipy/main/scipy/optimize/_optimize.py). The line search maps a half-infinite interval with arctan/tan and runs a bounded search there. Arctan has a fixed scale of 1, so the result depends on the units of the parameter (own analysis of the code).

### Inferences
- **Curvature tells a false stop from a true minimum at a limit.** At the lower limit of the sine map, F'(t) = 0 and F''(t) = f'(a)(b-a)/2. If the cost falls towards the inside (f'(a) < 0), the internal second derivative is negative. If the minimum really is at the limit, it is positive. This is the one-parameter case of the Ding-Wright result. Own check for (x-0.5)^2 on [0, 1] at x = 0: slope 0, curvature -0.5.
- Minuit2 already has the right tool: [NegativeG2LineSearch.cxx](https://raw.githubusercontent.com/root-project/root/master/math/minuit2/src/NegativeG2LineSearch.cxx) [T] does a line search when a diagonal second derivative is negative. It skips a parameter when both slope and curvature are below machine precision.
- **Own check, released iminuit 2.34.0**, cost ((x-0.5)/0.1)^2, true minimum 0.5:

  | Limits | Start | Result | Error | `valid` |
  |---|---|---|---|---|
  | (0, 1) | 0, 1e-12, 1e-6, 0.01 | 0.5 | 0.099 | True |
  | (0, None) | 0 | 0.499 | 0.0998 | True |
  | (0, None) | 1e-12 | **2e-11** | 0.0023 | **True** |
  | (0, None) | 1e-6 | **0.063** | nan | **True** |
  | (0, None) | 0.01 | 0.5 | 0.0998 | True |

  The two-sided sine map recovers. The **one-sided square-root map returns a wrong minimum marked as valid** when the fit starts very close to, but not at, the limit. The cause was not traced. This deserves a follow-up in the minimizer.
- A cheap remedy within the present design: before accepting convergence, test each parameter near a limit with the real (external) derivative, as Ceres does with the projected gradient. If it points inwards, step away and continue. This automates the advice of the MINUIT manual.
- The larger step would be a projected quasi-Newton MIGRAD in external coordinates with an explicit active set, following Bertsekas and Byrd et al. It would remove the false stationary points altogether.
- The logistic map is not an improvement for optimization: a minimum at the limit moves to infinity, so the fit drifts until a tolerance stops it.

### Gaps
- No benchmark was found that compares sine, logistic, projected and reflective handling of limits on the same least-squares or likelihood fits. This could be done with existing test problems.
- Box 1966 and Sisser 1981 were not read.
- Barrier methods in general (for example IPOPT) were not researched separately; only the Coleman-Li family is covered.

## 2. Scaling: what is recommended, which methods are invariant to units, and what does this cost?

### Takeaway
The best supported recipe for least squares is Moré's: scale by the Jacobian column norms and never let a scale factor shrink. It makes the algorithm invariant to units. The documented cost is that parameters run off to infinity more easily, which a lower limit on the damping reduces.

### Cited Findings

- **Moré, "The Levenberg-Marquardt algorithm: Implementation and theory", LNM 630 (1978) 105-116 [T, 1977 report]** — [OSTI full text](https://www.osti.gov/servlets/purl/7256021), [DOI](https://doi.org/10.1007/BFb0067700) (volume number from memory)
  - Claims: compares three choices of the diagonal scaling from Jacobian column norms: from the start only, the running maximum ("adaptive"), and the current value ("continuous"). All three are scale invariant, provided that the step-length logic and the stopping tests are too.
  - Evidence: four problems with starts at x0, 10 x0 and 100 x0. Converged runs, counted from the table in the paper: initial 10 of 12, **adaptive 12 of 12**, continuous 6 of 12. Small sample; the author says that other problems showed less dramatic differences.
  - Meaning: do not use the current column norms alone. Code: MINPACK, permissive licence (not re-checked).
- **Transtrum, Sethna, "Improvements to the Levenberg-Marquardt algorithm for nonlinear least-squares minimization" (2012) [T, section 2]** — [arXiv:1201.5885](https://arxiv.org/abs/1201.5885)
  - Claims **against** full invariance: if a parameter starts to run away, the model becomes insensitive to it, its scale factor falls, the damping falls, and it runs away faster. Near the solution, in a narrow valley, invariance is crucial and speeds up the fit a lot. MINPACK's running maximum is better than Marquardt's choice but still more prone to runaway parameters than no scaling. Recommended compromise: column scaling with a minimum value.
  - Evidence: Minpack-2 and NIST problems with many widely spread starts. Code: open-source Fortran is mentioned in the paper; licence not checked.
  - Meaning: the clearest statement of what invariance costs.
- **Transtrum, Machta, Sethna, "Why are Nonlinear Fits to Data so Challenging?", Phys. Rev. Lett. 104 (2010) 060201 [A]** — [arXiv:0909.3884](https://arxiv.org/abs/0909.3884), [DOI](https://doi.org/10.1103/PhysRevLett.104.060201); and **"Geometry of nonlinear least squares with applications to sloppy models and optimization", Phys. Rev. E 83 (2011) 036701 [T, in part]** — [arXiv:1010.1449](https://arxiv.org/abs/1010.1449), [DOI](https://doi.org/10.1103/PhysRevE.83.036701)
  - Claims: the set of model predictions is a thin bounded ribbon; algorithms get stuck when they run into its edges, where parameters go to infinity. Weak priors on the parameters remove the edges and improve convergence.
  - Meaning: weak penalty terms are an alternative to hard limits for poorly determined parameters. They move the minimum, which the 2012 paper also points out.
- **SciPy `least_squares` [T]** — [documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html), [common.py](https://raw.githubusercontent.com/scipy/scipy/main/scipy/optimize/_lsq/common.py)
  - `x_scale='jac'` implements Moré's running maximum. Since 1.16 it is the default for `lm`, because it was found to work better; **`trf` and `dogbox` still default to 1**. Their step-size test, `norm(dx) < xtol*(xtol + norm(x))`, is unscaled and so dominated by the largest parameter.
- **SciPy `curve_fit` [T]** — [documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.curve_fit.html). Warns that parameters must have similar scale and that differences of multiple orders of magnitude can lead to incorrect results. Setting any bound switches the method from `lm` (scaled) to `trf` (not scaled), so **adding a bound also removes the scaling**.
- **Ceres Solver [T]** — [trust_region_minimizer.cc](https://github.com/ceres-solver/ceres-solver/blob/master/internal/ceres/trust_region_minimizer.cc). Scales Jacobian columns by 1/(1 + column norm). The added 1 avoids division by zero but breaks exact invariance for columns with a small norm.
- **R `nlm` [T]** — [documentation](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/nlm.html). User-given `typsize` (size of each parameter at the minimum, default 1) used in the stopping test and the largest step. **R `optim` [T]** — [documentation](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/optim.html). `parscale`: a unit change of the scaled parameter should change the function by about one unit. R is GPL.
- **Dennis, Schnabel, "Numerical Methods for Unconstrained Optimization and Nonlinear Equations", SIAM 1996 [M]** — [DOI](https://doi.org/10.1137/1.9781611971200). Classic textbook for typical sizes. **Gill, Murray, Wright, "Practical Optimization", SIAM edition 2019 [M]** — [DOI](https://doi.org/10.1137/1.9781611975604). **Nocedal, Wright, "Numerical Optimization", Springer 2006 [M]** — [DOI](https://doi.org/10.1007/978-0-387-40065-5). Texts not accessible; their advice is not quoted here.
- **NLopt [T]** — [algorithms](https://nlopt.readthedocs.io/en/latest/NLopt_Algorithms/), [reference](https://nlopt.readthedocs.io/en/latest/NLopt_Reference/). COBYLA and BOBYQA take one first step per parameter and rescale internally by it, which the author calls important for very different scales. The first step should change the function significantly but not be too big. `x_weights` handles different units in the stopping test. Meaning: the same idea as Minuit's user-given step sizes; a good pattern for SciPy's COBYLA.
- **optimagic, "How to scale optimization problems" [T]** — [documentation](https://optimagic.readthedocs.io/en/latest/how_to/how_to_scaling.html). Well scaled means that a fixed step in any direction changes the function by a similar amount. Offers division by start values (simple, but depends on the start and fails for zero) and mapping the limits to [0, 1]. Says bad scaling is typically no problem for gradient-based methods. Evidence: none. MIT licence, usable.
  - Conflict: this contradicts Moré and SciPy's own change in 1.16. Trust-region methods are gradient based and do depend on scaling.
- **Py-BOBYQA user guide [T]** — [documentation](https://numericalalgorithmsgroup.github.io/pybobyqa/build/html/userguide.html). Option `scaling_within_bounds`, off by default; the first radius otherwise comes from the largest start value.
- **Jin, Mokhtari, "Affine-Invariant Global Non-Asymptotic Convergence Analysis of BFGS under Self-Concordance" (NeurIPS 2025) [A]** — [arXiv:2507.00361](https://arxiv.org/abs/2507.00361)
  - Claims: first convergence rates for BFGS that do not depend on the coordinate system, for strictly convex self-concordant functions with a weak Wolfe line search and any positive definite start matrix. Evidence: proofs.
  - Meaning: BFGS-type methods (so also MIGRAD) are invariant at heart. In practice invariance is lost through the start matrix, the finite-difference steps and the stopping test.
- **Shanno, Phua, "Matrix conditioning and nonlinear optimization", Math. Programming 14 (1978) 149-160 [M]** — [DOI](https://doi.org/10.1007/BF01588962). Classic on the initial scaling of quasi-Newton matrices. Not read.
- **Deuflhard, "Newton Methods for Nonlinear Problems: Affine Invariance and Adaptive Algorithms", Springer 2011 [M]** — [DOI](https://doi.org/10.1007/978-3-642-23899-4). Standard monograph on affine-invariant Newton and Gauss-Newton methods. Not read.
- **Abdukhakimov, Xiang, Kamzolov, Gower, Takáč, "SANIA" (2023) [A]** — [arXiv:2312.17369](https://arxiv.org/abs/2312.17369). Scale-invariant stochastic methods for machine learning. Shows that the topic is active, but has little direct use for small deterministic fits.

### Inferences
- MIGRAD starts from a diagonal matrix 1/g2 of second derivatives ([MnSeedGenerator.cxx](https://raw.githubusercontent.com/root-project/root/master/math/minuit2/src/MnSeedGenerator.cxx) [T, in part]), which is the diagonal-Hessian scaling asked about. The fallback value 1 for very small g2 is not invariant.
- Own check: Rosenbrock function with one parameter in units of 1e-9, 1 and 1e9 and matching first steps. iminuit 2.34.0 needed 210, 210 and 263 calls, all valid. Close to invariant, not exactly.
- Own check with SciPy 1.18.1: fit of a*exp(-b x) from 200 random starts, with b rescaled by 1e-6 to 1e6. All methods found the minimum in all cases, **except** at 1e-6: `trf` 185 of 200, `dogbox` 185, `trf` with `x_scale='jac'` 200, `dogbox` with `'jac'` 199, `lm` 200. The default is a real but moderate problem in this easy case, and `'jac'` repaired it almost fully.
- Recommended set for an invariant fit: (1) running-maximum column scaling or diagonal Hessian, with a floor; (2) step sizes per parameter in finite differences; (3) stopping tests in scaled units; (4) covariance inversion after scaling to unit diagonal. Point 4 addresses the covariance that is wrong at 13 orders of magnitude; no source was looked up for it.

### Gaps
- No recent systematic study was found that measures unit dependence across SciPy-type optimizers.
- The textbook chapters could not be opened.

## 3. Reparameterization: what is the evidence that it helps?

### Takeaway
For positive parameters that span orders of magnitude, fitting the logarithm is well supported by several benchmarks, all from one field (systems-biology ODE models) and partly by overlapping author groups. For parameters that are linear in the model, variable projection is the best established method.

### Cited Findings

**Logarithm of positive parameters**

- **Villaverde, Fröhlich, Weindl, Hasenauer, Banga, "Benchmarking optimization methods for parameter estimation in large kinetic models", Bioinformatics 35 (2019) 830-838, online 2018 [T]** — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6394396/), [DOI](https://doi.org/10.1093/bioinformatics/bty736)
  - Claims: log scale clearly outperforms linear scale for every optimizer tested. Evidence: seven problems, several local and global methods; average efficiency better by at least a factor of 2; for two problems (BM3, TSP) reasonable fits were found only with logarithms. **The strongest quantitative evidence found.**
- **Hass, Loos, Raimúndez-Álvarez, Timmer, Hasenauer, Kreutz, "Benchmark problems for dynamic modeling of intracellular processes", Bioinformatics 35 (2019) 3073-3082 [T]** — [PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC6735869/), [DOI](https://doi.org/10.1093/bioinformatics/btz020)
  - Claims: on 20 problems, the logarithm helps for most, not all. Proposed reason: optima stay the same but the shape of the cost function changes; a measure of convexity increased for most problems. Limits usually span eight orders of magnitude or more.
  - Also: trust-region-reflective beat interior-point on 18 of 20 problems in converged runs per time, with 1000 starts each. It alone found the best solution for 9 problems, interior-point alone for 2.
  - Gap: the exact number of problems that gained could not be extracted. Code and data: public collection; licence not checked.
- **Raue, Schilling, Bachmann, et al., "Lessons Learned from Quantitative Dynamical Modeling in Systems Biology", PLoS ONE 8 (2013) e74335 [T, in part]** — [DOI](https://doi.org/10.1371/journal.pone.0074335)
  - Claims: non-negative parameters should be fitted on a log scale, so that different orders of magnitude are treated equally. In the parts read this is a **recommendation, not a measured comparison**. What was measured is separating parameters by removing free units (nondimensionalization): clear gain for the JAK2/STAT5 model, **no significant gain** for the smaller Epo receptor model (100 runs each).
  - Note: this paper is often cited as evidence for the logarithm; cite Kreutz 2016 or Villaverde for that.
- **Kreutz, "New Concepts for Evaluating the Performance of Computational Methods", IFAC-PapersOnLine 49 (2016) 63-70 [A, from a library catalogue]** — [DOI](https://doi.org/10.1016/j.ifacol.2016.12.104), [catalogue](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsair,edsair.doi...........c4e0d9d340c1d01e3e4091b7aaf8d02e). Strong benefit of the logarithm for five ODE models.
- **Kreutz, "Guidelines for benchmarking of optimization approaches for fitting mathematical models" (2019; published in Genome Biology) [T, preprint in part]** — [arXiv:1907.03427](https://arxiv.org/abs/1907.03427). Linear or log scale is a configuration choice that can change the outcome of a benchmark and must be reported. Meaning: applies to our own SciPy and Minuit comparisons.

**Parameters that are linear in the model**

- **Golub, Pereyra, "Separable nonlinear least squares: the variable projection method and its applications", Inverse Problems 19 (2003) R1-R26 [M]** — [DOI](https://doi.org/10.1088/0266-5611/19/2/201). Standard review.
- **O'Leary, Rust, "Variable projection for nonlinear least squares problems", Comput. Optim. Appl. 54 (2013) 579-593 [T, introduction]** — [author's copy](https://www.cs.umd.edu/users/oleary/software/varpro.pdf), [DOI](https://doi.org/10.1007/s10589-012-9492-9). Advantages: efficiency and, more importantly, a better chance to find the global minimum. Adds limits on parameters and statistical diagnostics. Code: about 160 lines of MATLAB; licence not stated in the part read.
- **Sima, Van Huffel, "Separable nonlinear least squares fitting with linear bound constraints and its application in magnetic resonance spectroscopy data quantification", J. Comput. Appl. Math. 203 (2007) 264-278 [M]** — [DOI](https://doi.org/10.1016/j.cam.2006.03.025). For limits on the linear parameters.
- **Herring, Nagy, Ruthotto, "LAP: a Linearize and Project Method for Solving Inverse Problems with Coupled Variables" (2017) [A]** — [arXiv:1705.09992](https://arxiv.org/abs/1705.09992). Linearizes first and then eliminates one block, which supports constraints. An option when limits on linear parameters make plain variable projection awkward.
- **Loos, Krause, Hasenauer, "Hierarchical optimization for the efficient parametrization of ODE models", Bioinformatics 34 (2018) 4266-4273 [A]** — [DOI](https://doi.org/10.1093/bioinformatics/bty514). Scale and noise parameters are solved analytically in an inner step. Better convergence and less computing time on three models. Available in [pyPESTO](https://github.com/ICB-DCM/pyPESTO) (BSD-3-Clause; that it contains this method is from memory).
- **Aravkin, van Leeuwen, "Estimating nuisance parameters in inverse problems", Inverse Problems 28 (2012) 115016 [M]** — [DOI](https://doi.org/10.1088/0266-5611/28/11/115016). Nuisance parameters by projection, beyond least squares.

**Orthogonal and more linear parameters**

- **Bates, Watts, "Relative Curvature Measures of Nonlinearity", JRSS B 42 (1980) 1-16 [A]** — [DOI](https://doi.org/10.1111/j.2517-6161.1980.tb01094.x). Separates non-linearity of the model from that caused by the choice of parameters. In **all 24 published data sets** the part caused by the parameters was the larger one. The measures do not depend on units. Meaning: the best classic argument that reparameterization can help, and a diagnostic for when HESSE errors can be trusted.
- **Cox, Reid, "Parameter Orthogonality and Approximate Conditional Inference", JRSS B 49 (1987) 1-18 [A]** — [DOI](https://doi.org/10.1111/j.2517-6161.1987.tb01422.x). Nuisance parameters made orthogonal to the parameter of interest. Aimed at inference, not at speed.
- **Ross, "The Efficient Use of Function Minimization in Non-Linear Maximum-Likelihood Estimation", Applied Statistics 19 (1970) 205 [M]** — [DOI](https://doi.org/10.2307/2346325). Classic; not read.
- **Papaspiliopoulos, Roberts, Sköld, "A General Framework for the Parametrization of Hierarchical Models", Statistical Science 22 (2007) 59-73 [A]** — [DOI](https://doi.org/10.1214/088342307000000014). Centred and non-centred forms complement each other; which one is better depends on the data. About sampling, not optimization.

### Inferences
- The logarithm also solves the scale problem (equal relative steps) and removes the lower limit 0. It is wrong if zero is a possible result, for example a signal yield, because the optimum is then at infinity.
- For peak-plus-background fits, amplitudes are linear parameters. Variable projection would remove them from the search for least squares. For a Poisson likelihood the inner problem is no longer linear, so this does not carry over directly.
- For an invertible reparameterization, profile-likelihood (MINOS) intervals are invariant and HESSE intervals are not.

### Gaps
- No benchmark of the logarithm was found outside systems biology, in particular none for peak fits in physics.
- No quantitative benchmark was found on centring or decorrelation for **optimization**.

## 4. What is known about uncertainties with transformations and at or near a limit?

### Takeaway
At a limit the usual theory (parabolic errors, chi-square with 1 degree of freedom) fails; this is a statistical fact and no minimizer can repair it. Recommended are likelihood-ratio intervals with boundary correction or the Feldman-Cousins construction, and not a symmetric error.

### Cited Findings

- **Chernoff, "On the Distribution of the Likelihood Ratio", Ann. Math. Stat. 25 (1954) 573-578 [M]** — [DOI](https://doi.org/10.1214/aoms/1177728725) and **Self, Liang, "Asymptotic Properties of Maximum Likelihood Estimators and Likelihood Ratio Tests under Nonstandard Conditions", JASA 82 (1987) 605-610 [M]** — [DOI](https://doi.org/10.1080/01621459.1987.10478472). The classic references for boundary cases. Originals not read; see the next entries for the content.
- **Brazzale, Mameli, "Likelihood Asymptotics in Nonregular Settings: A Review with Emphasis on the Likelihood Ratio", Statistical Science 39 (2024) 322-345 [A, plus introduction]** — [arXiv:2206.15178](https://arxiv.org/abs/2206.15178), [DOI](https://doi.org/10.1214/23-STS910). Treats parameters on a boundary as the first of three main classes where standard theory fails; lists software. **Best modern entry point.**
- **Cowan, Cranmer, Gross, Vitells, "Asymptotic formulae for likelihood-based tests of new physics", Eur. Phys. J. C 71 (2011) 1554 [T, in part]** — [arXiv:1007.1727](https://arxiv.org/abs/1007.1727), [DOI](https://doi.org/10.1140/epjc/s10052-011-1554-0); erratum [DOI](https://doi.org/10.1140/epjc/s10052-013-2501-z)
  - Claims: for a test at mu = 0 the statistic is half a delta function at zero and half a chi-square with 1 degree of freedom. Even if only mu >= 0 is physical, it is useful to let the estimator go **negative**, as long as the expected counts stay non-negative; the physical limit is then put into the test statistic. Those intervals agree with Feldman-Cousins in the large-sample limit.
  - Meaning: where the model allows it, fit **without** the limit and apply the limit in the statistics. This also avoids the blocked minimizer. Code: pyhf and RooStats implement such formulas (from memory).
- **Feldman, Cousins, "Unified approach to the classical statistical analysis of small signals", Phys. Rev. D 57 (1998) 3873-3889 [A]** — [arXiv:physics/9711021](https://arxiv.org/abs/physics/9711021), [DOI](https://doi.org/10.1103/PhysRevD.57.3873). One construction that moves from upper limits to two-sided intervals with correct coverage and without unphysical intervals. Needs simulations or tables, so it is costly.
- **Mandelkern, "Setting confidence intervals for bounded parameters", Statistical Science 17 (2002) 149-172 [A]** — [DOI](https://doi.org/10.1214/ss/1030550859). Compares several constructions; they differ substantially when the estimate lies beyond the limit. Meaning: no single agreed answer, so a fit program should report facts (at limit, profile values), not a hidden choice.
- **Algeri, Aalbers, Dundas Morå, Conrad, "Searching for new phenomena with profile likelihood ratio tests", Nature Reviews Physics 2 (2020) 245-252 [A]** — [arXiv:1911.10237](https://arxiv.org/abs/1911.10237) (preprint title "Searching for new physics with profile likelihoods: Wilks and beyond"), [DOI](https://doi.org/10.1038/s42254-020-0169-5). Practical guide to when the chi-square approximation fails.
- **Herold, Ferreira, Heinrich, "Profile Likelihoods in Cosmology" (2024) [T, in part]** — [arXiv:2408.07700](https://arxiv.org/abs/2408.07700). Worked recipe: simple graphical profile if no limit is near, boundary-corrected graphical construction otherwise. Neutrino mass is the real example. Good to cite in documentation.
- **Andrews, "Estimation When a Parameter is on a Boundary", Econometrica 67 (1999) 1341-1383 [M]** — [DOI](https://doi.org/10.1111/1468-0262.00082); **"Inconsistency of the Bootstrap when a Parameter is on the Boundary of the Parameter Space", Econometrica 68 (2000) 399-405 [M]** — [DOI](https://doi.org/10.1111/1468-0262.00114). By its title, the second says that the ordinary bootstrap is no way out at a limit.
- **Molenberghs, Verbeke, "Likelihood Ratio, Score, and Wald Tests in a Constrained Parameter Space", American Statistician 61 (2007) 22-27 [M]** — [DOI](https://doi.org/10.1198/000313007X171322). Teaching paper; not read.
- **Raue, Kreutz, Maiwald, et al., "Structural and practical identifiability analysis of partially observed dynamical models by exploiting the profile likelihood", Bioinformatics 25 (2009) 1923-1929 [A]** — [DOI](https://doi.org/10.1093/bioinformatics/btp358). Profiles reveal parameters that the data do not determine and give intervals.
- **MacKay, "Choice of Basis for Laplace Approximation", Machine Learning 33 (1998) 77-86 [M]** — [DOI](https://doi.org/10.1023/A:1007558615313), [author's PDF](https://www.inference.org.uk/mackay/laplace.pdf). The PDF text could not be extracted beyond figure labels, which contrast a traditional with a softmax-basis approximation. On topic: the quality of a parabolic approximation depends on the parameters chosen.
- **iminuit FAQ [T]** — [scikit-hep.org/iminuit](https://scikit-hep.org/iminuit/faq.html). Shows an accurate HESSE interval that extends beyond a limit, and a MINOS scan that stops at the limit and still counts as valid, so that the limit flags must be checked too.

### Inferences
- With linear propagation the external error is |dPext/dPint| times the internal error. At a limit the first factor is 0, so the reported error tends to 0 for a badly determined parameter. In the failed fit of section 1, the error was 0.0023 instead of 0.1: **too small, without a warning**.
- Practical reporting rule: if a parameter is at or near a limit, (1) flag it, (2) give the covariance of the other parameters with it fixed, and say so, (3) offer the profile, and (4) give no symmetric error for it.
- Another option is to compute HESSE in external coordinates with one-sided differences. Where the gradient at the limit is not zero, the result is still not a valid error for that parameter.

### Gaps
- No source was found that states how close to a limit is "too close" for the linear propagation. A rule such as "distance less than a few errors" would be our own.

## 5. How do the probabilistic-programming tools transform parameters, and which transformation is best for optimization?

### Takeaway
All of them use logarithm, scaled logistic or softplus-type maps and are designed for sampling. No controlled evidence was found on which map is best for optimization; the Stan manual advises trying with and without the constraint.

### Cited Findings

- **Stan [T]** — [transforms](https://mc-stan.org/docs/reference-manual/transforms.html), [optimization](https://mc-stan.org/docs/reference-manual/optimization.html), [Laplace](https://mc-stan.org/docs/reference-manual/laplace.html)
  - Lower limit: logarithm. Two limits: scaled log-odds. The simplex uses an isometric log-ratio form in the current manual.
  - For optimization the Jacobian term is **left out** by default, which gives the mode in the original parameters. For the Laplace approximation it must be included; the normal approximation is made in the unconstrained space and its draws are transformed back.
  - Meaning: transforming **draws** instead of a covariance matrix gives asymmetric intervals that respect the limits. A cheap option for iminuit and lmfit. It still does not give correct coverage at the limit.
- **PyMC [T, source of `find_MAP`]** — [starting.py](https://raw.githubusercontent.com/pymc-devs/pymc/main/pymc/tuning/starting.py). Optimizes in the unconstrained variables; the optional Hessian is that of the log-probability without Jacobian term, in those variables. Offers a random shift of the start to avoid stopping at saddle points of the default start, and plans to make it the default. Meaning: PyMC also meets starts with zero slope and solves it by a small perturbation. Apache-2.0. Transform list: [documentation](https://www.pymc.io/projects/docs/en/stable/api/distributions/transforms.html).
- **NumPyro [T, in part]** — [autoguide](https://num.pyro.ai/en/stable/autoguide.html), [distributions](https://num.pyro.ai/en/stable/distributions.html). A suitable map is chosen automatically from the constraint (`biject_to`). `AutoDelta` gives the maximum a posteriori point, `AutoLaplaceApproximation` the parabolic approximation. Softplus variants can be chosen.
- **TensorFlow Probability [T, in part]** — [Sigmoid](https://www.tensorflow.org/probability/api_docs/python/tfp/bijectors/Sigmoid), [Softplus](https://www.tensorflow.org/probability/api_docs/python/tfp/bijectors/Softplus). Sigmoid with `low` and `high` for two limits; Softplus for positive values. The pages read give no advice on optimization.
- **Simplex transforms (Jhajharia, Carpenter, Axen and others) [T, README]** — [github.com/bob-carpenter/transforms](https://github.com/bob-carpenter/transforms), MIT licence, Stan and JAX. Built to evaluate simplex maps for **sampling**. No published paper was found; [Stan forum posts](https://discourse.mc-stan.org/t/log-simplex-constraints/39782) describe it as in preparation and report that optimization was less robust than sampling in one case. Forum posts are weak evidence. The author names are from forum posts and the repository owners.
- **Egozcue, Pawlowsky-Glahn, Mateu-Figueras, Barceló-Vidal, "Isometric Logratio Transformations for Compositional Data Analysis", Math. Geology 35 (2003) 279-300 [M]** — [DOI](https://doi.org/10.1023/A:1023818214614). Reference for Stan's simplex map; relevant for fits of fractions that add up to 1.

### Inferences
- Sampling and optimization have different needs. A sampler rarely visits the limit exactly, so a limit at infinity is harmless. In a fit the best value is often exactly at the limit, and then the logarithm or logistic is the worst choice and the sine is better.
- Softplus is nearly the identity far from the limit. It avoids the non-linearity of the logarithm for well-determined positive parameters but shares the problem at the limit.

### Gaps
- No study was found that compares transformations for optimization (MAP or maximum likelihood).

## Summary for iminuit, SciPy and lmfit

### Takeaway
Most important first; the first two follow from own checks and need a proper investigation before anything is filed.

### Cited Findings

| Problem | Best supported action | Strength of evidence |
|---|---|---|
| Fit blocked at a limit, reported as valid | Test the external or projected gradient before accepting convergence; use negative curvature to escape | Strong: [MINUIT manual](https://root.cern.ch/download/minuit.pdf), [Levin et al.](https://arxiv.org/abs/2207.03512), [Ding and Wright](https://arxiv.org/abs/2310.01784), practice in [Ceres](https://github.com/ceres-solver/ceres-solver/blob/master/internal/ceres/trust_region_minimizer.cc) |
| `trf`/`dogbox` depend on units | `x_scale='jac'` (running maximum), perhaps with a floor; scaled stopping tests | Strong in theory ([Moré](https://www.osti.gov/servlets/purl/7256021)), old and small tests; counter-argument in [Transtrum and Sethna](https://arxiv.org/abs/1201.5885) |
| Errors wrong near a limit | Flag them; profile with boundary correction; fit without limit where the model allows it | Strong: [Cowan et al.](https://arxiv.org/abs/1007.1727), [Brazzale and Mameli](https://arxiv.org/abs/2206.15178) |
| First step too small or too large | One step per parameter, used as the scale | Practice only: [NLopt](https://nlopt.readthedocs.io/en/latest/NLopt_Reference/) |
| Positive parameters over many decades | Recommend the logarithm in the documentation, but not if 0 is possible | Strong within systems biology: [Villaverde et al.](https://doi.org/10.1093/bioinformatics/bty736) |
| Linear amplitudes | Variable projection | Established: [O'Leary and Rust](https://doi.org/10.1007/s10589-012-9492-9) |
| Long term: limits without a transformation | Projected quasi-Newton with an active set | Good theory ([Bertsekas](https://doi.org/10.1137/0320018), [Byrd et al.](https://doi.org/10.1137/0916069)); no direct comparison with the sine map |

### Inferences
- A useful and apparently missing contribution is a benchmark of sine, logistic, projected and reflective handling on the same fits, with the optimum inside, near and at the limit, and with starts near the limit.

### Gaps
- Everything marked [M] above was not read. Licences were checked through GitHub or the paper only for fides, DFO-LS, Py-BOBYQA, optimagic, pyPESTO and the simplex repository. GitHub shows no standard licence for Ceres and NLopt.

### Script of the own checks

```python
# iminuit 2.34.0
from iminuit import Minuit
for lim in ((0, 1), (0, None)):
    for x0 in (0, 1e-12, 1e-6, 0.01):
        m = Minuit(lambda x: ((x - 0.5) / 0.1) ** 2, x=x0)
        m.errordef = 1
        m.limits["x"] = lim
        m.migrad()
        print(lim, x0, m.values[0], m.errors[0], m.valid, m.nfcn)

for s in (1e-9, 1, 1e9):
    m = Minuit(lambda a, b: (a - 1) ** 2 + 100 * (b / s - a**2) ** 2, a=-1.2, b=s)
    m.errors = (0.1, 0.1 * s)
    m.errordef = 1
    m.migrad()
    print(s, m.valid, m.nfcn, m.fval)

# SciPy 1.18.1: unit dependence of least_squares
import numpy as np
from scipy.optimize import least_squares
x = np.linspace(0, 10, 50)
rng = np.random.default_rng(1)
y = 5 * np.exp(-0.7 * x) + rng.normal(0, 0.05, 50)
starts = [(rng.uniform(0.1, 50), 10 ** rng.uniform(-2, 1)) for _ in range(200)]
for s in (1e-6, 1e-3, 1, 1e3, 1e6):
    for kw in (dict(method="trf"), dict(method="trf", x_scale="jac"),
               dict(method="dogbox"), dict(method="dogbox", x_scale="jac"),
               dict(method="lm")):
        n = 0
        for a, b in starts:
            try:
                r = least_squares(
                    lambda p: p[0] * np.exp(-np.clip(p[1] / s * x, -300, 700)) - y,
                    [a, b * s], max_nfev=500, **kw)
            except Exception:
                continue
            n += 2 * r.cost < 0.0957 * 1.01  # minimum is 0.0957
        print(s, kw, n)
```
