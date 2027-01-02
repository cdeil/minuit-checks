# Modern software for local optimization and model fitting (state: 2 January 2027)

How to read this file

- "Commits 2026" is the number of commits on the default branch since 2026-01-01. Dates, commits, stars and licences come from the GitHub, PyPI and crates.io interfaces, read on 2027-01-02. The link is the repository or the package page.
- "Wheel" means that `uv pip compile --only-binary :all:` found a wheel for Python 3.12 and 3.13 on Linux x86-64 and macOS arm64 (target macOS 15 for the packages with compiled code). Nothing was installed or run.
- **[repo]**: read in the README, documentation source or source code of the repository. **[paper]**: read in the text of the PDF. **[page]**: read through a page summary, not word by word. **[unverified]**: could not be opened, or only seen in a search result.
- A claim by the authors of a package is marked as such. Most benchmarks below were made by the authors of one of the compared packages.

## 1. What is basin.rs?

### Takeaway
Basin is a young (first commit April 2026), very active, pure Rust optimization library by one statistician, Johan Larsson (University of Copenhagen). It is a well organised collection of known algorithms, many of them ports (PRIMA, L-BFGS-B 3.0, MINPACK style LM, SciPy style TRF), not a source of new methods. It has no uncertainties. Python bindings exist in the repository but are not published.

### Cited Findings

**What it is**
- The website describes a Rust library with a choice of solvers and linear algebra backends that runs natively and in the browser. It names no author, licence, version or benchmark numbers on the front page. **[page]** — [basin.rs](https://basin.rs)
- Author: Johan Larsson, Department of Mathematical Sciences, University of Copenhagen. The paper is an arXiv preprint of 11 August 2026, 8 pages. No journal is listed. **[paper]** — [arXiv:2608.11279](https://arxiv.org/abs/2608.11279)
- Repository `jolars/basin`: created 2026-04-30, 134 stars, 1038 commits in 2026, of which 925 by the author. Other people contributed 4 commits, the rest are bots. — [GitHub](https://github.com/jolars/basin)
- Latest release 4.2.1 (2026-12-25). Four major versions in eight months, so the interface is not stable. 167 718 downloads in total. Licence MIT or Apache-2.0. — [crates.io](https://crates.io/crates/basin), [GitHub](https://github.com/jolars/basin)
- The author states that generative AI (Claude Code) was used substantially for code, tests and documentation, and that he made the design decisions and reviewed everything. The Powell solvers were checked numerically against PRIMA, L-BFGS-B against the original Fortran. **[paper]** — [arXiv:2608.11279](https://arxiv.org/abs/2608.11279)

**What it implements [repo]** — [README](https://github.com/jolars/basin)
- Gradient methods: gradient descent, nonlinear CG, BFGS, L-BFGS, L-BFGS-B, trust-region Newton (Steihaug, dogleg, Moré-Sorensen).
- Least squares: Gauss-Newton, LM with Cholesky, LM with pivoted QR, LM with bounds, trust-region reflective.
- Without derivatives: Nelder-Mead, NEWUOA, BOBYQA, LINCOA, COBYLA, MADS. Global: CMA-ES, differential evolution, basin hopping, DIRECT and others.
- Constraints: box, linear, nonlinear. SLSQP, log barrier, augmented Lagrangian.

**Design choices that matter for fitting [repo]**
- LM scales with the column norms of the Jacobian and keeps the largest value seen, as Moré (1978) — [LM guide](https://basin.rs/guide/solvers/nonlinear-least-squares/levenberg-marquardt/)
- TRF uses Coleman-Li scaling by the distance to the bound, an SVD that drops directions below a rank cutoff (minimum-norm step), and removes parameters with equal bounds from the model — [TRF guide](https://basin.rs/guide/solvers/nonlinear-least-squares/trust-region-reflective/)
- The general trust-region Newton method does not scale. The guide tells the user to scale the coordinates — [trust-region guide](https://basin.rs/guide/solvers/trust-region/trust-region-newton/)
- Finite differences: `h = eps_f^(1/3) * max(|x|, 1)` for central gradients, MINPACK `fdjac2` steps for Jacobians. `eps_f` is a user setting for the relative accuracy of the function. There is a wrapper that keeps the probes inside the bounds, and a checker for user derivatives. The documentation says that the probes are **not** included in the evaluation counts — [numdiff.rs](https://github.com/jolars/basin/blob/main/crates/basin/src/core/numdiff.rs)
- Stopping rules are tied to the solver by the type system: a gradient tolerance on a method without gradient does not compile. **[paper]** — [arXiv:2608.11279](https://arxiv.org/abs/2608.11279)
- The result says why the run ended (`report.termination`) — [getting started](https://basin.rs/guide/getting-started/)

**Claims and evidence**
- The paper claims that Basin "generally outperforms argmin and nlopt and is on par with gomez". It contains no table or figure for this and points to the website. **[paper]** — [arXiv:2608.11279](https://arxiv.org/abs/2608.11279)
- The website compares single solvers on one or two problems each, for example LM on a fit of 16 exponentials and dogleg on NIST BoxBOD, as interactive charts. It is not a benchmark of robustness. The documentation says that these are comparisons including implementation costs, not of identical numerical work. I could not read numbers from the charts — [least-squares benchmarks](https://basin.rs/guide/benchmarks/least-squares/), [method](https://github.com/jolars/basin/blob/main/web/README.md)
- The only table of numbers I found is the comparison of the development Python bindings with SciPy. SciPy time divided by Basin time: BFGS on Rosenbrock 2D with finite differences 13.6, L-BFGS-B on a 64-dimensional box quadratic 2.9, TRF on a bounded exponential (80 x 3) with finite differences 2.5. In the other direction, TRF on a dense linear problem with 512 x 32 is about **156 times slower** than SciPy, with 1024 x 64 about 218 times. **[repo]** — [summary.csv](https://github.com/jolars/basin/blob/main/crates/basin-python/benchmarks/results/summary.csv)

**Python access**
- `crates/basin-python` was added on 2026-12-03. It has `minimize` (BFGS, L-BFGS-B, Nelder-Mead), `least_squares` (TRF with bounds) and a root finder, with SciPy-like arguments. `Cargo.toml` calls it "Development Python bindings" and sets `publish = false` — [repo](https://github.com/jolars/basin/tree/main/crates/basin-python)
- The PyPI project `basin` (version 0.1, 2010) is unrelated — [PyPI](https://pypi.org/project/basin/)

### Inferences
- Worth including? Low priority. Its algorithms are available in Python already, closer to the original: PRIMA through SciPy, TRF and L-BFGS-B through SciPy. Effort: medium (Rust toolchain and maturin build from the repository).
- What it teaches: a tidy separation of problem, solver, stopping rule and report, an explicit setting for the precision of the function, and probes that respect bounds.
- The slow dense TRF and the speed of change say "young". I would not use it as a reference.

### Gaps
- No uncertainties, covariance or multistart helper found in the README or the solver guide. I did not search the full API reference.
- Behaviour with NaN: the documentation mentions finiteness checks and that an infinite value poisons the finite differences. Not tested.

## 2. Packages by language

### Takeaway
For a comparison from Python the best value for little effort is in: **DFO-LS, Py-BOBYQA, COBYQA, NLopt, fides, GALAHAD (now on PyPI), Optimistix, pyceres and Uno**. Most have wheels or are pure Python. The Julia packages are strong and active, but need a Julia runtime. JAXopt is discontinued, JAXFit is dormant with an active successor (NLSQ).

### Cited Findings

#### 2.1 Overview

| Package | Latest release | Commits 2026 | Licence | From Python |
|---|---|---:|---|---|
| [argmin](https://github.com/argmin-rs/argmin) (Rust) | 0.11.0, 2025-09-28 | 0 | MIT or Apache-2.0 | no binding found |
| [levenberg-marquardt](https://github.com/rust-cv/levenberg-marquardt) (Rust) | 0.15.0, 2025-08-03 | not counted | MIT | no binding found |
| [gomez](https://github.com/datamole-ai/gomez) (Rust) | 0.5.1, 2025-08-23 | 0 | MIT | no binding found |
| [arael](https://github.com/harakas/arael) (Rust) | 0.11.2, 2027-01-02 | not counted | MIT | generated per model |
| [Optimistix](https://github.com/patrick-kidger/optimistix) (JAX) | 0.1.0, 2026-02-16 | 18 | Apache-2.0 | wheel |
| [JAXopt](https://github.com/google/jaxopt) (JAX) | 0.8.5, 2025-04-14 | 7 | Apache-2.0 | wheel, **discontinued** |
| [Optax](https://github.com/google-deepmind/optax) (JAX) | 0.2.9, 2026-11-11 | 256 | Apache-2.0 | wheel |
| [JAXFit](https://github.com/Dipolar-Quantum-Gases/jaxfit) (JAX) | 0.0.5, 2023-06-23 | 0 | BSD-3 | wheel, dormant |
| [NLSQ](https://github.com/imewei/NLSQ) (JAX) | 0.8.2, 2026-12-03 | 1078 | MIT | wheel |
| [Theseus](https://github.com/facebookresearch/theseus) (PyTorch) | 0.2.3, 2025-02-10 | 0 | MIT | hard, see below |
| [PyPose](https://github.com/pypose/pypose) (PyTorch) | 0.9.5, 2026-04-12 | 98 | Apache-2.0 | wheel |
| [fides](https://github.com/fides-dev/fides) (Python) | 0.8.2, 2026-10-25 | 23 | BSD-3 | source only, Python code |
| [optimagic](https://github.com/optimagic-dev/optimagic) (Python) | 0.5.4, 2026-07-28 | not counted | MIT | wheel |
| [Optim.jl](https://github.com/JuliaNLSolvers/Optim.jl) | 2.3.2, 2026-09-14 | 71 | MIT | Julia |
| [Optimization.jl](https://github.com/SciML/Optimization.jl) | 5.9.4, 2027-01-01 | 512 | MIT | Julia |
| [NonlinearSolve.jl](https://github.com/SciML/NonlinearSolve.jl) | 4.34.2, 2026-12-28 | 668 | MIT | Julia |
| [LeastSquaresOptim.jl](https://github.com/matthieugomez/LeastSquaresOptim.jl) | 0.8.10, 2026-06-24 | 12 | MIT | Julia |
| [Manopt.jl](https://github.com/JuliaManifolds/Manopt.jl) | 1.0.2, 2027-01-01 | 95 | MIT | Julia |
| [JSOSolvers.jl](https://github.com/JuliaSmoothOptimizers/JSOSolvers.jl) | 0.14.10, 2026-12-10 | 38 | MPL-2.0 | Julia |
| [Ceres](https://github.com/ceres-solver/ceres-solver) (C++) | 2.2.0, tag of 2023-10-13 | 354 | BSD-3 | wheel: [pyceres](https://pypi.org/project/pyceres/) 2.6, 2025-11-05 |
| [Ipopt](https://github.com/coin-or/Ipopt) (C++) | 3.14.20, 2026-08-27 | 18 | EPL-2.0 | [cyipopt](https://pypi.org/project/cyipopt/) 1.8.0, 2026-12-12, conda |
| [Uno](https://github.com/cvanaret/Uno) (C++) | 3.0.1, 2026-12-30 | 625 | MIT | wheel: [unopy](https://pypi.org/project/unopy/) 0.5.1 |
| [NLopt](https://github.com/stevengj/nlopt) (C/C++) | 2.11.0, 2026-06-05 | 29 | LGPL by default, MIT without the luksan code | [wheel](https://pypi.org/project/nlopt/), 2026-07-17 |
| [GSL](https://ftp.gnu.org/gnu/gsl/) (C) | 2.9, listed with 2026-11-30 | – | GPL (not checked) | [pygsl](https://pypi.org/project/pygsl/) 2.6.7, source only |
| [dlib](https://github.com/davisking/dlib) (C++) | 20.1, 2026-11-14 | 89 | BSL-1.0 | [source only](https://pypi.org/project/dlib/) |
| [Eigen LM](https://gitlab.com/libeigen/eigen) (C++) | Eigen 5.0.1, 2025-11-11 | – | not checked | own wrapper needed |
| [PRIMA](https://github.com/libprima/prima) (Fortran) | 0.7.2, 2023-10-08 | 596 | BSD-3 | see 2.6 |
| [COBYQA](https://github.com/cobyqa/cobyqa) (Python) | 1.1.4, 2026-08-31 | 46 | BSD-3 | wheel, also in SciPy |
| [DFO-LS](https://github.com/numericalalgorithmsgroup/dfols) (Python) | 1.6.5, 2026-03-23 | 24 | GPL-3.0-or-later | wheel |
| [Py-BOBYQA](https://github.com/numericalalgorithmsgroup/pybobyqa) (Python) | 1.5.0, 2024-09-16 | 8 | GPL-3.0-or-later | wheel |
| [NOMAD](https://github.com/bbopt/nomad) (C++) | 4.6.0, 2026-08-26 | 78 | LGPL-3.0 | wheel: [PyNomadBBO](https://pypi.org/project/PyNomadBBO/) |
| [RALFit](https://github.com/ralna/RALFit) (Fortran) | no release; 2.0.0 in CMake | 4 | BSD-3 | build with CMake |
| [GALAHAD](https://github.com/ralna/GALAHAD) (Fortran) | 5.5.5, 2026-12-04 | 1132 | BSD-style text (GitHub: no standard licence) | wheel: [galahad-optrove](https://pypi.org/project/galahad-optrove/) |
| [fortran-lang/minpack](https://github.com/fortran-lang/minpack) | 2.0.0-rc.1, 2022-05-20 | 0 | MIT (as shown in the file) | not on PyPI |
| [jacobwilliams/lbfgsb](https://github.com/jacobwilliams/lbfgsb) | 1.0.0, 2024-01-01 | 0 | BSD-3 | not found |

Note on Ceres: GitHub shows the release 2.2.0 with the date 2026-11-27, but the tagged commit is from 2023-10-13. So there has been **no new version for three years**, in spite of steady work on the main branch. The version history has a long "Unreleased" section (GPU solvers, mixed precision, Abseil in place of glog) — [version history](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/version_history.rst)

#### 2.2 Rust
- **argmin.** Line searches (Hager-Zhang, Moré-Thuente), trust region (Steihaug, dogleg), CG, BFGS, L-BFGS, DFP, SR1, Gauss-Newton, Nelder-Mead, particle swarm. Observers and checkpoints. No LM and no method for bounds in its list. **[repo]** No commit since 2025-10-02 — [argmin](https://github.com/argmin-rs/argmin)
  - *For the readers:* not worth including. Its observer idea (a callback that records every iteration) is good design.
- **levenberg-marquardt**: an LM crate of the rust-cv group, 365 100 recent downloads on crates.io — [repo](https://github.com/rust-cv/levenberg-marquardt), [crates.io](https://crates.io/crates/levenberg-marquardt). *Not worth including*: one algorithm, no Python.
- **arael**: nonlinear least squares for robotics. Models are differentiated symbolically at compile time. It has LM, robust losses, parameter covariance, model validation, gradient checks and a documentation section "My solve doesn't converge. What do I check?". **[repo]** — [arael](https://github.com/harakas/arael)
  - *For the readers:* the troubleshooting guide is a good example. A comparison would need a model in Rust for each problem: hard.
- **minuit2-rs**: see section 3.

#### 2.3 Python with automatic differentiation
- **Optimistix.** Gauss-Newton, LM, indirect LM, dogleg, BFGS, L-BFGS, DFP, nonlinear CG, Nelder-Mead, golden section. The parts (descent, search, stopping) can be combined. Automatic derivatives only. Stops when the change in parameters **and** the change in the function are below `atol + rtol*|value|`. **[repo]** — [solver list](https://github.com/patrick-kidger/optimistix/tree/main/optimistix/_solver), [termination](https://github.com/patrick-kidger/optimistix/blob/main/optimistix/_misc.py)
  - Since 0.1.0 a solve ends when a value is not finite — [release notes](https://github.com/patrick-kidger/optimistix/releases/tag/v0.1.0)
  - DFP, the update formula of MIGRAD, was contributed in 0.0.11 by the author of evermore — [release notes](https://github.com/patrick-kidger/optimistix/releases/tag/v0.0.11)
  - I found no bounds, no scaling and no covariance in the least-squares documentation. **[page]** — [docs](https://docs.kidger.site/optimistix/api/least_squares/)
  - *For the readers:* worth including for problems written in JAX. Easy to install. The functions must be rewritten in JAX. Good for a clean DFP versus BFGS comparison with equal line search.
- **JAXopt.** The README says that it is no longer maintained or developed, and parts moved to Optax. **[repo]** — [JAXopt](https://github.com/google/jaxopt). *Do not include.*
- **Optax.** The only quasi-Newton method is L-BFGS, with a line search. There is a folder `second_order`, where I saw only a file `_deprecated.py`. **[page, repo]** — [optimizers](https://optax.readthedocs.io/en/latest/api/optimizers.html), [repo](https://github.com/google-deepmind/optax/tree/main/optax/second_order). *Not worth including*: made for training networks.
- **JAXFit / NLSQ.** JAXFit puts SciPy's TRF on the GPU with automatic Jacobians (paper of August 2022) — [arXiv:2208.12187](https://arxiv.org/abs/2208.12187). NLSQ continues it (its licence names both groups). It adds multistart, CMA-ES, a covariance matrix and a diagnostics module with coded findings: rank-deficient Fisher matrix (IDENT-001), ill-conditioned (IDENT-002), strongly correlated pairs (CORR-001). **[repo]** — [NLSQ](https://github.com/imewei/NLSQ), [identifiability.py](https://github.com/imewei/NLSQ/blob/main/nlsq/diagnostics/identifiability.py)
  - Its own timings: on the CPU SciPy `trf` is faster up to 10 000 points, and SciPy `lm` is faster than NLSQ `curve_fit` from 1000 to 1 million points. The gain is at 1 million points and more. **[repo]** — [performance](https://github.com/imewei/NLSQ#performance)
  - An experience worth noting: its source says that correcting the Jacobian in each iteration made fits diverge, so the checks now run only at the start. **[repo]** — [guard.py](https://github.com/imewei/NLSQ/blob/main/nlsq/stability/guard.py)
  - *For the readers:* the **coded diagnostics are the best example found** for messages in words. Including it as a minimizer adds little over SciPy TRF.
- **Theseus, PyPose.** Theseus has Gauss-Newton, LM and dogleg for robotics, last commit 2025-01-16. PyPose has Gauss-Newton and LM, with damping proportional to the diagonal and clamped to 1e-6 … 1e32. **[repo]** — [Theseus](https://github.com/facebookresearch/theseus), [PyPose optimizer](https://github.com/pypose/pypose/blob/main/pypose/optim/optimizer.py)
  - *For the readers:* not worth including. I could not resolve wheels for Theseus (its dependency scikit-sparse has none).
- **tinygrad** has only SGD, Muon, LARS, Adam, AdamW and LAMB. **[repo]** — [optim.py](https://github.com/tinygrad/tinygrad/blob/master/tinygrad/nn/optim.py). *Not relevant.*

#### 2.4 Julia
- **Optim.jl.** BFGS, L-BFGS, CG, Newton, Newton trust region, Nelder-Mead, interior-point Newton, Fminbox, now also L-BFGS-B. **[repo]** — [source](https://github.com/JuliaNLSolvers/Optim.jl/tree/master/src/multivariate/solvers)
  - Its result prints every convergence measure with its value and limit, absolute and relative, marked as passed or not — [README](https://github.com/JuliaNLSolvers/Optim.jl)
  - Recent notes: a NaN slope no longer passes the convergence test, the line search backs off from non-finite values, and BFGS gets optional scaling of the inverse Hessian (Shanno-Phua, Al-Baali, Oren-Luenberger), off by default — [NEWS](https://github.com/JuliaNLSolvers/Optim.jl/blob/master/NEWS.md)
  - *For the readers:* the **table of convergence measures is easy to copy**. The scaling options are candidates for the first steps of MIGRAD.
- **NonlinearSolve.jl.** The default tries Gauss-Newton first, then LM and trust region. LM follows Transtrum and Sethna (geodesic acceleration). The trust region solves the subproblem almost exactly in the way of MINPACK `lmpar`. A variant uses rank-revealing QR of `[J; sqrt(lambda) D]`, so that the condition number is not squared. **[repo]** — [least-squares solvers](https://github.com/SciML/NonlinearSolve.jl/blob/master/docs/src/solvers/nonlinear_least_squares_solvers.md)
  - For bounds it has five native methods. The default wraps them in a **deterministic Sobol multistart**: when a start stalls at a bound, it makes one solve without bounds to see whether a root is close. **[repo]** — [bounded solvers](https://github.com/SciML/NonlinearSolve.jl/blob/master/docs/src/solvers/bounded_solvers.md)
  - The trace can show the condition number of the Jacobian — [diagnostics](https://github.com/SciML/NonlinearSolve.jl/blob/master/docs/src/basics/diagnostics_api.md)
  - Its documentation says that MINPACK is not robust in their benchmarks. This is a claim of the authors — [same page](https://github.com/SciML/NonlinearSolve.jl/blob/master/docs/src/solvers/nonlinear_least_squares_solvers.md)
  - *For the readers:* the strongest modern least-squares collection. Worth including if Julia is acceptable. The sequence "fast, then robust, then restart" is a model for a layer.
- **Optimization.jl**: a common interface with subpackages for about 30 libraries, among them SciPy, PRIMA, NLopt, NOMAD, Ipopt and multistart. **[repo]** — [lib folder](https://github.com/SciML/Optimization.jl/tree/master/lib). *The Julia counterpart of optimagic*.
- **LeastSquaresOptim.jl**: dogleg and LM with QR, Cholesky or LSMR, bounds, finite or automatic differences. **[repo]** — [README](https://github.com/matthieugomez/LeastSquaresOptim.jl). *Reachable through NonlinearSolve.jl, no extra effort.*
- **Manopt.jl**: optimization on manifolds, with LM, quasi-Newton, trust regions, cubic regularization, MADS and CMA-ES. Limits are a manifold (`Hyperrectangle`). Version 1.0.2 warns that quasi-Newton with a full matrix can stop at a point that is not stationary with box constraints. **[repo]** — [solvers](https://github.com/JuliaManifolds/Manopt.jl/tree/master/src/solvers), [changelog](https://github.com/JuliaManifolds/Manopt.jl/blob/master/Changelog.md). *Not needed for these problems.*
- **JSOSolvers.jl**: L-BFGS, TRON (bounds), trunk, and quadratic regularization (R2N, R2NLS). JOSS paper. **[repo]** — [README](https://github.com/JuliaSmoothOptimizers/JSOSolvers.jl). *TRON and regularization are interesting, but need gradients.*
- Julia from Python: [juliacall](https://pypi.org/project/juliacall/) 0.9.38 (2026-12-25) has wheels. It needs a Julia runtime and compilation at the first call.

#### 2.5 C and C++
- **Ceres.** LM and dogleg, line-search methods, robust losses, bounds. **[repo]** — [solving](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst)
  - Scales the Jacobian by its column norms by default (`jacobi_scaling`).
  - Stops on the **relative** change of the cost (1e-6), and on the projected gradient (1e-10). Invalid steps are retried up to 5 times with a smaller region.
  - Covariance: refuses by default when the Jacobian is rank deficient. With `DENSE_SVD` it gives the pseudo-inverse — [covariance](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_covariance.rst)
  - Numerical derivatives include Ridders' method, which estimates its own error — [numerical derivatives](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/numerical_derivatives.rst)
  - *For the readers:* worth including for least squares, easy through pyceres. The handling of rank deficiency is a clear model for HESSE.
- **Ipopt.** Interior point. Scales the problem by the gradient at the start by default. Two levels of convergence: `tol` 1e-8 and an "acceptable" level 1e-6 that must hold for 15 iterations. Widens bounds by 1e-8 by default. Finite differences for gradients are an option. **[page]** — [options](https://www.coin-or.org/Ipopt/OPTIONS.html)
  - *For the readers:* the **two levels "converged" and "acceptable"** fit the recurring question about fits just above the EDM limit. Already in zfit and optimagic. Needs conda or a compiler.
- **Uno.** Builds SQP and interior-point methods from exchangeable parts. Articles in Mathematical Programming Computation and JOSS, both 2026. **[repo]** — [Uno](https://github.com/cvanaret/Uno). *Needs derivatives. Easy to install, interesting only for constrained fits.*
- **NLopt.** Local without derivatives: COBYLA, BOBYQA, NEWUOA, PRAXIS, Nelder-Mead, Sbplx. With gradient: MMA, CCSAQ, SLSQP, L-BFGS, truncated Newton, VAR2. Global: DIRECT, CRS2, MLSL multistart and others. COBYLA and BOBYQA rescale the parameters by the initial steps. The author recommends to compare algorithms by a common target value of the function, as the tolerances differ. **[page]** — [algorithms](https://nlopt.readthedocs.io/en/latest/NLopt_Algorithms/)
  - PRIMA lists known defects of the old Powell code that NLopt wraps: infinite loops, uninitialised variables, a best point that is not returned. **[repo]** — [PRIMA, bug fixes](https://github.com/libprima/prima#bug-fixes)
  - *For the readers:* include BOBYQA and Sbplx as baselines. Easy.
- **GSL.** The GNU page refused all requests. From a search result: LM with optional geodesic acceleration, dogleg, 2D subspace, scaling after Moré, Levenberg or Marquardt. **[unverified]** — [manual](https://www.gnu.org/software/gsl/doc/html/nls.html). *pygsl must be compiled. FitBenchmarking uses only the older `lmsder` and `lmder` through it* — [minimizer list](https://github.com/fitbenchmarking/fitbenchmarking/blob/master/docs/source/users/options/minimizer_option.rst)
- **dlib.** LM, a variant that mixes LM with quasi-Newton for large residuals, BOBYQA, box-constrained search, and `find_min_global`, which needs only bounds. No covariance mentioned. **[page]** — [optimization](https://dlib.net/optimization.html). *Only `find_min_global` is special. Needs compilation.*
- **Eigen** has an LM in the style of MINPACK in its contributed part. It was moved from `unsupported` to `contrib` in September 2026, and a fix for the sparse subproblem came in August 2026 — [commits](https://gitlab.com/libeigen/eigen/-/commits/master). *Not worth a wrapper.*

#### 2.6 Without derivatives, and modern Fortran
- **PRIMA.** UOBYQA, NEWUOA, BOBYQA, LINCOA, COBYLA in modern Fortran, mathematically equivalent to Powell's code except for listed fixes. The author claims fewer function evaluations than the old code, with profiles on CUTEst problems up to 200 variables, and says that the old code can be faster when the function is cheap. **[repo]** — [PRIMA](https://github.com/libprima/prima)
  - SciPy uses the Python translation of PRIMA for COBYLA since 1.16.0. **[repo]** — [same README](https://github.com/libprima/prima#python)
  - `prima` on PyPI is a placeholder (0.0). The older [pdfo](https://pypi.org/project/pdfo/) 2.2.0 (2024-06-03) has wheels up to Python 3.12 only.
  - *For the readers:* BOBYQA from PRIMA is worth including. Medium effort: build the wheel from the repository.
- **COBYQA.** Successor of COBYLA with quadratic models. In SciPy as `method="COBYQA"`. — [COBYQA](https://github.com/cobyqa/cobyqa). *Include: free through SciPy.*
- **DFO-LS.** Gauss-Newton without derivatives: a linear model of each residual from the evaluated points, in a trust region. **[repo, paper]** — [user guide](https://github.com/numericalalgorithmsgroup/dfols/blob/master/docs/userguide.rst), [arXiv:1804.00154](https://arxiv.org/abs/1804.00154)
  - `objfun_has_noise=True` changes the defaults for noisy functions. The main tool is a restart when progress stalls, found to be better than averaging or regression.
  - `scaling_within_bounds` maps the bounds to 0 … 1. Named exit codes with text, among them "false success", "slow progress" and "NaN". A table with the progress of each iteration.
  - *For the readers:* **the most relevant package for noisy functions.** Include it. Easy. GPL: fine for a comparison, not for copying code.
- **Py-BOBYQA.** The same features for a general scalar function — [Py-BOBYQA](https://github.com/numericalalgorithmsgroup/pybobyqa). *Include for likelihoods with noise.*
- **NOMAD.** Mesh adaptive direct search for black boxes with constraints. ACM TOMS Algorithm 1027. **[repo]** — [NOMAD](https://github.com/bbopt/nomad). *Too slow for smooth fits (inference). Useful only for failing or discontinuous functions.*
- **RALFit.** Least squares with four models: Gauss-Newton, Newton, a hybrid, and tensor-Newton. Scaling by the Jacobian or the Hessian, bounds, regularization, covariance matrix on request, finite-difference Jacobian and a derivative check. AMD contributes. **[repo]** — [options](https://github.com/ralna/RALFit/tree/master/libRALFit/doc/common)
  - *For the readers:* the hybrid (Gauss-Newton first, then second order) is the interesting idea for fits with large residuals. Needs Fortran and CMake. FitBenchmarking has a controller, and [AOCL Data Analytics](https://github.com/amd/aocl-data-analytics/) contains an adapted version.
- **GALAHAD.** `nls` solves least squares by adaptive regularization with models from Gauss-Newton to tensor, without bounds. `bnls` has bounds. Scaling by the diagonal of JᵀJ or the Hessian. It needs a Jacobian. **[page]** — [nls](https://ralna.github.io/galahad_docs/html/Python/nls.html)
  - *For the readers:* now easy to install (`galahad-optrove`, macOS 15 or newer). Include `nls`/`bnls` and `trb`.
- **fortran-lang/minpack** and **jacobwilliams/lbfgsb** are cleaned-up versions of the old codes without recent activity. *Nothing new for the readers.*

#### 2.7 fides
- Interior trust-region reflective method for bounds (Coleman and Li) for **scalar** functions with gradient. BFGS, SR1, DFP, Gauss-Newton hybrids. The README recommends BFGS or SR1 and says that DFP converges much more slowly or not at all on problems where these succeed. **[repo]** — [fides](https://github.com/fides-dev/fides)
- Named exit flags: `FTOL`, `XTOL`, `GTOL`, `MAXITER`, `NOT_FINITE`, `EXCEEDED_BOUNDARY`, `DELTA_TOO_SMALL`. **[repo]** — [constants.py](https://github.com/fides-dev/fides/blob/main/fides/constants.py)
- *For the readers:* **the closest modern counterpart to MIGRAD with limits**: a scalar function, quasi-Newton, bounds without a sine transformation. Include it. It needs a gradient, so give it the same numerical gradient as MIGRAD.

### Inferences
- Suggested set, in order of value per effort: fides, DFO-LS, Py-BOBYQA, COBYQA, NLopt BOBYQA and Sbplx, pyceres, GALAHAD `bnls` and `trb`, Optimistix (BFGS, DFP, LM), PRIMA BOBYQA, RALFit, NonlinearSolve.jl through juliacall.
- No package combines all four: scalar likelihoods, no derivatives from the user, limits, and uncertainties with MINOS. MINUIT and its ports are still alone there, as far as I found.

### Gaps
- GSL documentation: HTTP 429 on every try.
- I did not install or run any package. "Wheel" says that a file exists, not that it works.
- Not examined: Knitro and other commercial solvers, CasADi, TAO/POUNDERS, tranquilo, IBCDFO ([PyPI](https://pypi.org/project/ibcdfo/), 0.1.0, 2026-05-04), PyBADS.

## 3. High-energy physics and astronomy

### Takeaway
MINUIT is still the standard. Nobody has left it for ordinary fits, but for very large binned fits the move to automatic derivatives and trust-region methods is under way (Rabbit, everwillow), and the 2026 community white paper lists "alternatives or improvements to Minuit" as a priority. Minuit2 itself is developed again, and there are now serious ports to Rust and Julia.

### Cited Findings

**What each framework uses**

| Framework | Default | Others | Latest release |
|---|---|---|---|
| [pyhf](https://github.com/scikit-hep/pyhf) | SciPy **SLSQP** ([code](https://github.com/scikit-hep/pyhf/blob/main/src/pyhf/optimize/opt_scipy.py)) | iminuit | 0.8.0, 2026-11-15 |
| [zfit](https://github.com/zfit/zfit) | not checked | Minuit, own LM, 12 SciPy, 13 NLopt, Ipopt ([list](https://github.com/zfit/zfit/blob/develop/src/zfit/minimize.py)) | 0.28.0, 2025-11-18 |
| [RooFit](https://github.com/root-project/root) | ROOT default minimizer; parallel mode only with Minuit2 ([code](https://github.com/root-project/root/blob/master/roofit/roofitcore/src/RooMinimizer.cxx)) | all ROOT minimizers | ROOT 6.42.02, 2026-12-15 |
| [GooFit](https://github.com/GooFit/GooFit) | Minuit 1 or Minuit2 managers | – | 2.3.0, 2022-05-23 |
| [evermore](https://github.com/pfackeldey/evermore) | none, examples with Optimistix BFGS, Optax and iminuit ([examples](https://github.com/pfackeldey/evermore/tree/main/examples)) | – | 0.4.2, 2026-10-07 |
| [everwillow](https://github.com/MoAly98/everwillow) | Optimistix BFGS ([code](https://github.com/MoAly98/everwillow/blob/main/src/everwillow/_src/inference/fitting.py)) | any Optimistix solver | 0.1.2, 2026-04-03 |
| [Rabbit](https://github.com/WMass/rabbit) | SciPy trust region with Krylov subspaces | other SciPy methods | [0.2.5](https://pypi.org/project/rabbit-fit/), 2025-12-05 |
| [Sherpa](https://github.com/sherpa/sherpa) | LevMar (MINPACK) ([code](https://github.com/sherpa/sherpa/blob/main/sherpa/ui/utils.py)) | Nelder-Mead, Monte Carlo, SciPy, **optimagic** | 4.19.0, 2026-10-14 |
| [3ML](https://github.com/threeML/threeML) | Minuit ([config](https://github.com/threeML/threeML/blob/master/threeML/config/fitting_structure.py)) | ROOT, PAGMO, SciPy, MultiNest, grid | 2.6.1, 2026-09-03 |
| [Gammapy](https://github.com/gammapy/gammapy) | Minuit ([code](https://github.com/gammapy/gammapy/blob/main/gammapy/modeling/fit.py)) | Sherpa, SciPy; covariance only from Minuit | 2.2, 2026-11-27 |

- Sherpa's new optimagic interface warns that numerical gradients lose much of the advantage of gradient-based methods, as Sherpa never has analytic gradients. **[repo]** — [optoptimagic.py](https://github.com/sherpa/sherpa/blob/main/sherpa/optmethods/optoptimagic.py)
- zfit applies the EDM of MINUIT as the common stopping rule to all its minimizers, and has a strategy object that pushes back from NaN. **[repo]** — [termination.py](https://github.com/zfit/zfit/blob/develop/src/zfit/minimizers/termination.py)

**RooFit**
- With `EvalBackend("codegen")` RooFit writes the likelihood as plain C++ and Clad differentiates it. Minuit2 stays the minimizer. In a CMS Combine benchmark a **single fit became slower** in total because of compilation, while a scan with many fits became much faster. The analytic Hessian is on the 2026 work plan. **[paper]** — [arXiv:2609.19761](https://arxiv.org/abs/2609.19761)
- ROOT 6.42: the user function can declare pairs of parameters whose mixed second derivative is zero, and HESSE skips them. RooFit does this automatically and gains 30 % or more for large models. **[repo]** — [6.42 notes](https://github.com/root-project/root/blob/master/README/ReleaseNotes/v642/index.md)
- ROOT 6.44 (in development): `generateGradient()` and `generateHessian()` give exact derivatives to **minimizers outside ROOT**, with a tutorial for SciPy. HESSE no longer turns an unconverged minimum into a valid one. **[repo]** — [6.44 notes](https://github.com/root-project/root/blob/master/README/ReleaseNotes/v644/index.md)

**Published comparisons with MINUIT**
- **FastFit** (Elmarassy, Schmitt, Smith, MIT; arXiv 2610.35927 v2). Newton, BFGS and MIGRAD on three unbinned fits with 2, 10 and 37 parameters, 1000 pseudo-experiments of 100 000 events, EDM tolerance 1e-6. **[paper]** — [arXiv:2610.35927](https://arxiv.org/abs/2610.35927)
  - The abstract says that some BFGS variants are about ten times faster than MIGRAD at the same precision.
  - **The start value of the Hessian matters most.** BFGS with trust region on the 37-parameter fit: 59 iterations from the identity, 21 from the diagonal, 4.8 from a Hessian estimated on another sample, 4.2 from the exact Hessian.
  - With the identity as start and strategy 0, MIGRAD gave a valid minimum in 73 % (10 parameters) and 82 % (37 parameters) of the fits. With a good start 97 to 100 %. With strategy 2 98 to 100 %. BFGS and Newton had 98 to 100 %.
  - The authors note that iminuit accepts an EDM up to 10 times above the goal, so their lower MIGRAD rate is not simply a failure.
  - For many similar fits the estimated Hessian can be shared: its cost is paid once.
- **Rabbit** (Walter, Bendavid, Long; arXiv 2608.26376). Binned fits with TensorFlow, exact Hessian-vector products. Used for the CMS W mass. The likelihood values agree with Combine. With 1000 bins and 1024 systematic uncertainties it needs less than 10 s, where pyhf (with Minuit or L-BFGS) and Combine exceed the limit of 10 minutes. For simple models Combine is fastest. **[paper]** — [arXiv:2608.26376](https://arxiv.org/abs/2608.26376)
- **iminuit documentation**: Minuit2 against NLopt and SciPy on one cost function with 1 to 100 parameters. Minuit2 is average, Powell and CG were most efficient. The page warns that robustness was not tested. **[page]** — [benchmark](https://scikit-hep.org/iminuit/benchmark.html)
- **CHEP 2023, Minuit2 and Fumili2**: a binned fit with 1000 bins and 7 parameters. The slides name "more trust-region based methods" in the generic minimizers as future work. The result figures could not be read reliably from the PDF. **[paper, partly]** — [slides](https://indico.cern.ch/event/1279438/contributions/5383385/attachments/2640182/4568768/Minuit2_CHEP2023.pdf)
- The IRIS-HEP white paper (September 2026) names alternatives or improvements to Minuit, and better Hessian computation, as priorities. **[paper]** — [arXiv:2609.19992](https://arxiv.org/abs/2609.19992)

**Development of Minuit2 and ports**
- ROOT `math/minuit2` had about 40 commits in 2026. Until autumn mostly by one developer (analytic Hessian with limits, single strategy flags, documentation of the strategies), in December mostly fixes by Christoph Deil — [commits](https://github.com/root-project/root/commits/master/math/minuit2)
- **minuit2-rs** (crate `minuit2` 0.8.1, 2026-12-27, LGPL-2.1-or-later, 378 commits in 2026). A pure Rust port, compared with ROOT 6.36.08 on 15 workloads, with equal numbers of calls on those listed. Python bindings for a part of the iminuit interface, built with maturin, not on PyPI. **[repo]** — [minuit2-rs](https://github.com/machine-made/minuit2-rs)
  - It adds `MnLeastSquares`, an LM search on the residuals, with MIGRAD if it does not converge. Its README says that MIGRAD with default settings misses 4 of 26 NIST fits, that iminuit 2.34.0 misses the **same four**, and that `MnLeastSquares` solves all 26. With limits it usually takes more calls than MIGRAD.
- **NativeMinuit.jl** (0.8.1, 2026-12-03, LGPL-2.1, 359 commits in 2026). Native Julia port of Minuit2 6.24. Adds automatic derivatives, threads, MCMC, bootstrap, search for deeper and for several minima. Own timing with strategy 0: 0.17 to 0.82 of the time of C++. **[repo]** — [NativeMinuit.jl](https://github.com/fkguo/NativeMinuit.jl)
- **JuMinuit**: I found no package of this name. The author of IMinuit.jl now develops NativeMinuit.jl.
- **Minuit2.jl** (0.5.1, 2026-06-12) wraps the C++ library and is not a port — [Minuit2.jl](https://github.com/JuliaHEP/Minuit2.jl)
- **pyminuit** and **pyminuit2** (December 2026, GPL-3.0): ports to pure Python, no releases — [pyminuit](https://github.com/rob-c/pyminuit). **minuit2.net** (0.7.4, 2026-12-23) wraps Minuit2 for .NET — [minuit2.net](https://github.com/bruker-biosensors/minuit2.net). An R package [rminuit2](https://github.com/alusiani/rminuit2) 0.2.1 (2026-03-08).

### Inferences
- The result of FastFit supports an idea for iminuit: let the user start MIGRAD with a covariance from an earlier, similar fit (toys, scans). This needs no new algorithm.
- The gain "ten times faster" is for cheap exact gradients, a good starting Hessian and EDM 1e-6. It does not carry over to numerical gradients without a test.
- minuit2-rs shows that LM on the residuals plus HESSE and MINOS is feasible and repairs the known NIST failures.

### Gaps
- Both 2026 status papers say that Optimistix supports "MIGRAD, SIMPLEX". In the Optimistix repository I found DFP and Nelder-Mead, but nothing with these names. Probably the papers mean those. Do not repeat the statement.
- I found no published comparison with MINUIT by Gammapy, 3ML, Sherpa, pyhf or zfit. This was a short search, not a full one.
- Code and licence of FastFit: no link found in the paper.
- I could not check when Minuit2 became the default in ROOT (a search result says 6.32).

## 4. Who has what MINUIT lacks?

### Takeaway
Every item on the list exists somewhere, but in different packages. **optimagic** comes closest to "a layer on top": it already wraps MIGRAD, and has multistart, scaling, error handling, histories, a benchmark tool and statistical inference. What nobody offers is the combination with profile-likelihood errors and warnings about their quality.

### Cited Findings

| Need | Good example | How |
|---|---|---|
| Automatic scaling | [Ceres](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst), [Basin LM](https://basin.rs/guide/solvers/nonlinear-least-squares/levenberg-marquardt/) | column norms of the Jacobian |
| | [Ipopt](https://www.coin-or.org/Ipopt/OPTIONS.html) | gradient at the start, on by default |
| | [DFO-LS](https://github.com/numericalalgorithmsgroup/dfols/blob/master/docs/userguide.rst) | bounds mapped to 0 … 1, optional |
| | [optimagic](https://github.com/optimagic-dev/optimagic/blob/main/docs/source/how_to/how_to_scaling.md) | start values or bounds, optional |
| Relative stopping rules | [Ceres](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_solving.rst) | change of cost divided by cost |
| | [Optimistix](https://github.com/patrick-kidger/optimistix/blob/main/optimistix/_misc.py) | `atol + rtol*value` in x and f |
| Convergence in words | [Optim.jl](https://github.com/JuliaNLSolvers/Optim.jl) | table: each measure, its limit, passed or not |
| | [optimagic](https://github.com/optimagic-dev/optimagic/blob/main/src/optimagic/optimization/convergence_report.py) | relative and absolute changes over one and five steps, for **any** wrapped optimizer |
| | [NLSQ](https://github.com/imewei/NLSQ/blob/main/nlsq/diagnostics/identifiability.py) | coded findings with recommendations |
| Reason for the end | [fides](https://github.com/fides-dev/fides/blob/main/fides/constants.py), [DFO-LS](https://github.com/numericalalgorithmsgroup/dfols/blob/master/docs/userguide.rst), [RALFit](https://github.com/ralna/RALFit/blob/master/libRALFit/doc/common/errors.rst) | named codes |
| Two levels of success | [Ipopt](https://www.coin-or.org/Ipopt/OPTIONS.html) | "optimal" and "acceptable" |
| Degenerate parameters, step | [Basin TRF](https://basin.rs/guide/solvers/nonlinear-least-squares/trust-region-reflective/) | SVD with rank cutoff, minimum-norm step |
| | [NonlinearSolve.jl](https://github.com/SciML/NonlinearSolve.jl/blob/master/docs/src/solvers/nonlinear_least_squares_solvers.md) | pivoted QR without forming JᵀJ |
| Degenerate parameters, errors | [Ceres](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/nnls_covariance.rst) | refuses, or pseudo-inverse on request |
| NaN and infinity | [optimagic](https://github.com/optimagic-dev/optimagic/blob/main/docs/source/explanation/error_handling.ipynb) | finite penalty that rises away from the start |
| | [Optim.jl](https://github.com/JuliaNLSolvers/Optim.jl/blob/master/NEWS.md) | line search backs off; NaN does not count as converged |
| | [fides](https://github.com/fides-dev/fides/blob/main/fides/constants.py), [Optimistix](https://github.com/patrick-kidger/optimistix/releases/tag/v0.1.0) | stop and report |
| Multistart | [NonlinearSolve.jl](https://github.com/SciML/NonlinearSolve.jl/blob/master/docs/src/solvers/bounded_solvers.md) | automatic, deterministic (Sobol), only if stuck |
| | [optimagic](https://github.com/optimagic-dev/optimagic/blob/main/docs/source/how_to/how_to_multistart.ipynb) | TikTak; stops when two runs agree |
| | [NLopt MLSL](https://nlopt.readthedocs.io/en/latest/NLopt_Algorithms/), [NLSQ](https://github.com/imewei/NLSQ), [pyPESTO](https://github.com/ICB-DCM/pyPESTO) | |
| Noisy functions | [DFO-LS](https://arxiv.org/abs/1804.00154), [Py-BOBYQA](https://github.com/numericalalgorithmsgroup/pybobyqa) | restarts when progress stalls |
| | [Basin](https://github.com/jolars/basin/blob/main/crates/basin/src/core/numdiff.rs) | user gives the precision of the function |
| | [Ceres](https://github.com/ceres-solver/ceres-solver/blob/master/docs/source/numerical_derivatives.rst) | Ridders' method with error estimate |
| Uncertainties beyond HESSE and MINOS | [pyPESTO](https://github.com/ICB-DCM/pyPESTO) 0.8.0 | profile likelihood, MCMC, multistart; BSD-3 |
| | [NativeMinuit.jl](https://github.com/fkguo/NativeMinuit.jl) | MCMC, bootstrap, several minima |

- **optimagic in detail [repo].** MIT, NumFOCUS affiliated, 326 stars. Wraps SciPy, NLopt, pygmo, Ipopt, fides, TAO, NAG (DFO-LS, Py-BOBYQA), nevergrad, and `iminuit_migrad` — [algorithms](https://github.com/optimagic-dev/optimagic/blob/main/docs/source/algorithms.md), [MIGRAD wrapper](https://github.com/optimagic-dev/optimagic/blob/main/src/optimagic/optimizers/iminuit_migrad.py)
  - Its MIGRAD wrapper exposes only the call limit and the number of restarts. Initial steps, tolerance, strategy and errordef cannot be set there. It passes optimagic's own derivative in place of Minuit's.
  - The next version refuses to start if the function is not finite at the start point, and names the entries — [changes](https://github.com/optimagic-dev/optimagic/blob/main/CHANGES.md)
  - Its documentation explains why a penalty is needed: a wrapper cannot change the solver, and many solvers fail on infinite values. It calls rejection of the step **inside the solver**, as in Ipopt, the cleanest solution — [error handling](https://github.com/optimagic-dev/optimagic/blob/main/docs/source/explanation/error_handling.ipynb)
  - Benchmark tool with the Moré-Wild and Cartis-Roberts problems, with data and performance profiles — [benchmarking](https://github.com/optimagic-dev/optimagic/blob/main/docs/source/how_to/how_to_benchmarking.ipynb)

### Inferences: does this solve the defects the readers met?

| Defect | What the newer packages do | Possible for Minuit2? |
|---|---|---|
| Fits get stuck | fallback to another method, then restart (NonlinearSolve.jl) | in a layer |
| Poor behaviour at limits | Coleman-Li scaling and reflection, no sine transformation (fides, TRF) | new minimizer, large |
| Dependence on units | column norms of the Jacobian; starting Hessian | for least squares easy, for a scalar function only through first steps and Hessian |
| Absolute stopping rules | relative change of the cost as a **second** test | yes, small. EDM relative to `errordef` has a statistical meaning and should stay |
| Noisy derivatives | precision given by the user; Ridders; methods without derivatives plus restart | the precision setting exists already in Minuit2 |
| Degenerate parameters | SVD or pivoted QR, and name the directions | yes, medium |
| Non-finite values | reject the step and shorten it | yes. Optim.jl and Ipopt show the way |

- **Room for a new layer?** A new general layer would repeat optimagic (Python) and Optimization.jl (Julia). There is room for a narrow one: *fitting with trustworthy errors*. It would pick LM or MIGRAD by the cost type, check the result, restart if needed, describe degenerate directions, and then call HESSE and MINOS. I found no package that does all of this.
- A cheaper step is to improve the optimagic wrapper (initial steps, tolerance, strategy, errordef), so that its users see MIGRAD at its best.

### Gaps
- I did not check kafe2, lsqfit or bumps for these features. All three are active or recent on PyPI: [kafe2](https://pypi.org/project/kafe2/) 2.11.0 (2025-10-23), [lsqfit](https://pypi.org/project/lsqfit/) 13.3.1 (2025-07-13), [bumps](https://pypi.org/project/bumps/) 1.1.0 (2026-12-17).
- The features were read in documentation and code, not tried out.

## 5. Published benchmarks on fitting problems

### Takeaway
There is no broad, neutral, recent comparison of these packages with MINUIT on fits with limits and without derivatives. The published ones are by package authors or on few problems. They agree on three points: implementations of the same algorithm differ a lot, stopping too early is a main cause of failure, and the step for the numerical derivative can decide the result.

### Cited Findings
- **fides** (Fröhlich and Sorger, PLOS Comput. Biol. 2022). 13 models of differential equations with real data. Compared: fides, `fmincon`, `lsqnonlin`, SciPy `least_squares` trf. All four implement the same method of Coleman and Li. **[page]** — [article](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1010322)
  - Only fides had successful runs on all 13. SciPy trf had none on 5 problems, but was better than fides with Gauss-Newton on 3.
  - The authors think that earlier problems with the MATLAB functions were probably caused by stopping too early.
  - Changing from Gauss-Newton to BFGS when progress stalls improved the performance 1.5 times on average (range 0.56 to 6.3).
  - Allowing only a single reflection at the bounds was worse on 4 problems.
- **DFO-LS** (Cartis et al., ACM TOMS 2019). Restarts at stagnation beat averaging and regression on noisy problems. On some medium problems it makes progress with fewer evaluations than one gradient needs. Comparison by the authors. **[paper, abstract and introduction]** — [arXiv:1804.00154](https://arxiv.org/abs/1804.00154)
- **RALFit** (Gould, Rees, Scott 2017). Against LM from GSL: GSL failed on 9 problems, the hybrid on 4, tensor-Newton on none. Tensor-Newton needs fewer evaluations but more time. It uses second derivatives of the residuals. Comparison by the authors. **[paper]** — [RAL-P-2017-010](https://numerical.rl.ac.uk/media/people/tyrone-rees/pdf/RAL-P-2017-010.pdf)
- **Optimistix** (2024). Against JAXopt and SciPy. Mean best run time for BFGS 0.84 ms, 16.4 ms and 250 ms. It is a comparison of **speed**, mostly of compiled code against Python overhead. It compiles about 3 times faster than JAXopt for BFGS (251 and 854 ms). Comparison by the authors. **[paper]** — [arXiv:2402.09983](https://arxiv.org/abs/2402.09983)
- **PRIMA**: profiles on CUTEst against Powell's own code only. **[repo]** — [PRIMA](https://github.com/libprima/prima#improvements)
- **NextEval** (November 2026, with the author of PRIMA). 92 problems with up to 5 variables, budget 50 n evaluations, also with noise and random NaN. Py-BOBYQA with noise handling and restarts scores 0.607 against COBYQA (0.5 is a tie), and 0.717 in the noisy case. NEWUOA with restarts 0.565. The topic of the paper is an LLM agent that selects methods. **[paper]** — [arXiv:2610.36553](https://arxiv.org/abs/2610.36553)
- **SciMLBenchmarks**: 79 cases for bounded least squares and roots, and 23 classic systems with NonlinearSolve.jl, MINPACK, NLsolve and KINSOL. I read the setup, not the results. **[repo]** — [bounded](https://github.com/SciML/SciMLBenchmarks.jl/blob/master/benchmarks/NonlinearProblem/bounded_solvers.jmd), [23 problems](https://github.com/SciML/SciMLBenchmarks.jl/blob/master/benchmarks/NonlinearProblem/nonlinear_solver_23_tests.jmd)
- **FitBenchmarking** (1.6.0, 2026-11-13, 167 commits in 2026, BSD-3). A tool with controllers for AOCL, bumps, Ceres, DFO, GALAHAD, GOFit, GSL, Horace, levmar, lmfit, Mantid, MATLAB, **Minuit**, NLopt, RALFit, SciPy, Theseus and more — [controllers](https://github.com/fitbenchmarking/fitbenchmarking/tree/master/fitbenchmarking/controllers). Published uses:
  - *STFC report, February 2026*: one neutron data set in three versions. LM (lmfit, bumps) and DFO-LS are equally accurate, DFO-LS is much slower. MINUIT simplex is slightly less accurate. MIGRAD is not in the list. **Changing the step of the Jacobian to 0.015 improved LM clearly.** Global methods were poor. **[paper]** — [STFC-TR-2026-004](https://epubs.stfc.ac.uk/manifestation/64345043/STFC-TR-2026-004.pdf)
  - *MuDirac, 2026*: 24 data sets with two parameters. SciPy's MINPACK least squares was best, and the authors then built in Ceres. **[paper]** — [arXiv:2605.00554](https://arxiv.org/abs/2605.00554)
- **Mantid**: 8 or 9 own minimizers on NIST, CUTEst and neutron problems. LM and trust region are most often best. Problems with undefined results are left out of the median, which favours methods that fail. **[page]** — [comparison](https://mantidproject.github.io/docs-nightly/concepts/FittingMinimizersComparisonDetailed.html)
- **Julia forum, October 2023**: Ipopt, JSO, NLLSsolver.jl and LeastSquaresOptim.jl. An informal comparison by one user on a few problems. Ipopt got stuck in a local minimum on the largest small, dense problem, the others did not. **[page]** — [thread](https://discourse.julialang.org/t/comparing-non-linear-least-squares-solvers/104752)
- FastFit and Rabbit: see section 3.

### Inferences
- FitBenchmarking is the practical base for a comparison: many controllers exist, MINUIT included. The readers' own run of 2 January 2027 (`notes/fitbenchmarking/README.md`, internal) already goes further than what is published.
- A fair comparison should follow the advice of NLopt: count function calls until a common target value is reached, including all calls for numerical derivatives. Basin, for example, does not count those.
- The fides result is the strongest argument to test a Coleman-Li trust region against MIGRAD at limits.
- A public, neutral benchmark with limits, without derivatives, and with a check of the **uncertainties** does not seem to exist. It would be a contribution of its own.

### Gaps
- The result tables of SciMLBenchmarks and the profiles of PRIMA were not evaluated.
- For fides I read a summary of the page, not the supplementary tables. The number of parameters of the models is missing.
- I found no benchmark that compares the quality of covariance matrices or intervals between packages.
