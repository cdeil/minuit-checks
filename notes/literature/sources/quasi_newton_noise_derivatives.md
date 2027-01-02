# Quasi-Newton methods, noisy functions and finite-difference derivatives

**How entries were checked (2027-01-02).** Title, authors and year of every paper were compared with Crossref, OpenAlex, the publisher page or arXiv. The tag says how much of the source was read:
- **[full]** the full text was opened (arXiv HTML or preprint PDF) and the relevant sections were read; not every proof or appendix.
- **[abstract]** only the abstract was read (publisher page or OpenAlex). Statements about evidence are limited to what the abstract says.
- **[record]** only the bibliographic record was seen. The content is **unverified**; do not quote it for a claim.

DOI links were resolved through Crossref/OpenAlex, not by opening each publisher page. Code licences were read from the GitHub API unless noted. "Inferences" are mine and were not tested.

Notation: `ef` = noise level of the function (standard deviation in Moré/Wild, a hard bound in most Nocedal papers), `f2, f3, f4` = second to fourth derivative along one coordinate, `h` = step.

## 1. BFGS, DFP, SR1, damping, scaling: what is known, and how accurate is the Hessian approximation at the solution?

### Takeaway
BFGS is preferred to DFP for well-understood reasons (self-correction, much weaker dependence on conditioning). No result found guarantees that the BFGS or DFP matrix equals the true Hessian at the solution: it converges, but possibly to something else. SR1 can converge to the true Hessian under a condition on the steps, and two classic studies disagree on whether that helps in practice. Uncertainties should come from a separate Hessian calculation.

### Cited Findings

**BFGS versus DFP**
- **Powell 1986, "How bad are the BFGS and DFP methods when the objective function is quadratic?"** (classic) [abstract]. Claim: with unit steps on two-variable quadratics, BFGS can need more than 10 iterations for the first decimal place, and DFP is far worse. Evidence: analysis of the recurrence of the eigenvalues. Relevance: a poor start matrix hurts DFP most. Code: none. — [Math. Program. 34, 34-47](https://doi.org/10.1007/BF01582161)
- **Byrd, Nocedal, Yuan 1987, "Global Convergence of a Cass of Quasi-Newton Methods on Convex Problems"** (classic; the typo "Cass" is in the record) [abstract]. Claim: global and superlinear convergence on convex problems for the restricted Broyden class except DFP; DFP lacks the self-correcting property of BFGS. Evidence: proof. Code: none. — [SIAM J. Numer. Anal. 24, 1171-1190](https://doi.org/10.1137/0724077)
- **Byrd, Liu, Nocedal 1992, "On the Behavior of Broyden's Class of Quasi-Newton Methods"** (classic) [abstract]. Claim: members beyond BFGS (negative parameter) are desirable in theory, but practical algorithms that keep the good properties of BFGS are hard to design. Evidence: analysis. — [SIAM J. Optim. 2, 533-557](https://doi.org/10.1137/0802026)
- **Rodomanov, Nesterov 2021, "Rates of superlinear convergence for classical quasi-Newton methods"** [abstract]. Claim: first explicit local rates, of the form (nL²/(μ²k))^(k/2) for DFP and (nL/(μk))^(k/2) for BFGS, where n is the dimension, k the iteration and L/μ the condition number. Evidence: proof for strongly convex functions. Relevance: the DFP bound has the squared condition number, and both bounds only bite after a number of iterations proportional to n. — [Math. Program. 194, 159-190, open access](https://doi.org/10.1007/s10107-021-01622-5)
- **Jin, Mokhtari 2022, "Non-asymptotic superlinear convergence of standard quasi-Newton methods"** [abstract]. Claim: near the solution both DFP and BFGS reach the rate (1/k)^(k/2). Evidence: proof, and experiments on several datasets. — [Math. Program. 200, 425-473, open access](https://doi.org/10.1007/s10107-022-01887-4)

**Start matrix and scaling**
- **Jin, Jiang, Mokhtari, "Non-asymptotic Global Convergence Rates of BFGS with Exact Line Search"** (arXiv 2024, journal 2025) [full, selected sections]. Claim: explicit global rates in three phases, for any start point and any positive definite start matrix; the start matrix trades early linear against later superlinear speed. With exact line search the results carry over to DFP (Dixon's equivalence). Evidence: proofs and experiments. — [arXiv:2404.01267](https://arxiv.org/abs/2404.01267), [Math. Program. 219, 667-704](https://doi.org/10.1007/s10107-025-02256-7)
- **Jin, Jiang, Mokhtari 2024, "Non-asymptotic Global Convergence Analysis of BFGS with the Armijo-Wolfe Line Search"** [full, selected sections]. Claim: start matrix L·I gives a linear rate from the first iteration; μ·I gives a similar rate only after about d·log(κ) iterations, but can need fewer iterations to reach the fast phase if the start is close. Relevance: theory for choosing the seed. — [arXiv:2404.16731](https://arxiv.org/abs/2404.16731)
- **Jin, Mokhtari 2025, "Affine-Invariant Global Non-Asymptotic Convergence Analysis of BFGS under Self-Concordance"** [full, selected sections]. Claim: global rates that do not change under linear changes of the variables, with weak Wolfe steps. Evidence: proof. — [arXiv:2507.00361](https://arxiv.org/abs/2507.00361)
- **Liu, Nocedal 1989, "On the limited memory BFGS method for large scale optimization"** (classic) [abstract]. Claim: a simple scaling greatly accelerates L-BFGS. Evidence: numerical tests. — [Math. Program. 45, 503-528](https://doi.org/10.1007/BF01589116)
- **Oren, Luenberger 1974, "Self-Scaling Variable Metric (SSVM) Algorithms, Part I"** (classic) [abstract]. Claim: rescaling the matrix in every iteration gives a monotonic improvement of a bound on the single-step rate. Evidence: eigenvalue analysis. — [Management Science 20, 845-862](https://doi.org/10.1287/mnsc.20.5.845)
- Practice: Ipopt offers four scalar formulas for the start matrix, default sᵀy/sᵀs, uses BFGS with skipped updates by default, and remarks that SR1 does not work well there. — [Ipopt options](https://www.coin-or.org/Ipopt/OPTIONS.html)

**Damping**
- **Al-Baali 2014, "Damped techniques for enforcing convergence of quasi-Newton methods"** [abstract]. Claim: Powell's damping, extended to the whole Broyden family, keeps positive definiteness and superlinear convergence on uniformly convex functions, and rescues divergent members. Evidence: proof and "preliminary" tests. — [Optim. Methods Softw. 29, 919-936](https://doi.org/10.1080/10556788.2014.891030)
- Counterpoint: Shi, Xie, Byrd and Nocedal call Powell damping "somewhat dangerous" under noise, because it keeps feeding spurious information into the matrix. — [arXiv:2010.04352](https://arxiv.org/abs/2010.04352)
- **Powell 1978, "A fast algorithm for nonlinearly constrained optimization calculations"** (classic, usually cited for damping) [record]. — [LNM 630, 144-157](https://doi.org/10.1007/BFb0067703)

**Accuracy of the Hessian approximation**
- **Ge, Powell 1983, "The convergence of variable metric matrices in unconstrained optimization"** (classic) [abstract]. Claim: with unit steps the DFP and BFGS matrices converge if the iterates converge to a regular minimum. — [Math. Program. 27, 123-143](https://doi.org/10.1007/BF02591941). Conn, Gould and Toint add that the limit need not be the Hessian even for a convex quadratic, and that Ge and Powell give an example. — [CGT 1991, full text](https://numerical.rl.ac.uk/media/people/nick-gould/ConnGoulToin91_mp.pdf)
- **Conn, Gould, Toint 1991, "Convergence of quasi-Newton matrices generated by the symmetric rank one update"** (classic) [full]. Claim: SR1 matrices converge to the true Hessian if the steps stay uniformly linearly independent. Evidence: proof and tests. For prescribed sequences in 10 variables the largest element error was about 1e-6 to 1e-5 for SR1 (two exponents are hard to read in the scan), 0.38 to 0.88 for BFGS and 2.7 to 920 for DFP. In minimizations with 3 variables it was 1e-9 or smaller (one 5e-9) for SR1 and about 1e-3 for BFGS. BFGS and DFP got clearly worse from 3 to 10 variables. Limits: tiny synthetic problems with exact gradients. — [Math. Program. 50, 177-195](https://doi.org/10.1007/BF01594934)
- **Khalfan, Byrd, Schnabel 1993, "A Theoretical and Experimental Study of the Symmetric Rank-One Update"** (classic) [abstract]. **Contradicts the practical reading of CGT**: on real minimizations the final SR1 matrices are generally not appreciably better than those of BFGS, and the steps usually do not have the required independence. SR1 is still very competitive as a minimizer. — [SIAM J. Optim. 3, 1-24](https://doi.org/10.1137/0803001)
- **Byrd, Khalfan, Schnabel 1996, "Analysis of a Symmetric Rank-One Trust Region Method"** [record]. — [SIAM J. Optim. 6, 1025-1039](https://doi.org/10.1137/S1052623493252985)
- Statistics software says it openly: RATS warns that if BFGS uses fewer iterations than there are parameters, the Hessian estimate is poor and the standard errors are wrong. Vendor documentation, no study. — [RATS help](https://estima.com/webhelp/topics/bfgs.html)

### Inferences
- **Uncertainties:** the tens-of-percent errors for 30 or more parameters agree with theory and need not be a bug. The matrix has n(n+1)/2 free elements and each update is of rank two. Always run HESSE (or the exact Hessian) before quoting errors, and label a MIGRAD-only covariance as approximate.
- **A cheap flag:** the number of accepted updates since the last full Hessian, compared with n, is a simple warning signal. This extrapolates the RATS rule.
- **SR1 as a side estimate:** an SR1 matrix updated from the same gradients, never used for steps, would cost no calls. Its disagreement with the BFGS matrix could flag an untrustworthy estimate. Given Khalfan et al., treat it as a diagnostic only.
- MIGRAD's DFP use deserves a measured comparison with plain BFGS on the existing benchmark.

### Gaps
- No modern study was found that measures the error of BFGS-based parameter uncertainties as a function of n, condition number and gradient noise.
- No source was found on Minuit's own rule for switching between DFP and BFGS.

## 2. Quasi-Newton methods with noise: steps, line searches, stopping

### Takeaway
One line of work (Moré and Wild, then Nocedal's group, 2011 to 2026) gives a consistent recipe: measure the noise, compute the step from noise and curvature, relax the Armijo condition by about 2·ef after the first trial, refuse or lengthen updates whose gradient change is below the noise, and stop relative to the noise. Almost all evidence uses synthetic noise on CUTEst problems, and nearly all methods need `ef` as input.

### Cited Findings

**Noise level**
- **Moré, Wild 2011, "Estimating Computational Noise" (ECnoise)** [full]. Claim: the noise can be estimated from a difference table of m+1 equally spaced values along a random line, also for deterministic functions. m = 6 extra calls suffice for stochastic noise; for deterministic functions they use m = 8 and a smaller spacing. Evidence: Monte Carlo and Krylov solvers; in one stochastic test the result was the same for spacings from 1e-13 to 1e-3, with under 1 % failures. The estimate is meant to be good to a small factor (within 4 counted as success). — [DOI](https://doi.org/10.1137/100786125), [preprint](https://optimization-online.org/wp-content/uploads/2010/03/2557.pdf)
  - Relevance: direct answer to "wrong step for large constants and single precision", because it measures the noise instead of assuming double precision times |f|.
  - Code: the authors' page `https://www.mcs.anl.gov/~wild/cnoise/` returned 403, so the **original licence is unverified**. **Warning:** `py/ecnoise.py` in [POptUS/YATSOp](https://github.com/POptUS/YATSOp) (MIT) is not an implementation: it returns the standard deviation of random numbers and ignores the function values. Reimplementing from the paper is the safe route.
- **Moré, Wild 2014, "Do you trust derivatives or differences?"** [full, selected sections]. Claim: even hand-coded or automatic derivatives of a noisy function are not accurate to working precision. Rule of thumb: relative error about `ef` for derivatives and sqrt(`ef`) for differences (relative noise). Evidence: Krylov solvers; for noise up to 1e-10, two digits in at least 98 % (derivatives) and mostly 96 % (differences) of problems. — [DOI](https://doi.org/10.1016/j.jcp.2014.04.056), [preprint](https://optimization-online.org/wp-content/uploads/2012/05/3453.pdf)

**Complete methods**
- **Berahas, Byrd, Nocedal 2019, "Derivative-Free Optimization of Noisy Functions via Quasi-Newton Methods" (FDLM)** [full]. — [DOI](https://doi.org/10.1137/18M1177718), [arXiv:1803.10173](https://arxiv.org/abs/1803.10173)
  - Claim: finite-difference L-BFGS with noise-based steps competes with interpolation methods. A failed line search is a signal: re-estimate the noise along the search direction; if the step was wrong, change it, otherwise accept a small move or the best point of the difference stencil.
  - Evidence: smooth test problems with additive and multiplicative noise from 1e-8 to 1e-2. Without the recovery procedure the performance drops substantially. Forward differences win at low noise, central at high noise.
  - Code: none linked in the text.
- **Xie, Byrd, Nocedal 2020, "Analysis of the BFGS Method with Errors"** [full]. Claim: BFGS with bounded errors converges to a neighbourhood set by the noise, if the points used for the gradient difference are far enough apart, at least 2·eg/m (eg: gradient error, m: smallest curvature). Evidence: proof for strongly convex functions and small tests. Limit: m is unknown in practice. — [DOI](https://doi.org/10.1137/19M1240794), [arXiv:1901.09063](https://arxiv.org/abs/1901.09063)
- **Shi, Xie, Byrd, Nocedal 2022, "A Noise-Tolerant Quasi-Newton Algorithm for Unconstrained Optimization" (BFGS-E)** [full]. — [DOI](https://doi.org/10.1137/20M1373190), [arXiv:2010.04352](https://arxiv.org/abs/2010.04352)
  - Claim: a computable test replaces m: use a pair only if (g(x+βp) − g(x))ᵀp ≥ 2(1+c)·eg·|p|, else lengthen β. Armijo is relaxed by 2·ef after the first failed trial. If gᵀp is not below −eg·|p|, the direction is not trusted and only simple decrease is asked.
  - Evidence: 41 CUTEst problems, 5 runs each. Same cost as BFGS away from the noise, 2 to 4 gradients per iteration inside it, and better final accuracy. Skipping updates is cheap and good on easy problems, worse on hard ones.
  - Code: [hjmshi/noise-tolerant-bfgs](https://github.com/hjmshi/noise-tolerant-bfgs), Python, MIT, last push 2021.
- **Irwin, Haber 2023, "Secant penalized BFGS"** [abstract; full text skimmed]. Claim: penalizing instead of enforcing the secant condition blends between a BFGS update and no update, and copes with negative curvature. Evidence: 33 problems, 2000 calls each, better than BFGS under noise. Needs a noise-dependent penalty. — [DOI](https://doi.org/10.1007/s10589-022-00448-x), [arXiv:2010.01275](https://arxiv.org/abs/2010.01275)
- **Berglund, Zhang, Johansson 2024, "Soft quasi-Newton"** [full, selected sections; preprint]. Claim: similar idea with a closed form that is always positive definite and independent of the scaling of the variables. Evidence: compared with SP-BFGS on CUTEst; the penalty was tuned on one problem. — [arXiv:2403.02448](https://arxiv.org/abs/2403.02448)
- **Hamaguchi, Marumo, Takeda 2026, "Practical Regularized Quasi-Newton Methods with Inexact Function Values"** [full, selected sections; preprint]. Claim: a regularized quasi-Newton step with relaxed Armijo solves more problems than existing quasi-Newton codes under function noise and at 32 and 16 bit. Evidence: CUTEst; in the timing test 74 % solved against 64 % for the best baseline. Limits: gradients are assumed fairly accurate; "reduced precision" rounds inputs and outputs only. Code: [qnlab](https://github.com/HirokiHamaguchi/qnlab), Python, MIT. — [arXiv:2603.10642](https://arxiv.org/abs/2603.10642)
- **Sun, Nocedal 2023, "A trust region method for noisy unconstrained optimization"** [full, selected sections]. Claim: one change is enough: add r·ef to numerator and denominator of actual/predicted reduction. Otherwise the radius can collapse in the noise. Evidence: proof for non-convex functions, and examples where the classical method fails. — [DOI](https://doi.org/10.1007/s10107-023-01941-9), [arXiv:2201.00973](https://arxiv.org/abs/2201.00973)
- **Berahas, Sohab, Vicente 2022, "Full-low evaluation methods for derivative-free optimization"** [abstract]. Claim: switch from finite-difference BFGS to cheap random direct search when the line search stalls. Evidence: tests at several smoothness and noise levels. — [DOI](https://doi.org/10.1080/10556788.2022.2142582)
- **Oztoprak, Byrd, Nocedal 2023, "Constrained Optimization in the Presence of Noise"** [full, selected sections]. Relaxed line search carried over to SQP with equality constraints. — [DOI](https://doi.org/10.1137/21M1450999), [arXiv:2110.04355](https://arxiv.org/abs/2110.04355). Inequality version: Oztoprak, Byrd 2026 [full, introduction only; preprint]. — [arXiv:2604.14368](https://arxiv.org/abs/2604.14368)

**Are finite differences competitive?**
- **Shi, Xuan, Oztoprak, Nocedal 2022, "On the numerical performance of finite-difference-based methods for derivative-free optimization"** (the arXiv version of 2021 has a slightly different title) [full, selected sections]. — [DOI](https://doi.org/10.1080/10556788.2022.2121832), [arXiv:2102.09762](https://arxiv.org/abs/2102.09762)
  - Evidence: 73 unconstrained CUTEst problems up to n = 300, L-BFGS against NEWUOA; also least squares (LMDER against DFO-LS) and constraints (KNITRO against COBYLA).
  - Without noise, forward-difference L-BFGS needs fewer calls on most problems. With noise, NEWUOA is more efficient, but not by a wide margin; central differences give by far the best final accuracy and NEWUOA beats forward differences. NEWUOA needs no noise level.
  - Estimating the curvature once at the start is **not** enough: re-estimating it gave much better accuracy.
- **Berahas, Cao, Choromanski, Scheinberg 2021/2022, "A Theoretical and Empirical Comparison of Gradient Approximations in Derivative-Free Optimization"** [abstract]. Bounds on sample count and radius for finite differences, interpolation and random smoothing, with tests; the smoothing methods meet the conditions only with some probability. — [DOI](https://doi.org/10.1007/s10208-021-09513-z), [arXiv:1905.01332](https://arxiv.org/abs/1905.01332)
- **Cartis, Fiala, Marteau, Roberts 2019, "Improving the Flexibility and Robustness of Model-based Derivative-free Optimization Solvers"** (DFO-LS, Py-BOBYQA) [abstract]. Claim: restarting when stagnation is detected is a cheap and effective answer to noise, better than averaging or regression. Evidence: extensive tests. Code: [dfols](https://github.com/numericalalgorithmsgroup/dfols) and [pybobyqa](https://github.com/numericalalgorithmsgroup/pybobyqa), GPL-3.0, so comparison only. — [DOI](https://doi.org/10.1145/3338517)

### Inferences
- **Update guard:** the noise-control test is the best fitting idea for MIGRAD. It uses numbers MIGRAD already has (gradients, a gradient error estimate). Skipping is the cheap first version; lengthening costs 2n calls per extra central gradient.
- **Line search:** if the predicted decrease is below the noise, a failed line search should lead to "limited by noise" or to a new derivative step, not to another parabola.
- **Constant added to the cost:** it changes no derivative but raises `ef` to about |f|·eps. Measuring `ef` handles this; formulas with a fixed precision do not.

### Gaps
- No published test of these methods on likelihood or chi-square fits, and none inside Minuit.
- Results for a dense BFGS with central differences at 1 to 100 parameters are thin: most tests use L-BFGS.
- Smooth rounding noise in real cost functions is correlated, not random. Moré and Wild report good results for deterministic functions, the convergence proofs only assume a bound.

## 3. Finite-difference steps and the alternatives

### Takeaway
The step should follow from noise and curvature, not from machine precision and the size of x. The best current procedure is the bisection of Shi et al. (2022), which needs only the noise level and is unaffected by constants added to f. Most general codes still use fixed rules. Automatic differentiation removes the truncation error but not the noise of the function itself.

### Cited Findings
- **Gill, Murray, Saunders, Wright 1983, "Computing Forward-Difference Intervals for Numerical Optimization"** (classic) [abstract]. Claim: standard intervals fail on badly scaled problems; an algorithm computes one per variable. — [SIAM J. Sci. Stat. Comput. 4, 310-321](https://doi.org/10.1137/0904025)
- **Moré, Wild 2012, "Estimating Derivatives of Noisy Simulations"** [full]. — [DOI](https://doi.org/10.1145/2168773.2168777), [preprint](https://optimization-online.org/wp-content/uploads/2010/11/2787.pdf)

  | Derivative | Near-optimal step | Error order |
  |---|---|---|
  | first, forward | 8^(1/4)·(ef/f2)^(1/2), about 1.68·(ef/f2)^(1/2) | ef^(1/2) |
  | first, central | 3^(1/3)·(ef/f3)^(1/3) (as quoted in [Berahas et al.](https://arxiv.org/abs/1803.10173)) | ef^(2/3) |
  | second, central | 2.33·(ef/f4)^(1/4) | ef^(1/2) |

  - A rough curvature (2 to 4 calls) is enough, and overestimating the step is safer than underestimating it. Central differences gain one to two digits.
  - Evidence: theory for random noise plus quadratics built on 116 matrices; the curvature heuristic failed on 16 of them, generally the noisiest.
  - Limits: the cost in calls is small only if noise estimates are reused.
- **Shi, Xie, Xuan, Nocedal 2022, "Adaptive Finite-Difference Interval Estimation for Noisy Derivative-Free Optimization"** [full]. — [DOI](https://doi.org/10.1137/21M1452470), [arXiv:2110.06380](https://arxiv.org/abs/2110.06380)
  - Claim: bisect on h until r = |f(t+4h) − 4f(t+h) + 3f(t)| / (8·ef) lies in [1.5, 6]. No second derivative is needed, the calls are reused for the derivative, and variants exist for central and second differences.
  - The test does not change under f → a·f + b. The authors point out that one Moré-Wild condition **does** break when a large constant is added.
  - Evidence: one-dimensional functions chosen to be difficult, and L-BFGS on noisy CUTEst problems. More accurate and robust than Moré-Wild, which is cheaper and fails often at noise 0.1. Steps can be reused between iterations and refreshed now and then.
  - Limits: `ef` must be known. An underestimate can prevent termination; an overestimate only gives a larger step. If the relevant higher derivative is zero, h grows until the iteration limit.
  - Code: none found. The algorithm is about 20 lines.
  - Note: the arXiv text gives the truncation error of the second difference as f4·h²/24; the Taylor series and Moré-Wild give f4·h²/12. Use 1/12.
- **Martins, Sturdza, Alonso 2003, "The complex-step derivative approximation"** (classic) [abstract]. Claim: derivatives as accurate as the analysis code, without cancellation. Needs a cost function that accepts complex numbers. Evidence: two large multidisciplinary solvers. Code: [complexify](https://github.com/mdolab/complexify), Fortran, GitHub reports no licence. — [DOI](https://doi.org/10.1145/838250.838251)
- **Baydin, Pearlmutter, Radul, Siskind, "Automatic differentiation in machine learning: a survey"** [full, selected sections]. Claim: exact to working precision up to a small constant overhead; numerical differentiation suffers from rounding and truncation at once. Read with Moré and Wild 2014 on noisy functions. — [arXiv:1502.05767](https://arxiv.org/abs/1502.05767)
- **Kostyrka 2024, "Step-size-selection algorithm benchmark"** (vignette of the R package pnd, not peer reviewed) [read through a summarizing tool]. Compares Curtis-Reid, Stepleman-Winarsky and Mathur. One Curtis-Reid iteration left an error about 414 times the optimum in one example; a fixed step near eps^(1/3) did well. Licence not checked. — [CRAN](https://cloud.r-project.org/web/packages/pnd/vignettes/step-size-selection.html)
- **SciPy**: eps^(1/2) (2-point, complex) or eps^(1/3) (3-point), with eps of the **lower** precision of x and f(x), so a float32 cost gets a larger step. Steps are shrunk or switched to one-sided formulas at bounds. No noise estimate. BSD-3-Clause. — [_numdiff.py](https://github.com/scipy/scipy/blob/main/scipy/optimize/_numdiff.py), [L-BFGS-B options](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-lbfgsb.html)
- **numdifftools**: Python, BSD-3-Clause, active (licence checked, method not reviewed here). — [GitHub](https://github.com/pbrod/numdifftools)

### Inferences
- **Worked numbers** for a chi-square with f2 = 2/σ², forward formula: h = 1.19·σ·sqrt(ef).
  - Constant 1e9 in double precision: ef ≈ 1e-7, h ≈ 4e-4 σ.
  - Single precision with f ≈ 100: ef ≈ 6e-6, h ≈ 3e-3 σ.
  - Near a minimum f3 is small, so central differences tolerate much larger steps, for example 0.01 to 0.1 σ.
- **First thing to try in Minuit2:** measure `ef` once at the start (6 to 8 extra calls in total, not per parameter), feed it in place of the assumed machine precision, and re-measure when a line search fails.
- **Second:** replace the step iteration by the ratio test for central differences. It tells "too small" from "too large", which a fixed relative rule cannot.
- **HESSE:** its optimal step scales as ef^(1/4), clearly larger than the gradient step. Reusing gradient steps is not optimal for second derivatives.
- **Gradients from JAX or similar** help much, but in single precision the gradient is still noisy; a noise level is needed there too.

### Gaps
- No comparison of Minuit's own step iteration with these procedures was found.
- Bounds with an internal sine transformation are not treated in this literature.

## 4. Line search, trust region, cubic regularization: relevant at 1 to 100 parameters?

### Takeaway
At this size linear algebra is free and calls dominate. Regularization and trust regions are interesting because they work with indefinite matrices and replace the ad hoc positive-definite correction, not because of complexity theory. Evidence of fewer calls with quasi-Newton matrices on small problems is modest.

### Cited Findings
- **Nesterov, Polyak 2006, "Cubic regularization of Newton method and its global performance"** (classic) [record]. — [Math. Program. 108, 177-205](https://doi.org/10.1007/s10107-006-0706-8)
- **Cartis, Gould, Toint, "Adaptive cubic regularisation methods for unconstrained optimization. Part I"** (online 2009, issue 2011) [full, selected sections]. — [DOI](https://doi.org/10.1007/s10107-009-0286-5), [preprint](https://pure.unamur.be/ws/files/1332672/cgt31RR_I.pdf)
  - Claim: a cubic term with an adaptive weight keeps the theory of Nesterov and Polyak and is practical.
  - Evidence: 131 small CUTEr problems with **exact Hessians**: 3 failures against 8 for a basic trust region, and better iteration counts. The authors call the results tentative.
  - For quasi-Newton use they suggest SR1 or Powell-symmetric-Broyden, since positive definiteness is not needed; not tested there.
  - Code: GALAHAD contains production versions; GitHub shows no standard licence id for [GALAHAD](https://github.com/ralna/GALAHAD), so check before use.
- **Part II: worst-case complexity** (online 2010) [record]. — [Math. Program. 130, 295-319](https://doi.org/10.1007/s10107-009-0337-y)
- **Gould, Porcelli, Toint (online 2011), "Updating the regularization parameter in the adaptive cubic regularization algorithm"** [abstract]. Interpolation-based updates improve performance. Evidence: large least-squares problems. — [DOI](https://doi.org/10.1007/s10589-011-9446-7)
- **Benson, Shanno 2018, "Cubic regularization in symmetric rank-1 quasi-Newton methods"** [abstract]. **Closest to our case.** Claim: cubic regularization repairs the weak points of SR1, keeps n-step termination on convex quadratics and yields a positive definite matrix. Evidence: extensive CUTEr tests. — [Math. Program. Comput. 10, 457-486](https://doi.org/10.1007/s12532-018-0136-7)
- **Kanzow, Steck 2023, "Regularization of limited memory quasi-Newton methods for large-scale nonconvex minimization"** [abstract]. Regularized L-BFGS is competitive with line-search and trust-region L-BFGS, and may beat some, mainly with nonmonotone acceptance. Evidence: all large CUTEst problems. — [DOI, open access](https://doi.org/10.1007/s12532-023-00238-4)
- **Mishchenko 2023, "Regularized Newton Method with Global O(1/k²) Convergence"** [record]. Needs second derivatives. — [SIAM J. Optim. 33, 1440-1462](https://doi.org/10.1137/22M1488752)
- **Lewis, Overton 2012, "Nonsmooth optimization via quasi-Newton methods"** [abstract]. BFGS with a bracketing weak-Wolfe search almost always reaches stationary points of nonsmooth functions in practice; no general proof. — [Math. Program. 141, 135-163](https://doi.org/10.1007/s10107-012-0514-2)
- **Moré, Thuente 1994, "Line search algorithms with guaranteed sufficient decrease"** (classic) [abstract]. The search used in L-BFGS-B-type codes; finite termination except in pathological cases. — [ACM TOMS 20, 286-307](https://doi.org/10.1145/192115.192132)
- **Dennis, Gay, Welsch 1981, "An Adaptive Nonlinear Least-Squares Algorithm" (NL2SOL)** (classic; databases misspell the third author as "Walsh") [abstract]. Updates only the part of the Hessian that Gauss-Newton misses, "sizes" it before the update, and uses a trust region. — [DOI](https://doi.org/10.1145/355958.355965)

### Inferences
- If MIGRAD's line search stays, the cheapest robustness gain is the predicted-versus-actual ratio, relaxed by the noise. A ratio far from 1 says the matrix is poor, which is exactly the case of a "valid" minimum far away.
- Replacing the diagonal shift that makes the matrix positive definite by an adaptive regularization would be a separate experiment. Cubic regularization with exact second derivatives is attractive only when automatic differentiation is available.
- For chi-square fits, the NL2SOL idea uses structure that no general quasi-Newton method can see.

### Gaps
- No recent head-to-head of dense BFGS line search, BFGS trust region and SR1 with cubic term at n ≤ 100 with finite-difference gradients was found. This would have to be measured.

## 5. Stopping tests without units, and detecting the precision limit

### Takeaway
MIGRAD's distance to minimum is already independent of the scaling of the parameters. What is missing is a scale for the function. Established codes divide the same quantity by |f|; the noise literature argues for the noise level instead, since |f| fails near zero and changes with an added constant. Several codes add a second check and a separate status for "no progress possible".

### Cited Findings
- **PORT / NL2SOL tests (Gay)** [source comments read in R's copy]. — [portsrc.f](https://svn.r-project.org/R/trunk/src/library/stats/src/portsrc.f)
  - "Relative function convergence": predicted reduction of the full Newton step ≤ tolerance·|f|, **and** the last actual reduction was at most twice the predicted one. The second condition guards against a bad model.
  - "Singular convergence" and "false convergence" are separate return codes; the latter means tiny steps with little or no decrease.
  - R is GPL; the licence of the netlib original was not checked.
- **SAS/IML** [read through a summarizing tool]: default test gᵀG⁻¹g / max(|f|, FSIZE) ≤ 1e-8, called normalized predicted reduction. This is the distance to minimum divided by the function. FSIZE is a user-given size of f. — [SAS documentation](https://support.sas.com/documentation/cdl/en/imlug/66845/HTML/default/imlug_nonlinearoptexpls_sect019.htm)
- **L-BFGS-B / SciPy**: (f_k − f_{k+1})/max(|f_k|, |f_{k+1}|, 1) ≤ ftol, or largest projected gradient component ≤ gtol. The first changes with constants, the second with the units of f and x. — [SciPy documentation](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-lbfgsb.html)
- **Moré, Wild 2011, section 9** [full]: gradient-norm tolerances depend on the scale. They propose stopping when 0 < f_k − f_{k+1} ≤ μ·ef with μ ≥ 1. This is scale-invariant, and unlike a test relative to |f| it survives f → 0. Weakness: a short step can trigger it far from the minimum. Evidence: one parameter-estimation example. — [preprint](https://optimization-online.org/wp-content/uploads/2010/03/2557.pdf)
- **Berahas, Byrd, Nocedal 2019**: the smallest reachable gradient norm is of order ef^(1/2) (forward) or ef^(2/3) (central); a moving average of f reduces early stops. They say no single test suits all cases. — [arXiv:1803.10173](https://arxiv.org/abs/1803.10173)
- Independent warning: with its noise-based stop, the noise-tolerant BFGS code reached a gradient tolerance of 1e-2 in 50 % of runs, against 81 % with other settings. Noise stops trade accuracy for calls. — [Hamaguchi et al. 2026](https://arxiv.org/abs/2603.10642)
- **Dezfulian, Wächter, "On the Convergence of Interior-Point Methods for Bound-Constrained Nonlinear Optimization Problems with Noise"** (arXiv 2024, journal 2026) [full, selected sections]. Claim: a practical test that needs only noise levels and quantities known during the run. It bounds gᵀG⁻¹g, the same form as the distance to minimum. Evidence: proof and numerical tests. — [DOI](https://doi.org/10.1137/24M1666537), [arXiv:2405.11400](https://arxiv.org/abs/2405.11400)
- **Hager, Zhang 2005, "A New Conjugate Gradient Method with Guaranteed Descent and an Efficient Line Search"** [abstract]. Claim: near a minimum the decrease of f cannot be evaluated accurately; "approximate Wolfe" conditions built from derivatives can. Evidence: CUTE comparison with L-BFGS. — [SIAM J. Optim. 16, 170-192](https://doi.org/10.1137/030601880)
- **Bellavia, Gurioli, Morini, Toint 2021, "The Impact of Noise on Evaluation Complexity: The Deterministic Trust-Region Case"** [abstract; preprint]. Claim: noise can end a run early, and the reachable optimality can be estimated in that case. — [arXiv:2104.02519](https://arxiv.org/abs/2104.02519)
- **Larson, Wild 2013, "Non-intrusive termination of noisy optimization"** [record]. Title and authors confirmed, content not read. — [Optim. Methods Softw. 28, 993-1011](https://doi.org/10.1080/10556788.2012.656116)

### Inferences
- **Noise floor of the distance to minimum.** With optimal forward differences the expected squared gradient error is √2·f2·ef (Moré-Wild eq. 7). Then ½·g²/f2 is about 0.7·ef **per parameter** from noise alone. A tolerance below roughly n·ef cannot be reached with forward differences; central differences go lower. This gives an honest status, "limited by precision", with no dependence on units.
- **Proposal for the test:** accept when the distance to minimum is below the user tolerance **and** the last actual and predicted reductions agree within a factor of about 2 (the PORT safeguard). This targets "valid but far away" directly and costs no calls.
- **Costs not in units of standard deviations:** there is no way to guess the unit from f alone. Options: a user-given scale (FSIZE-like; `errordef` already plays this role), or a second test that the steps are small compared with the parameter errors. The source-backed relative |f| test would be wrong for likelihoods with arbitrary constants.
- The distance to minimum is only as good as the matrix in it. If the last Hessian is old or n updates have not been made, recompute it before declaring success.

### Gaps
- Dennis and Schnabel (scaled relative gradient) and Gill, Murray and Wright (combined tests) are the usual textbook references. Neither was opened: **unverified**.
- **Nocedal, Wright, "Numerical Optimization", 2nd ed. 2006** [record]: existence confirmed, no statement checked in the text. — [DOI](https://doi.org/10.1007/978-0-387-40065-5)

## 6. L-BFGS-B since 1997, and behaviour next to bounds

### Takeaway
The official code changed once (version 3.0, 2011): a better subspace step and a fix of the machine-precision estimate. SciPy translated it to C in 1.15. Documented weaknesses concern the choice of the active set and rounding in the line search. No paper was found that quantifies failures of L-BFGS-B at bounds on smooth problems.

### Cited Findings
- **Byrd, Lu, Nocedal, Zhu 1995, "A Limited Memory Algorithm for Bound Constrained Optimization"** (classic) [abstract]. Gradient projection plus limited-memory matrix. — [SIAM J. Sci. Comput. 16, 1190-1208](https://doi.org/10.1137/0916069)
- **Zhu, Byrd, Lu, Nocedal 1997, "Algorithm 778: L-BFGS-B"** (classic) [abstract]. The Fortran code. — [ACM TOMS 23, 550-560](https://doi.org/10.1145/279232.279236)
- **Morales, Nocedal 2011, "Remark on Algorithm 778"** [abstract]. Two changes: a simple modification of the subspace minimization with significantly better performance, and a correction for an error from the routine that estimates machine precision. — [ACM TOMS 38, 1-4](https://doi.org/10.1145/2049662.2049669)
- Version 3.0 is from August 2011, under the 3-clause BSD licence. — [project page](http://users.iems.northwestern.edu/~nocedal/lbfgsb.html)
- **SciPy's C translation**: [PR 21314](https://github.com/scipy/scipy/pull/21314). An open report describes an early stop on a two-parameter Rosenbrock function (f = 1.5e-3 instead of 1e-12); a SciPy developer could not reproduce it on some systems, another could. Cause unresolved in what was read. — [issue 23161](https://github.com/scipy/scipy/issues/23161). A counter bug in the Cauchy-point routine was fixed later. — [PR 24206](https://github.com/scipy/scipy/pull/24206)
- **Keskar, Wächter 2017, "A limited-memory quasi-Newton algorithm for bound-constrained non-smooth optimization"** [full, selected sections]. Claim: L-BFGS-B takes its active set from the first minimizer along the projected gradient path, which can miss a bound that is active at the solution; the set can fluctuate rapidly. Evidence: a two-variable example and 250 **nonsmooth** instances. Code: [NQN](https://github.com/keskarnitish/NQN), Python, MIT, last push 2016. — [DOI](https://doi.org/10.1080/10556788.2017.1378652), [arXiv:1612.07350](https://arxiv.org/abs/1612.07350)
- **Bertsekas 1982, "Projected Newton Methods for Optimization Problems with Simple Constraints"** (classic) [abstract]. Claim: a projected Newton step works if the matrix is made partly diagonal; many bounds can enter or leave at once. Evidence: examples up to 10,000 variables, and described as competitive for small ones. — [SIAM J. Control Optim. 20, 221-246](https://doi.org/10.1137/0320018), [MIT copy](https://dspace.mit.edu/bitstream/1721.1/959/1/P-1124-15617399.pdf)
- **Kim, Sra, Dhillon 2010, "Tackling Box-Constrained Optimization via a New Projected Quasi-Newton Approach"** [abstract]. Convergence with a simple Armijo rule, strictly convex problems only; tested on two problem types. — [DOI](https://doi.org/10.1137/08073812X)
- **Hager, Zhang 2006, "A New Active Set Algorithm for Box Constrained Optimization"** [abstract]. Gradient projection steps plus an unconstrained method on the free variables; ends up unconstrained without restarts. — [SIAM J. Optim. 17, 526-557](https://doi.org/10.1137/050635225)
- **Kimiaei, Neumaier, Azmi 2022, "LMBOPT: a limited memory method for bound-constrained optimization"** [abstract]. Directions built to reduce zigzagging, with safeguards for finite precision. Recommends LMBOPT, ASACG or LMBFG-EIG-MS by problem class; L-BFGS-B is not in that list. — [Math. Program. Comput. 14, 271-318](https://doi.org/10.1007/s12532-021-00213-x)
- **Curtis, Robinson, Zebiane 2025, "Active-Set Identification in Noisy and Stochastic Optimization"** [full, introduction only; preprint]. Claim: with a fixed noise level active bounds are identified near a solution only if they are strongly active; for weakly active ones the noise must shrink with the distance. — [arXiv:2509.00888](https://arxiv.org/abs/2509.00888)
- **Baran, Bergmann, Przybysz 2026, "A Riemannian quasi-Newton algorithm for optimization with Euclidean bounds"** [full, selected sections; preprint]. Useful here as a data point: of Ipopt, L-BFGS-B and UNO, the standard L-BFGS-B did best on their Euclidean problems. — [arXiv:2605.10573](https://arxiv.org/abs/2605.10573)
- **LBFGS++** is a C++ header library with L-BFGS-B under MIT, active. Quality not assessed. — [GitHub](https://github.com/yixuan/LBFGSpp)

### Inferences
- **Stuck at a limit:** all these methods keep the bounds explicit and use the sign of the gradient to release a variable. Minuit's sine transformation makes the internal gradient vanish at the limit, so that information is lost. A release test at the end costs little: take the one-sided **external** derivative at the limit and restart if it points inwards.
- A projected BFGS in the style of Bertsekas, with a dense matrix, fits 1 to 100 parameters better than L-BFGS-B's limited memory.
- At a weakly active limit, noisy derivatives cannot decide reliably whether the limit is active. The honest answer is to report it.

### Gaps
- The text of the 2011 remark was not accessible, so the exact change of the subspace step is not described here.
- No systematic study of L-BFGS-B failures on smooth problems with finite differences was found, only reports by users.

## 7. Which ideas are worth trying for the listed defects?

### Takeaway
Three cheap changes cover most defects: measure the noise level, compare predicted with actual decrease before declaring success, and guard updates against gradient noise. The sources support each idea; none has been tested in Minuit.

### Cited Findings
- On non-finite values: PRIMA replaces NaN and +infinity returned by the function by a large finite number, and replaces NaN in the parameters before the call. BSD-3-Clause. — [evaluate.f90](https://github.com/libprima/prima/blob/main/fortran/common/evaluate.f90)
- Optim.jl users report that the Hager-Zhang line search stops with an assertion on non-finite values and are advised to use plain backtracking. Forum and issue posts, seen in search results only. — [Julia forum](https://discourse.julialang.org/t/optim-with-occasionally-non-finite-values/10174), [Optim.jl issue 713](https://github.com/JuliaNLSolvers/Optim.jl/issues/713)
- The other ideas are cited in sections 1 to 6.

### Inferences

| Defect | What the sources suggest | Cost | Support |
|---|---|---|---|
| Derivative step wrong with a large constant or single precision | Measure `ef` (ECnoise), then ratio test (Shi 2022) | 6 to 8 calls once, a few per refreshed step | strong, synthetic noise |
| Early stop when the cost is not in standard deviations | Explicit scale of f; report the noise floor; no default relative to f | none | moderate |
| "Valid" far from the minimum with a poor Hessian | Actual versus predicted reduction (PORT); recompute the Hessian if it is old | none, or one Hessian | long practice, no study read |
| Stuck at a limit | One-sided external derivative at the limit, restart; longer term a projected method | 1 to 2 calls per limit | principle well known, variant untested |
| NaN parameters after an infinite value | Never interpolate through a non-finite value, backtrack instead; check parameters before each call | none | practice of other codes |
| Hessian estimate off for 30 or more parameters | Do not use it for uncertainties; count updates since the last full Hessian | one HESSE | strong |

- **Suggested order:** (1) non-finite guard and predicted/actual check, (2) noise estimate feeding steps and a "limited by precision" status, (3) noise-based update skipping, (4) experiments with BFGS only, regularization, or a projected method.
- Usable code: BFGS-E (MIT, Python) and qnlab (MIT, Python) as references; nothing found is a drop-in C++ component. ECnoise and the ratio test are short enough to write from the papers.

### Gaps
- All gains quoted come from other codes and mostly from synthetic noise. Each needs a before/after measurement in Minuit2 on accuracy and number of calls.
- The statements about Minuit's internals here follow the task description and general knowledge of its sine transformation; the Minuit2 source was not checked for these notes. The original paper, **James, Roos 1975, "Minuit - a system for function minimization and analysis of the parameter errors and correlations"**, was seen as [record] only. — [DOI](https://doi.org/10.1016/0010-4655(75)90039-9)
