# `Minuit.scipy` without free parameters

`Minuit.migrad` and `Minuit.simplex` accept a fit in which all parameters are fixed: they evaluate the function once and return the start point. `Minuit.scipy` passes the empty problem on to SciPy.

[all_fixed.py](all_fixed.py) runs F = (x − 1)² + (y − 2)² from (3, 4) with both parameters fixed, each method in its own process. The right function value is 8. iminuit `ab2994c5`, SciPy 1.18.1, macOS arm64 and Linux x86-64.

| Method | Reference | With the [patch](scipy-no-free-parameters.patch) |
|---|---|---|
| default, Nelder-Mead, CG, BFGS, COBYLA | `ValueError: zero-size array to reduction operation maximum which has no identity` | valid, 8 |
| Newton-CG | `ValueError: array has incorrect number of dimensions: 0; expected 1` | valid, 8 |
| TNC | `ValueError: not enough values to unpack (expected 2, got 0)` | valid, 8 |
| COBYQA | ``ValueError: `lb` and `ub` must be non-empty.`` | valid, 8 |
| trust-constr | error from the BLAS wrapper | valid, 8 |
| trust-exact | `ValueError: zero-size array to reduction operation minimum which has no identity` | valid, 8 |
| trust-krylov | `ZeroDivisionError` | valid, 8 |
| **L-BFGS-B** | **valid, function value 0** | valid, 8 |
| **SLSQP** | **macOS: Python terminates** with `On entry to DORMR2, parameter number 10 had an illegal value`. Linux: valid, 8, with four such messages | valid, 8 |
| Powell, dogleg, trust-ncg | valid, 8 | valid, 8 |

L-BFGS-B is the default method if a parameter has limits.

The patch evaluates the function once and skips SciPy and HESSE if there is no free parameter. The whole test suite passes (1,054 tests, 8 of them new), and the new test fails on the reference for every method it tries. It merges with the [call counts of `Minuit.scipy`](../../audit-2027-01-02/calls/), and the tests of both pass together.
