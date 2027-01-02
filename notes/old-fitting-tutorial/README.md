# A fitting tutorial from 2012, checked again

[pyfit](https://github.com/cdeil/pyfit) is an unfinished survey of Python fitting packages from 2012 and 2013, with MINUIT, SciPy, lmfit and Sherpa. We read it again on 2 January 2027. One fit and two open questions are worth keeping. The rest is package lists and empty tables.

## One real fit: errors that differ by 10 %

A power law fitted to the 25 published flux points of the gamma-ray source HESS J1745-290. The two parameters differ by 12 orders of magnitude: a norm of 2 · 10⁻¹² and an index of 2.6. The tutorial noted that "the scipy_curve_fit and lm_fit results are very inaccurate", because their error of the index was 10 % larger than that of MINUIT and Sherpa.

They are not inaccurate. [hess_spectrum.py](hess_spectrum.py) runs the fit with SciPy 1.18.1, lmfit 1.3.4 and iminuit 2.34.0 and computes both kinds of error from analytic derivatives:

| Error of the index | 2012 | Today | Analytic |
|---|---:|---:|---:|
| SciPy `curve_fit`, lmfit | 0.132 | 0.132 | 0.132, from the Gauss-Newton matrix |
| MINUIT with HESSE, Sherpa | 0.120 | 0.120 | 0.120, from all second derivatives |
| MINOS | | −0.118 +0.130 | |

- **SciPy and lmfit invert the Gauss-Newton matrix, MINUIT the matrix of all second derivatives.** The two differ by the curvature of the model times the residuals. Each package returns its own kind to three digits, today as in 2012.
- **The difference was large because of a mistake in the script.** It took the centre of each error bar as the error, so every point had an error of about 100 %.
- **With the right errors**, half the width of the bar, χ² is 57.1 for 23 degrees of freedom and the index is 2.317. Its error is 0.0221 from the Gauss-Newton matrix and 0.0205 from all second derivatives. MINOS gives −0.0202 +0.0208. So here HESSE agrees with MINOS, and the Gauss-Newton error is 8 % too large.
- **`Minuit.fumili()`** of [iminuit #1416](https://github.com/scikit-hep/iminuit/pull/1416) is a Gauss-Newton method, but it reports 0.0205, because HESSE runs at the end. It needs 39 calls, MIGRAD 47.
- **The scale of the parameters is no problem today.** All three packages reach the minimum with their default settings. The script of 2012 set `xtol=1e-15` for `curve_fit`.

## Two questions of the tutorial, answered since

| Question in 2012 | Answer |
|---|---|
| Why does `curve_fit` scale the covariance matrix by χ²/ndf, and MINUIT does not? | `curve_fit` got the option `absolute_sigma` in 2013 ([scipy #448](https://github.com/scipy/scipy/pull/448), [#3098](https://github.com/scipy/scipy/pull/3098)). lmfit has `scale_covar`. iminuit never scales. Explained for users in [iminuit #1423](https://github.com/scikit-hep/iminuit/pull/1423) |
| "What are actually the stopping conditions" of the packages? | MINPACK, behind SciPy and lmfit, stops on relative changes, so the result does not depend on the units. MIGRAD stops at an absolute distance in units of `errordef`. This is the largest cause of missed fits in [FitBenchmarking](../fitbenchmarking/README.md#the-setup-of-minuit) |

## Not taken over

The NIST problem BoxBOD is in our [NIST fits](../../fit-cases/README.md). The samples of crystal-ball and Gaussian distributions are generated and can be made again. The lists of packages are out of date.

Data: F. Aharonian et al. (H.E.S.S. Collaboration), Astron. Astrophys. 503, 817 (2009), without the upper limits.
