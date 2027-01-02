# Nonlinear least-squares methods for fitting models to data

Checked on 2027-01-02. Every entry has an access tag:

- **[full]** full text read, at least the relevant sections
- **[abstract]** only the abstract and the bibliographic record read
- **[record]** only the DOI record (title, authors, year, journal) checked; content claims are then missing or attributed to another source
- **[docs]** / **[code]** documentation or source on the project's main branch read
- **[unverified]** could not be opened

The five FUMILI defects are referred to as:

- **D1** no progress when parameters are exactly degenerate
- **D2** trust region depends on the units of the parameters
- **D3** no exit when rounding errors prevent further improvement
- **D4** failure when a parameter ends at a limit
- **D5** uncertainties differ between the Gauss-Newton matrix and the full Hessian

Two warnings about sources:

- On the check date `ceres-solver.org` returned an unrelated shop page (steroid products) instead of the Ceres documentation, in two fetches. Cite the documentation sources on GitHub, and do not link the domain until it has been checked by hand.
- Summaries of search results are not used as evidence, except in one place (Donaldson and Schnabel 1987), where this is stated.

## What are the important improvements of Levenberg-Marquardt since MINPACK, and what evidence do the papers give?

### Takeaway
Two improvements have good published evidence on fitting problems of this size: geodesic acceleration (one extra residual evaluation per step; typically 2 to 10 times fewer Jacobians on 17 problems) and using second-derivative information (hybrid Gauss-Newton/Newton, or tensor-Newton; fewer failures on 101 problems). No damping update wins everywhere. Most other recent work is convergence theory or very large problems and brings little for 1 to 100 parameters.

### Cited Findings

**Classic references**

- Levenberg 1944, "A method for the solution of certain non-linear problems in least squares", Q. Appl. Math. 2, 164-168. [record] — [DOI](https://doi.org/10.1090/qam/10666)
- Marquardt 1963, "An Algorithm for Least-Squares Estimation of Nonlinear Parameters", J. SIAM 11, 431-441. [record] — [DOI](https://doi.org/10.1137/0111030)
- Moré 1978, "The Levenberg-Marquardt algorithm: Implementation and theory", Lecture Notes in Mathematics, 105-116. [record] The algorithm was checked in the MINPACK source, see the next section. — [DOI](https://doi.org/10.1007/BFb0067700), [lmder.f](https://www.netlib.org/minpack/lmder.f)
- Dennis, Gay, Welsch 1981, "An Adaptive Nonlinear Least-Squares Algorithm" (NL2SOL), ACM TOMS 7, 348-368. [record] The DOI record spells the third author "Walsh"; the record of the companion Algorithm 573 has "Welsch". RALFit uses this method to approximate the second-order term of the Hessian. — [DOI](https://doi.org/10.1145/355958.355965), [Algorithm 573](https://doi.org/10.1145/355958.355966), [RALFit method description](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/method.rst)
- Fletcher, Xu 1987, "Hybrid Methods for Nonlinear Least Squares", IMA J. Numer. Anal. 7, 371-389. [record] — [DOI](https://doi.org/10.1093/imanum/7.3.371)
- Nielsen 1999, "Damping Parameter in Marquardt's Method", report IMM-REP-1999-05, DTU. [full text opened, read in part] It replaces the fixed up/down factors by a smooth function of the gain ratio. The formula is easiest to read in Ceres: after an accepted step the radius is divided by max(1/3, 1-(2ρ-1)³); after each consecutive rejection it is divided by 2, 4, 8, ... RALFit offers it as `tr_update_strategy = 2`. — [report](http://www2.imm.dtu.dk/documents/ftp/tr99/tr05_99.pdf), [Ceres source](https://github.com/ceres-solver/ceres-solver/blob/master/internal/ceres/levenberg_marquardt_strategy.cc), [RALFit](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/method.rst)

**Sloppy models and geodesic acceleration (Transtrum, Machta, Sethna)**

- Gutenkunst, Waterfall, Casey, Brown, Myers, Sethna 2007, "Universally Sloppy Parameter Sensitivities in Systems Biology Models", PLoS Comput. Biol. 3, e189. [record] Origin of the term "sloppy" used by the papers below. — [DOI](https://doi.org/10.1371/journal.pcbi.0030189)
- Transtrum, Machta, Sethna 2010, "Why are Nonlinear Fits to Data so Challenging?", PRL 104, 060201. [abstract]
  - Claim: the set of all model predictions is a narrow, bounded manifold in data space. Fits get stuck near its boundaries, where the model no longer responds to the parameters.
  - Method: adds the geodesic acceleration term to the LM step. — [arXiv](https://arxiv.org/abs/0909.3884), [DOI](https://doi.org/10.1103/PhysRevLett.104.060201)
- Transtrum, Machta, Sethna 2011, "Geometry of nonlinear least squares with applications to sloppy models and optimization", PRE 83, 036701. [full]
  - Evidence: fit of four exponentials (8 parameters, log-parameters), started near a manifold boundary. Success rate / mean Jacobians / mean function calls (without those used for Jacobians):

    | Algorithm | Success | Jacobians | Function calls |
    |---|---|---|---|
    | Trust-region LM | 12 % | 1517 | 1649 |
    | Traditional LM | 33 % | 2002 | 4003 |
    | Traditional LM + acceleration | 65 % | 258 | 1494 |
    | Delayed gratification | 26 % | 1998 | 8625 |
    | Delayed gratification + acceleration | 65 % | 163 | 1913 |
    | BFGS | 8 % | 5363 | 5365 |

  - "Parameter evaporation" (parameters running to infinity) is expected, not exceptional: with noise comparable to the widest manifold width, only 73 % of the parameters stay finite at the best fit of an 8-parameter exponential model.
  - Weak priors, added as extra residuals and removed for the final iterations, improved both speed and success.
  - For the defects: explains D1 as the limit of a general situation; the priors are a user-side remedy. — [arXiv](https://arxiv.org/abs/1010.1449), [DOI](https://doi.org/10.1103/PhysRevE.83.036701)
- Transtrum, Sethna 2012, "Improvements to the Levenberg-Marquardt algorithm for nonlinear least-squares minimization", arXiv:1201.5885. [full] The arXiv page lists no journal version.
  - Test set: the text says 17 problems from MINPACK-2, NIST StRD and their own research, 2 to 134 parameters, each started from an ensemble of deliberately bad points. (The appendix lists letters A to R, which is 18.)
  - Geodesic acceleration: second-order correction a = -(JᵀJ+λD²)⁻¹Jᵀr'', where r'' is the second directional derivative along the LM step. It reuses the factorization and costs one extra residual call by finite differences (suggested step h = 0.1). Steps are accepted only if 2|a-term|/|v-term| ≤ α, with α = 0.75 as default and 0.1 for hard cases.
  - Result: better success rate, fit quality and Jacobian count with few exceptions; Jacobian count mostly 2 to 10 times smaller, at best 70 times.
  - "Bold" uphill steps: up to 30 times faster on some problems, but lower success rate in many.
  - Broyden update of the Jacobian: fewer Jacobians, but the fit gets lost more often.
  - Damping updates (fixed factors, Nielsen, Moré): no method is consistently best. Fixed factors are usually adequate: λ down by 3 and up by 2, or down by 5 and up by 1.5 for larger problems.
  - Scaling: Marquardt scaling (D² = diag JᵀJ) is unit-invariant but makes evaporation worse, because the damping of a parameter vanishes together with its sensitivity. Moré's running maximum is better. Recommended compromise: running scaling with a minimum value.
  - Code: Fortran geodesicLM, last updated 2017; **licence not stated on the page that was opened**, check before reuse. — [arXiv](https://arxiv.org/abs/1201.5885), [code](https://sourceforge.net/projects/geodesiclm/)
- Transtrum, Sethna 2012, "Geodesic acceleration and the small-curvature approximation for nonlinear least squares", arXiv:1207.4999. [full, in part] Theory, no new experiments.
  - Derives the correction without differential geometry and adapts the standard convergence proofs.
  - Important for D5: the Gauss-Newton matrix is good if the residuals are small **or** if the extrinsic curvature of the model is small. The second condition depends on the model only and can hold with large residuals. — [arXiv](https://arxiv.org/abs/1207.4999)
- GSL manual, independent small demonstrations. [docs]
  - Rosenbrock: 53 iterations / 54 Jacobians without, 15 / 16 with acceleration.
  - Gaussian fit with 3 parameters: 26 iterations without, 11 with.
  - Branin function: acceleration was slightly **worse** (27 instead of 20 iterations, 28 instead of 21 Jacobians), so the gain is not universal. — [GSL nls.rst](https://github.com/ampl/gsl/blob/master/doc/nls.rst)
- Liu, Zhang 2026, "Higher-Order Geometric Updates for Levenberg-Marquardt Method via Riemann Normal Coordinates", arXiv:2607.07623. [abstract] Extends the acceleration to arbitrary order with the same factorization. Evidence is from machine learning only: a neural-network PDE benchmark, and a potential fit with 985,160 configurations (34 times faster than LM to a fixed error). Not shown for small fits. — [arXiv](https://arxiv.org/abs/2607.07623)

**Second-order and tensor methods (RALFit group)**

- Gould, Rees, Scott 2017, "A higher order method for solving nonlinear least-squares problems", preprint RAL-P-2017-010. [full] The best benchmark found for this size of problem.
  - Test set: 101 problems available in CUTEst: 27 NIST problems from two starts each (54), 26 Moré-Garbow-Hillstrom, 8 ISIS neutron problems, 9 Luksan, 4 brain-tissue. Most have 2 to 12 parameters, the Luksan ones about 100.
  - Failures (limit 5000 iterations): GSL 9, RALFit Gauss-Newton 7, RALFit hybrid Gauss-Newton/Newton 4, tensor-Newton 0 (both variants).
  - Tensor-Newton needs fewer function evaluations on average, but is usually slower in time, because each step solves an inner least-squares problem. The authors prefer the hybrid as general-purpose solver and tensor-Newton for the hardest problems.
  - Not a clean sweep: GSL alone solved PENLT1NE and LUKSAN12 in the first comparison.
  - Exact second derivatives of the residuals are required for tensor-Newton in RALFit. — [PDF](https://numerical.rl.ac.uk/media/people/tyrone-rees/pdf/RAL-P-2017-010.pdf), [RALFit error codes](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/errors.rst)
- Gould, Rees, Scott 2019, "Convergence and evaluation-complexity analysis of a regularized tensor-Newton method for solving nonlinear least-squares problems", COAP 73, 1-35. [abstract] Proves global convergence and evaluation bounds that match the best known for second-derivative methods; compares with regularized Gauss-Newton and Newton. The full text is behind a paywall, so the experiments were not checked. — [DOI](https://doi.org/10.1007/s10589-019-00064-2)
- Nabou, Necoara 2025, "Regularized higher-order Taylor approximation methods for nonlinear least-squares", arXiv:2503.02370. [abstract] General theory for higher-order models; tests on phase retrieval and output feedback control, not curve fitting. — [arXiv](https://arxiv.org/abs/2503.02370)
- Chen 2011, "Hessian Matrix vs. Gauss-Newton Hessian Matrix", SIAM J. Numer. Anal. 49, 1417-1435. [abstract] Theory: far from the solution the Gauss-Newton matrix is the better curvature, because it keeps the structure of a sum of squares. Supports "Gauss-Newton far away, full Hessian near the minimum". — [DOI](https://doi.org/10.1137/100799988)
- McKay, Lawrence, Wetton, Gopaluni 2026, "Error whitening: Why Gauss-Newton outperforms Newton", arXiv:2605.11316. [abstract] A newer explanation of the same effect: the Gauss-Newton step removes the influence of the parametrization. Tests are deep-learning cases. — [arXiv](https://arxiv.org/abs/2605.11316)

**Cubic regularization**

- Cartis, Gould, Toint 2011 (online 2009), "Adaptive cubic regularisation methods for unconstrained optimization. Part I", Math. Program. 127, 245-295. [record] — [DOI](https://doi.org/10.1007/s10107-009-0286-5)
- Cartis, Gould, Toint 2013, "On the Evaluation Complexity of Cubic Regularization Methods for Potentially Rank-Deficient Nonlinear Least-Squares Problems ...", SIAM J. Optim. 23, 1553-1574. [abstract] Proves a bound of O(ε^-3/2) evaluations without assuming full rank, and proposes a stopping criterion that works for zero and nonzero residuals. Theory; no evidence of faster small fits. RALFit's option to stop on ‖Jᵀr‖/‖r‖ is a test of the same type (my comparison). — [DOI](https://doi.org/10.1137/120869687)

**Convergence theory for singular problems**

- Fan, Yuan 2005, "On the Quadratic Convergence of the Levenberg-Marquardt Method without Nonsingularity Assumption", Computing 74, 23-39. [record] As the title says, fast convergence does not need a nonsingular Jacobian. — [DOI](https://doi.org/10.1007/s00607-004-0083-1)
- Bergou, Diouane, Kungurtsev 2020, "Convergence and Complexity Analysis of a Levenberg-Marquardt Algorithm for Inverse Problems", JOTA 185, 927-944. [abstract] One algorithm with global convergence, good complexity, and local rates for zero and small nonzero residuals. — [arXiv](https://arxiv.org/abs/2004.03005), [DOI](https://doi.org/10.1007/s10957-020-01666-1)
- Boos, Gonçalves, Bazán 2023, "Levenberg-Marquardt method with Singular Scaling and applications", arXiv:2305.07755 (journal DOI 10.1016/j.amc.2024.128688). [abstract] Allows a singular scaling matrix D; examples are parameter identification in heat conduction. — [arXiv](https://arxiv.org/abs/2305.07755)
- Filippozzi, Boos, Gonçalves, Bazán 2024, "Convergence analysis of Levenberg-Marquardt method with Singular Scaling for nonzero residue nonlinear least-squares problems", arXiv:2408.10370. [abstract] With nonzero residuals the local rate depends on nonlinearity times residual size; if this is not small enough, not even linear convergence is guaranteed. This is the theoretical limit of any pure Gauss-Newton method, FUMILI included. — [arXiv](https://arxiv.org/abs/2408.10370)

**Inexact, matrix-free, randomized, derivative-free variants**

- Wright, Holt 1985, "An inexact Levenberg-Marquardt method for large sparse nonlinear least squares". [record] Basis of the inexact step in Ceres. — [DOI](https://doi.org/10.1017/S0334270000004604), [Ceres docs](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst)
- Cartis, Fowkes, Shao 2022, "A Randomised Subspace Gauss-Newton Method for Nonlinear Least-Squares", arXiv:2211.05727. [abstract] Called promising but preliminary by the authors; aimed at many parameters. — [arXiv](https://arxiv.org/abs/2211.05727)
- Hoang, Lewis 2026, "Adaptive Hybrid Subspace Levenberg Marquardt Algorithm with Adequacy Monitor for Large Scale Least Squares Problems", arXiv:2608.25524. [abstract] Large scale; separates step acceptance (backtracking) from the damping update, which avoids repeated solves. — [arXiv](https://arxiv.org/abs/2608.25524)
- Cartis, Roberts 2019, "A derivative-free Gauss-Newton method" (DFO-GN), Math. Program. Comput. 11, 631-674. [abstract] Builds the Jacobian by interpolation of past points instead of finite differences. — [arXiv](https://arxiv.org/abs/1710.11005), [DOI](https://doi.org/10.1007/s12532-019-00161-7)
- Cartis, Fiala, Marteau, Roberts 2019, "Improving the Flexibility and Robustness of Model-based Derivative-free Optimization Solvers" (DFO-LS), ACM TOMS 45(3). [abstract] Supports bounds. On some medium-size problems it makes reasonable progress with fewer evaluations than one finite-difference gradient. Restarting after detected stagnation was the best remedy for noise. Code is GPL-3.0, so usable for comparison, not for copying. — [DOI](https://doi.org/10.1145/3338517), [code](https://github.com/numericalalgorithmsgroup/dfols)
- Aoki, Hayami, Toshimoto, Sugiyama 2018, "Cluster Gauss-Newton method ...", arXiv:1808.06714. [abstract] Runs many starting points together with a shared linear approximation; reported as cheaper and more robust against local minima than multi-start LM on pharmacokinetic models. — [arXiv](https://arxiv.org/abs/1808.06714)

### Inferences
- Geodesic acceleration fits FUMILI well: one extra model evaluation and one more solve with the same matrix. The saving depends on the cost of derivatives. With numerical derivatives a Jacobian costs n or 2n calls, so the extra call is cheap for n of 5 or more and doubtful for n = 1 or 2.
- It needs access to the residual vector, or for FUMILI to the vector of model values. A scalar cost function is not enough.
- A Gauss-Newton phase followed by a switch to MIGRAD or to the full Hessian is the same idea as the RALFit hybrid. Minuit2 already has all the parts.
- Cubic regularization, randomized and matrix-free variants solve problems that iminuit users rarely have. Low priority.

### Gaps
- No independent, large comparison of geodesic acceleration with RALFit's hybrid or tensor-Newton was found.
- No published comparison of FUMILI with these methods was found in this search.

## How do the best implementations handle rank deficiency, scaling, bounds and unit-invariant stopping tests?

### Takeaway
For D1 all major codes add damping or detect the rank before they trust the Gauss-Newton step. For D2 and D3, MINPACK is still the model: it is the only code inspected whose scaling and tests are all relative, and it has explicit "no further improvement possible" exits. For D4 the choice is between interior scaling (SciPy `trf`, slow at active bounds), an active set (SciPy `dogbox`) and projection (Ceres, RALFit).

### Cited Findings

**Rank deficiency (D1)**

- Kelley, Ipsen, Pope 2010, "Rank-Deficient and Ill-Conditioned Nonlinear Least Squares Problems", conference preprint. [full] Companion of the 2011 paper.
  - Evidence: one driven-oscillator model with 4 parameters, one of them redundant; true damping 1.23.
  - Accurate data: truncated SVD gives 1.22, subset selection 1.23; subset selection about 20 % faster.
  - Data perturbed by a relative 1e-4: truncated SVD gives 0.091 (wrong), subset selection 1.28. — [PDF](https://ipsen.math.ncsu.edu/ps/KelleyIpsenPope2010.pdf)
- Ipsen, Kelley, Pope 2011, "Rank-Deficient Nonlinear Least Squares Problems and Subset Selection", SIAM J. Numer. Anal. 49, 1244-1266. [abstract] Truncating the SVD of the Jacobian inside LM can be numerically unstable. They recommend subset selection: choose a well-determined subset of parameters (rank-revealing QR) and hold the others fixed. Motivated by a cardiovascular model with 16 parameters. — [DOI](https://doi.org/10.1137/090780882), [slides](https://ipsen.math.ncsu.edu/ps/slides_cse2011.pdf)
- Pearce, Ipsen, Haider, Saibaba, Smith 2022, "Robust Parameter Identifiability Analysis via Column Subset Selection", arXiv:2205.04203. [abstract] Finds non-identifiable parameters from the sensitivity matrix directly instead of the eigenvalues of the Fisher matrix. Tests on six physical models and synthetic matrices; recommends strong rank-revealing QR. Useful for a diagnostic that names the degenerate parameters. — [arXiv](https://arxiv.org/abs/2205.04203)
- Eriksson, Wedin, Gulliksson, Söderkvist 2005, "Regularization Methods for Uniformly Rank-Deficient Nonlinear Least-Squares Problems", JOTA 127, 1-26. [record] — [DOI](https://doi.org/10.1007/s10957-005-6389-0)
- Pes, Rodriguez 2021, "A doubly relaxed minimal-norm Gauss-Newton method for underdetermined nonlinear least-squares problems", arXiv:2101.07560. [abstract] Estimates the rank of the Jacobian during the iteration and computes the minimal-norm solution. — [arXiv](https://arxiv.org/abs/2101.07560)
- Ceres, dogleg. [code] Always adds a small diagonal term μ·diag(JᵀJ). If the linear solve fails, μ is multiplied by 10 and the solve repeated; after a successful step μ is reduced again. **This is the closest published analogue of the FUMILI damping fix.** — [dogleg_strategy.cc](https://github.com/ceres-solver/ceres-solver/blob/master/internal/ceres/dogleg_strategy.cc)
- Ceres, LM. [code, docs] The damping diagonal is clipped to the range 1e-6 to 1e32. Invalid steps are retried with a smaller region, by default up to 5 times. — [levenberg_marquardt_strategy.cc](https://github.com/ceres-solver/ceres-solver/blob/master/internal/ceres/levenberg_marquardt_strategy.cc), [docs](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst)
- SciPy `trf`. [code] One SVD per iteration. The pure Gauss-Newton step is tried only if the smallest singular value exceeds eps·m·s_max; otherwise a positive damping is used. — [common.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/common.py)
- SciPy `dogbox`. [docs] Not recommended for rank-deficient Jacobians; convergence may be slow. — [least_squares.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/least_squares.py)
- GSL. [docs] Four solvers: rank-revealing QR (reliable near singularity), Cholesky (faster, can be unstable), modified Cholesky (meant for dogleg, where μ = 0), SVD (most reliable, slowest). The manual states that computing the Gauss-Newton step for a singular Jacobian is a difficulty of dogleg methods. — [nls.rst](https://github.com/ampl/gsl/blob/master/doc/nls.rst)
- Byrd, Schnabel, Shultz 1988, "Approximate solution of the trust region problem by minimization over two-dimensional subspaces", Math. Program. 40, 247-263. [record] Basis of the 2D-subspace methods in GSL, Ceres and SciPy. — [DOI](https://doi.org/10.1007/BF01580735)

**Scaling of parameters (D2)**

- MINPACK `lmder`. [code] The step bound applies to ‖D·step‖. The initial bound is factor·‖D·x‖ with factor 100 recommended, and is then reduced to the length of the first step. — [lmder.f](https://www.netlib.org/minpack/lmder.f)
- GSL. [docs] Default scaling is Moré's running maximum of diag(JᵀJ), which makes the iterates independent of parameter units. Levenberg scaling (D = 1) is not invariant but can be better against evaporating parameters. Pure Marquardt scaling is called generally inferior to both. — [nls.rst](https://github.com/ampl/gsl/blob/master/doc/nls.rst)
- SciPy. [docs] `x_scale='jac'` is the running-maximum scaling. It became the default for `lm` in 1.16.0, because it performed better; `trf` and `dogbox` still use 1. — [least_squares.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/least_squares.py)
- Ceres. [code] Columns are scaled once, at the start point, by 1/(1+‖column‖). The added 1 avoids division by zero. — [trust_region_minimizer.cc](https://github.com/ceres-solver/ceres-solver/blob/master/internal/ceres/trust_region_minimizer.cc)
- RALFit. [docs] Optional scaling by the Jacobian or the Hessian, with optional trimming at a minimum and maximum and an option to let the scale only grow. — [options](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/options.rst)
- Optimistix. [code] The damping is λ times the identity; no parameter scaling in the LM solver. — [levenberg_marquardt.py](https://github.com/patrick-kidger/optimistix/blob/main/optimistix/_solver/levenberg_marquardt.py)
- ROOT Minuit2 FUMILI, master on the check date. [code] Facts from the source:
  - The initial radius is 0.3·max(1, ‖x0‖), without scaling, also when the scaled trust region is selected.
  - The scaled variant compares ‖D·step‖ with this radius, with D = sqrt(diag H) of the current iterate (no running maximum).
  - In the dogleg branch of the scaled variant, the quadratic equation for the boundary point uses plain norms of the unscaled steps, not norms with D. — [FumiliBuilder.cxx](https://github.com/root-project/root/blob/master/math/minuit2/src/FumiliBuilder.cxx)

**Stopping tests and rounding errors (D2, D3)**

- MINPACK. [code] Convergence if (1) the actual and the predicted relative reduction are both ≤ ftol and their ratio ≤ 2, or (2) the radius ≤ xtol·‖D·x‖, or (3) the cosine of the angle between the residual vector and every Jacobian column is ≤ gtol. The same tests with machine precision give the separate exits 6, 7 and 8: tolerance too small, no further improvement possible. These tests also run after rejected steps, so the inner loop cannot run forever. — [lmder.f](https://www.netlib.org/minpack/lmder.f)
- Bates-Watts relative offset, as described by Transtrum and Sethna. [full, secondary] Stop when the part of the residual vector inside the tangent space is small compared with the whole: |Pᵀr|/|r| below 1e-2 or 1e-3. It is dimensionless and has a statistical meaning. Directions with singular values below sqrt(precision)·s_max must be left out of the projection, otherwise the test fails for evaporated parameters. The original (Bates and Watts 1981, Technometrics 23, 179-183) was **[unverified]**. — [arXiv:1201.5885, section 2.3](https://arxiv.org/abs/1201.5885)
- Sun, Nocedal 2022, "A Trust Region Method for the Optimization of Noisy Functions", arXiv:2201.00973. [full, in part] The best source found for D3.
  - Problem: when the radius is tiny, the actual reduction is pure noise and the ratio ρ oscillates wildly.
  - Remedy: add the same term to both parts, ρ = (actual + r·ε)/(predicted + r·ε), with ε the error of the function values and r = 2/(1-c₂), where c₂ is the threshold for enlarging the region. No extra cost. Proof of convergence to a neighbourhood of a stationary point.
  - It stabilises the iteration but does not define when to stop. — [arXiv](https://arxiv.org/abs/2201.00973)
- GSL. [docs] Step test per parameter, |δᵢ| ≤ xtol(|xᵢ|+xtol). Gradient test max|gᵢ·max(xᵢ,1)| ≤ gtol·max(Φ,1). Returns GSL_ENOPROG when no acceptable step can be found. — [nls.rst](https://github.com/ampl/gsl/blob/master/doc/nls.rst)
- Ceres. [docs] |Δcost|/cost ≤ 1e-6, maximum norm of the projected gradient ≤ 1e-10 (absolute), ‖Δx‖ ≤ (‖x‖+tol)·tol with plain norms, and an exit when the radius falls below 1e-32. — [nnls_solving.rst](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst)
- SciPy `trf`, `dogbox`. [docs, code] dF < ftol·F (only if ρ > 0.25), ‖dx‖ < xtol(xtol+‖x‖), and an absolute gradient norm < gtol. For `lm` the MINPACK tests apply. — [common.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/common.py), [least_squares.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/least_squares.py)
- RALFit. [docs] Tests on ‖r‖, on ‖Jᵀr‖/‖r‖ and on the step; separate error codes for "maximum number of radius reductions" (-7) and "no progress" (-8). — [errors](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/errors.rst), [options](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/options.rst)
- Optimistix. [code] Requires small relative changes in both x and the cost; each component of x is compared with atol + rtol·|x|. — [_misc.py](https://github.com/patrick-kidger/optimistix/blob/main/optimistix/_misc.py)
- ROOT FUMILI, master. [code] The trust-region loop ends only if edm ≤ tolerance or the call limit is reached. There is no test on the radius. The check for "machine accuracy limits further improvement" comes after the loop and after the call-limit return. — [FumiliBuilder.cxx](https://github.com/root-project/root/blob/master/math/minuit2/src/FumiliBuilder.cxx)

**Bounds (D4)**

- Coleman, Li 1996, "An Interior Trust Region Approach for Nonlinear Minimization Subject to Bounds", SIAM J. Optim. 6, 418-445. [abstract] Scales each variable with its distance to the bound; iterates stay strictly inside; proven quadratic convergence. — [DOI](https://doi.org/10.1137/0806023)
- Branch, Coleman, Li 1999, "A Subspace, Interior, and Conjugate Gradient Method for Large-Scale Bound-Constrained Minimization Problems", SIAM J. Sci. Comput. 21, 1-23. [abstract] Basis of SciPy `trf`, including the reflected search directions. — [DOI](https://doi.org/10.1137/S1064827595289108), [trf.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/trf.py)
- Voglis, Lagaris 2004, rectangular trust region dogleg. Basis of SciPy `dogbox`. A related paper by the same authors has a DOI record [record], with an author and title match but a later year (2019 reprint); the WSEAS paper cited by SciPy is **[unverified]**. — [DOI of the related paper](https://doi.org/10.1201/9780429081385-138), [dogbox.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/dogbox.py)
  - `dogbox` removes variables that sit on a bound with the gradient pointing outwards, then computes the dogleg step for the rest. SciPy says it often beats `trf` for small bounded problems.
- Kanzow, Yamashita, Fukushima 2004, "Levenberg-Marquardt methods with strong local convergence properties for solving nonlinear equations with convex constraints", J. Comput. Appl. Math. 172, 375-397. [abstract] The projected variant solves only one linear system per step and converges quadratically under an error bound weaker than nonsingularity. Used by Ceres (line search for bounds) and RALFit. — [DOI](https://doi.org/10.1016/j.cam.2004.02.013), [Ceres](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst), [RALFit](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/method.rst)
- RALFit. [docs] Three stages: projected trust-region step; if it fails, a line search along the projected step; if that fails, a projected gradient step. The ratio of projected to full step length decides when to leave the trust-region loop. — [method](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/method.rst)
- Marumo, Okuno, Takeda 2023, "Majorization-minimization-based Levenberg-Marquardt method for constrained nonlinear least squares", COAP 84, 833-874. [abstract] Damping rule with global and local guarantees under convex constraints. Tests: compressed sensing and matrix factorization. — [DOI](https://doi.org/10.1007/s10589-022-00447-y)
- Orban, Siqueira 2020, "A regularization method for constrained nonlinear least squares", COAP 76, 961-989. [record] — [DOI](https://doi.org/10.1007/s10589-020-00201-2)
- Borie, Bastin, Dellacherie 2026, "A structured quasi-Newton augmented Lagrangian algorithm for nonlinear least squares with linear and nonlinear constraints", arXiv:2607.11239. [abstract] Gauss-Newton plus a structured quasi-Newton correction, switched on by a hybrid rule; bounds handled explicitly with active-set devices. — [arXiv](https://arxiv.org/abs/2607.11239)
- lmfit. [docs] Warns that bounds make it more likely that uncertainties cannot be estimated, because the covariance matrix becomes singular near a limit. — [fitting.rst](https://github.com/lmfit/lmfit-py/blob/master/doc/fitting.rst)

### Inferences
- **D1.** A constant small damping works but has two better relatives: Ceres' adaptive μ, and a rank test before the Gauss-Newton step (SciPy). The damping should be relative to diag(JᵀJ), otherwise it brings D2 back. A column that is exactly zero needs its own floor.
- **D1, caution.** Do not use a plain pseudo-inverse of the Gauss-Newton matrix as the step: the Ipsen, Kelley, Pope example shows wrong results with noisy data.
- **D2.** From the formulas above: MINPACK is invariant to parameter units if x0 is not zero. SciPy `trf` with default scaling, Ceres and Optimistix are not fully invariant, and neither is the GSL gradient test, because of the constants 1.
- **D2, FUMILI.** The scaled variant mixes lengths with and without D in two places (initial radius, dogleg boundary). It is therefore not unit-invariant as written. This comes from reading the code and **should be confirmed by a test** that rescales one parameter.
- **D3.** FUMILI can copy the three MINPACK precision exits directly. They need only numbers it already has. Adding the Sun-Nocedal term with ε = machine precision·|F| would also stop good steps from being rejected because of rounding.
- **D3, tolerance.** Minuit's edm is invariant to parameter units. The relative offset of Bates and Watts is essentially sqrt(edm/F) for a least-squares cost, so it is also invariant to the cost scale. It could be a second criterion for cost functions that are not true chi-squares.
- **D4.** Minuit's variable transformation makes the derivative vanish at a limit, so the Gauss-Newton matrix gets a zero row. An active set (fix, test the sign of the gradient, release) is the smallest change that removes this. It fits dogleg well, as `dogbox` shows.

### Gaps
- No systematic published benchmark of bound handling for small fits was found.
- No paper on the exact rounding-error exit in LM was found; the evidence is the MINPACK code and the Sun-Nocedal theory.

## What is known about variable projection for separable least squares, and when does it help?

### Takeaway
Variable projection eliminates the linear parameters (amplitudes, backgrounds) exactly at each step. It helps mainly when the starting values are bad: fewer evaluations and better chances of the global minimum. With good starting values the gain can vanish.

### Cited Findings
- Golub, Pereyra 1973, "The Differentiation of Pseudo-Inverses and Nonlinear Least Squares Problems Whose Variables Separate", SIAM J. Numer. Anal. 10, 413-432. [abstract] Classic. — [DOI](https://doi.org/10.1137/0710036)
- Kaufman 1975, "A variable projection method for solving separable nonlinear least squares problems", BIT 15, 49-57. [record] Drops a term of the Jacobian that is small for small residuals. — [DOI](https://doi.org/10.1007/BF01932995), description in [O'Leary and Rust](https://www.cs.umd.edu/users/oleary/software/varpro.pdf)
- Ruhe, Wedin 1980, "Algorithms for Separable Nonlinear Least Squares Problems", SIAM Review 22, 318-337. [abstract] Separated and unseparated Gauss-Newton have comparable convergence rates; simpler alternating schemes converge only linearly. So the gain is not in the asymptotic rate. — [DOI](https://doi.org/10.1137/1022057)
- Golub, Pereyra 2003, "Separable nonlinear least squares: the variable projection method and its applications", Inverse Problems 19, R1-R26. [record] Review. — [DOI](https://doi.org/10.1088/0266-5611/19/2/201)
- O'Leary, Rust 2013 (online 2012), "Variable projection for nonlinear least squares problems", COAP 54, 579-593. [full, author manuscript]
  - Supernova light curve, 6 parameters (2 linear), 1000 difficult starts: global solution found in 34.5 % with `varpro.m` against 26.3 % with MATLAB `lsqnonlin`; 13.1 against 45.8 function evaluations on average.
  - 1000 easy starts: both always succeed, about 10.5 evaluations each. No gain.
  - Using the full Jacobian instead of Kaufman's approximation: 3 instead of 7 iterations on a sum of four cosines. They recommend the full one.
  - Linear part by truncated SVD; bounds only on the nonlinear parameters. A linear parameter with a bound must be treated as nonlinear.
  - The covariance is computed for **all** parameters, σ²(HᵀH)⁻¹ with H the full Jacobian, by pivoted QR.
  - Code: MATLAB, about 160 lines; no licence seen on the page. — [manuscript](https://www.cs.umd.edu/users/oleary/software/varpro.pdf), [code](https://www.cs.umd.edu/~oleary/software/varpro/), [DOI](https://doi.org/10.1007/s10589-012-9492-9)
- Hong, Zach, Fitzgibbon 2017, "Revisiting the Variable Projection Method for Separable Nonlinear Least Squares Problems", CVPR, 5939-5947. [record] The paper page refused access, so its content is not summarised. — [DOI](https://doi.org/10.1109/CVPR.2017.629)
- Chen, Xue, Gan, Chen, Guo, Chen 2024, "Variable Projection Algorithms: Theoretical Insights and A Novel Approach for Problems with Large Residual", arXiv:2402.13865. [abstract] Proves that Kaufman's form converges at a similar rate as the full one, and proposes a variant that corrects the Hessian approximation for large residuals. This partly disagrees with the practical advice of O'Leary and Rust. — [arXiv](https://arxiv.org/abs/2402.13865)
- Ceres "inner iterations". [docs] A nonlinear generalisation of Ruhe and Wedin's Algorithm II: after each trust-region step some parameter blocks are optimized again. Costs more per iteration, converges better per iteration, and switches itself off when the gain drops below 1e-3. — [nnls_solving.rst](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst)

### Inferences
- Typical peak-plus-background fits are separable: yields and polynomial coefficients are linear. For binned or unbinned likelihoods the inner problem is no longer linear least squares, so the method applies directly only to chi-square costs.
- It changes the interface (the user must name the linear parameters) and does not remove D1 to D4. It belongs on the Python side, as an optional tool, not in FUMILI.
- It also removes one common source of D1: exactly collinear linear parameters are handled in the inner linear solve.

### Gaps
- No modern benchmark over many curve-fitting problems was found. The evidence is a few examples per paper.

## What do Ceres, RALFit, GSL, MINPACK-2, SciPy, Optimistix and JAXFit implement, and what do they say about robustness?

### Takeaway
RALFit has the widest choice of models for small dense fits and the most useful test set. GSL is the only library here with geodesic acceleration as a standard option. Ceres has the most careful handling of failed steps and covariance. The JAX packages add speed and automatic derivatives, not new robustness.

### Cited Findings

| Code | Steps and models | Singular J | Bounds | Covariance | Licence | Tag |
|---|---|---|---|---|---|---|
| [MINPACK](https://www.netlib.org/minpack/lmder.f) | LM, trust region, pivoted QR | yes | no | not checked | [own permissive text](https://www.netlib.org/minpack/disclaimer) | [code] |
| [MINPACK-2](https://github.com/jacobwilliams/minpack-2) | LM for medium-size problems, reverse communication; test problems | not stated | not stated | routine included | not checked | [docs] |
| [GSL](https://github.com/ampl/gsl/blob/master/doc/nls.rst) | LM, LM + acceleration, dogleg, double dogleg, 2D subspace, Steihaug-Toint CG | QR or SVD solver | none described in the sections read | (JᵀJ)⁻¹, dependent columns set to 0 | GPL (not re-checked) | [docs] |
| [Ceres](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst) | LM exact and inexact, dogleg, 2D subspace, non-monotonic steps, inner iterations | adaptive damping | projection + line search | QR, or SVD with pseudo-inverse | [BSD type](https://github.com/ceres-solver/ceres-solver/blob/master/LICENSE) | [docs, code] |
| [RALFit](https://github.com/ralna/RALFit) | Gauss-Newton, (quasi-)Newton, hybrid, tensor-Newton; trust region or regularization | eigen-decomposition (`nlls_method` 4) | projection (Kanzow et al.) | σ²(JᵀJ)⁻¹ or JᵀJ | [BSD 3-clause type](https://github.com/ralna/RALFit/blob/master/LICENCE) | [docs] |
| [SciPy](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/least_squares.py) | `lm` (MINPACK), `trf`, `dogbox`; robust losses | SVD in `trf`; weak in `dogbox` | `trf`, `dogbox` | in `curve_fit` only | BSD (file not read) | [docs, code] |
| [Optimistix](https://github.com/patrick-kidger/optimistix) | Gauss-Newton, LM, indirect LM, dogleg; exchangeable parts | QR of the damped system | not for least squares | not seen | Apache-2.0 | [docs, code] |
| [JAXFit](https://github.com/Dipolar-Quantum-Gases/jaxfit) | port of SciPy `trf` to the GPU | SVD | yes | not checked | BSD-3-Clause | [full paper] |

- RALFit warns that its quasi-Newton approximation of the Hessian can become corrupted. If a first step fails, the hybrid model tests the Gauss-Newton step; if that would have worked, the approximation is discarded. — [RALFit method](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/method.rst)
- RALFit is active (last push November 2026) and supported by AMD. — [repository](https://github.com/ralna/RALFit)
- Ceres gives as the main advantage of dogleg that a rejected step needs no new factorization, while LM has to solve again. — [nnls_solving.rst](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst)
- SciPy recommends `lm` as first choice for unconstrained problems and calls it very robust; `trf` is the default because it also works with bounds. — [least_squares.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_lsq/least_squares.py)
- Hofer, Krstajić, Smith 2022, "JAXFit: Trust Region Method for Nonlinear Least-Squares Curve Fitting on the GPU", arXiv:2208.12187. [full, in part] Evidence: one model only (rotated 2D Gaussian, 7 parameters), 15 data sizes, 51 images each. Much faster than SciPy; about ten times faster than Gpufit above 10⁶ points, slightly slower below 3·10⁴. The first fit, with compilation, is excluded. It tests speed, not robustness. Last push to the repository: June 2023. — [arXiv](https://arxiv.org/abs/2208.12187), [code](https://github.com/Dipolar-Quantum-Gases/jaxfit)
- Rader, Lyons, Kidger 2024, "Optimistix: modular optimisation in JAX and Equinox", arXiv:2402.09983. [abstract] Splits solvers into "search" (how far) and "descent" (which direction). The documentation recommends LM or dogleg for most least-squares problems, and raises an error by default instead of silently returning a poor result. Bounds are supported only in root finding. — [arXiv](https://arxiv.org/abs/2402.09983), [how to choose](https://docs.kidger.site/optimistix/how-to-choose/), [FAQ](https://docs.kidger.site/optimistix/faq/)

**Test problems that can be used directly**

- NIST StRD nonlinear regression. [docs] 27 problems in the set used by Gould et al. Certified values computed with 128-bit precision and at least two algorithms; two start points per problem. — [NIST](https://www.itl.nist.gov/div898/strd/nls/nls_info.shtml)
- Moré, Garbow, Hillstrom 1981, "Testing Unconstrained Optimization Software", ACM TOMS 7, 17-41. [record] — [DOI](https://doi.org/10.1145/355934.355936)
- FitBenchmarking: Markvardsen et al. 2021, JOSS 6, 3127. [record, repository] BSD-3-Clause. Has controllers for Minuit, SciPy, lmfit, GSL, Ceres, RALFit, GALAHAD, levmar, DFO and others, so most codes above can be compared in one run. Its contribution rules do not allow AI-written communication or autonomous AI pull requests. — [DOI](https://doi.org/10.21105/joss.03127), [repository](https://github.com/fitbenchmarking/fitbenchmarking)
- Starting-point ensembles: Transtrum and Sethna draw Gaussian starts around the standard ones, and tune the width until a standard algorithm begins to fail. This turns easy NIST problems into useful robustness tests. — [arXiv:1201.5885, appendix A](https://arxiv.org/abs/1201.5885)

### Inferences
- The 101-problem list of Gould et al. is the natural test set for FUMILI: it contains small, ill-conditioned fits and has published failure counts for GSL and RALFit.
- RALFit (BSD type) is the best source of reusable ideas and code. GSL is GPL: read it, do not copy it into Minuit2 or iminuit.

### Gaps
- The MINPACK-2 report (Averick, Carter, Moré, Xue) itself was not opened; only the README in the GitHub mirror was. Its licence was not checked.
- No robustness study that covers all of these codes was found.

## How should parameter uncertainties be computed after a least-squares fit?

### Takeaway
The available evidence favours the Gauss-Newton matrix over the full Hessian for the quick covariance estimate: cheaper, more stable and at least as accurate. But both are linear approximations that can be far too small. The reliable remedy is the profile likelihood (MINOS), not a better Hessian.

### Cited Findings
- Donaldson, Schnabel 1987, "Computational Experience with Confidence Regions and Confidence Intervals for Nonlinear Least Squares", Technometrics 29, 67-82. [record; **content only from search-result excerpts of the abstract**, the report and the abstract page refused access]
  - Monte Carlo study of three covariance variants (one from J only, two with the full Hessian), the likelihood method and the lack-of-fit method.
  - All three linear variants often grossly underestimate joint confidence regions, and sometimes significantly underestimate single-parameter intervals.
  - The J-only variant is preferable to both Hessian variants: cheaper, more stable, at least as accurate.
  - Bates-Watts curvature measures indicate reliably when the linear regions are poor.
  - **This is the key source for D5. Read it in the original before quoting it.** — [DOI](https://doi.org/10.1080/00401706.1987.10488184), technical report: [DTIC ADA158456](https://apps.dtic.mil/sti/pdfs/ADA158456.pdf) (not opened, HTTP 403)
- Bates, Watts 1980, "Relative Curvature Measures of Nonlinearity", J. R. Stat. Soc. B 42, 1-16. [abstract] Splits nonlinearity into an intrinsic part (shape of the model) and a parameter-effects part (choice of parameters). Both measures are independent of the units of data and parameters. In all 24 data sets studied the intrinsic part was the smaller one. — [DOI](https://doi.org/10.1111/j.2517-6161.1980.tb01094.x)
- Transtrum, Sethna 2012: the term that Gauss-Newton drops is the residuals times the second derivatives. At the minimum only the intrinsic (extrinsic-curvature) part of these derivatives counts. Therefore Gauss-Newton is good with small residuals or with small intrinsic curvature. — [arXiv:1207.4999](https://arxiv.org/abs/1207.4999)
- Nielsen 1999: if the residuals behave like white noise, the dropped terms may nearly cancel even if they are not small one by one. — [report](http://www2.imm.dtu.dk/documents/ftp/tr99/tr05_99.pdf)
- Rhee, Byun 2026, "Gauss-Newton Accuracy and Indefinite Hessians: Uniform Coexistence in Low-Cost Sets", arXiv:2610.09675. [abstract] Theory for ridge-regularized fits: at every global minimizer the Gauss-Newton matrix is accurate (relative error below about 0.30), but points with equally low cost can have an indefinite Hessian. — [arXiv](https://arxiv.org/abs/2610.09675)
- Venzon, Moolgavkar 1988, "A Method for Computing Profile-Likelihood-Based Confidence Intervals", Applied Statistics 37, 87. [record] Classic algorithm for the profile method. — [DOI](https://doi.org/10.2307/2347496)
- Raue et al. 2009, "Structural and practical identifiability analysis of partially observed dynamical models by exploiting the profile likelihood", Bioinformatics 25, 1923-1929. [abstract] The profile shows structural non-identifiability (functionally related parameters) and practical non-identifiability (too few or too poor data). — [DOI](https://doi.org/10.1093/bioinformatics/btp358)
- lmfit. [docs] The covariance estimate is normally quite good, but begins to fail for models such as the sum of two exponentials; `conf_interval` (profiling with an F-test) is slower and more robust. — [confidence.rst](https://github.com/lmfit/lmfit-py/blob/master/doc/confidence.rst)
- Szentpéteri, Kovács, Csáji 2026, "Non-Asymptotic Confidence Regions for Separable Nonlinear Models", arXiv:2610.39549. [abstract] Resampling regions with exact coverage for finite samples, if the noise is symmetric or exchangeable. Two numerical examples. — [arXiv](https://arxiv.org/abs/2610.39549)

**What the codes return for a singular matrix**

- Ceres: `SPARSE_QR` refuses rank-deficient Jacobians. `DENSE_SVD` also returns failure by default, and gives a pseudo-inverse only if the user allows it (`null_space_rank`). Its documentation shows a nearly singular 2×2 example with meaningless entries of order 1e14. — [nnls_covariance.rst](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_covariance.rst)
- SciPy `curve_fit`: `lm` returns infinite values; `trf` and `dogbox` return the pseudo-inverse. The documentation advises checking the condition number. — [_minpack_py.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_minpack_py.py)
- GSL: sets rows and columns of dependent parameters to zero. — [nls.rst](https://github.com/ampl/gsl/blob/master/doc/nls.rst)
- lmfit: sets `errorbars` to False if no estimate is possible. — [fitting.rst](https://github.com/lmfit/lmfit-py/blob/master/doc/fitting.rst)

### Inferences
- **D5** is not by itself a defect. The two matrices estimate the same asymptotic covariance. The difference measures residuals times intrinsic curvature, so a large difference is a warning that the linear approximation or the model is poor.
- Practical rule: report which matrix was used; offer HESSE for the full Hessian; recommend MINOS when the two disagree clearly. What counts as "clearly" needs own tests.
- The covariance must be computed from the matrix **without** the damping term. Damping makes a degenerate parameter look measured.
- For degenerate parameters, an explicit failure or infinite uncertainty (Ceres, `lm`) is safer than a pseudo-inverse (`trf`) or zero (GSL), because these give finite, too small uncertainties.

### Gaps
- No modern simulation study was found that compares coverage of JᵀJ and the full Hessian directly. The evidence is from 1987 and could not be read in the original.
- Coverage numbers from Donaldson and Schnabel are not available here.

### Ideas worth trying in FUMILI, in order of value for effort
This list is my own judgement, based on the findings above.

1. **Precision exits as in MINPACK** (D3): stop if actual and predicted reduction are below machine precision, or if the radius is below precision·‖D·x‖. Report it as converged at machine accuracy, not as call limit reached.
2. **Consistent scaling** (D2): running-maximum D with a relative floor, initial radius from ‖D·x0‖ or from the first Gauss-Newton step, and the dogleg computed completely in scaled variables. Test: multiply one parameter by 1e6 and require the same iterates.
3. **Adaptive relative damping as in Ceres** (D1) instead of a constant; covariance from the undamped matrix.
4. **Active set at limits as in `dogbox`** (D4), with a check of the gradient sign before a parameter is released.
5. **Noise term in the gain ratio** (Sun and Nocedal; D3): two added terms, no extra calls.
6. **Geodesic acceleration** as an option: one call per step, acceptance limit α = 0.75. Measure on the 101 problems with randomized starts, and count the calls for numerical derivatives.
7. **Hybrid end game** (D5 and slow convergence with large residuals): change to MIGRAD or the full Hessian when Gauss-Newton converges only linearly, as RALFit does.
8. **Degeneracy report** (D1): name the parameters that cannot be determined, by pivoted QR of the scaled Jacobian or Cholesky of the scaled matrix.

Lower priority: variable projection (Python side only), tensor-Newton (needs second derivatives of every residual), cubic regularization and randomized methods.
