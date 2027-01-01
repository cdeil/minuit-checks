# lmfit and Sherpa: what MINUIT can learn

[lmfit](https://github.com/lmfit/lmfit-py) and [Sherpa](https://github.com/sherpa/sherpa) solve the same problems as iminuit: parameters with limits, errors, intervals. We read their code and ran the same fits through all three. [Feature table](https://christophdeil.com/minuit-checks/implementations/#related).

Code read: lmfit [`96bffeb`](https://github.com/lmfit/lmfit-py/tree/96bffeb1c207f171257f520cca6f90e9938b5cf4), Sherpa [`b98a9e3`](https://github.com/sherpa/sherpa/tree/b98a9e3e637d9ce9d1859b7d0dd8d6c4e2de3ef2). Run: lmfit 1.3.4, Sherpa 4.19.0, iminuit 2.34.0, SciPy 1.18.1, on macOS arm64 and Linux x86-64. The results agree, except for a few call counts.

## Result

- **MINOS is the best of the interval searches.** It was right or marked its failure in all seven problems, usually with the fewest calls. lmfit and Sherpa return wrong or missing intervals at limits, and neither says that a lower minimum is nearby.
- **For least squares their minimizers are better.** They need about a third of the calls of MIGRAD with HESSE and reach more of the NIST solutions. This supports offering [FUMILI](fumili.md).
- **Their results are easier to read.** They say in words how the fit ended and name the parameters at a limit. This is cheap to add to iminuit.

## Lessons

Sizes: S under 100 lines, M a few hundred. Nothing is built.

**iminuit**

| | Lesson | Evidence | Size |
|---|---|---|---|
| 1 | Name the parameters at a limit | lmfit and Sherpa do. `FMin` only says that there is one | S, **could be a pull request** |
| 2 | Give the reason in one sentence, as data on the result | Both have `message`. iminuit has ten booleans. The sentence has to come from the status, see the wrong texts below | S, **could be a pull request** after the [decision on status](iminuit-and-minuit2/README.md#ideas-for-iminuit-3) |
| 3 | Do not reward a prediction of 0 in a bin with events | 3 events, prediction 10⁻³⁰⁰: cost 4145. Prediction 0: cost 0.8. Sherpa uses 10⁻²⁵ in place of 0 and gets 346. This is the function behind `ExtendedBinnedNLL`; for `Template` see I107 in the [log](../contributions/README.md) | S, needs a decision |
| 4 | Show the steps of a fit | Sherpa: `fit(record_steps=True)`. Supports I122 in the log | S, built |
| 5 | Check errors against the NIST values | lmfit tests parameters **and** errors for all 27 problems. The values are in [nist.json](../fit-cases/nist.json) | S, tests only |
| 6 | Document how to fit a sum or ratio of parameters | lmfit: `expr="a + b"`, with the right error. In iminuit this is one line in the cost function plus error propagation | S, documentation |

**Minuit2**

| | Lesson | Evidence | Size |
|---|---|---|---|
| 1 | A better symmetric error near a limit | See [below](#errors-near-a-limit). The covariance alone is not the answer, because it is 0 at the limit | M, needs a design |
| 2 | Use the terms of the sum if there are any | NIST table below | FUMILI exists |
| 3 | Say why MINOS found no crossing | Sherpa's `conf` blames the limit for every failure. Minuit2 has separate flags for limit, call limit and new minimum, but none for "the level is never reached". Supports R38 in the log | S, built |

**Do not copy**

| | What they do | Why not |
|---|---|---|
| 1 | Sherpa starts again when the interval search finds a lower minimum | It only looks along the first, rough scan. In our example it stepped over the lower minimum without a word. The flag of MINOS is clearer, and the user decides |
| 2 | Sherpa refuses errors if χ² per degree of freedom is above 3 | Useful as a hint, but the limit is arbitrary |
| 3 | lmfit scales the covariance by χ² per degree of freedom by default | Wrong if the errors of the data are known. A common trap |
| 4 | Contours on a grid | 19 to 21 calls per point, against 38 to 65 for `mncontour`, but the line has to be interpolated from 100 points |
| 5 | Formulas and links between parameters as part of the minimizer | Belongs to the model. lmfit needs an expression interpreter and a package for error propagation |
| 6 | A list of many minimizers | `Minuit.scipy` has the local ones |

## Intervals

One parameter, χ² + 1. "True" is the first crossing on each side, solved with tight tolerances. Calls are all calls of the function in the interval search, without the fit. Script: [intervals.py](lmfit-sherpa/intervals.py).

| Calls | MINOS | lmfit `conf_interval` | Sherpa `conf` | Sherpa `proj` |
|---|---:|---:|---:|---:|
| Straight line, 2 parameters | 12 | 140 | 41 | 102 |
| Peak on a slope, 5 parameters | 52 | 387 | 168 | 448 |
| Width of a small peak, 5 parameters | 224 | 470 | 266 | 349 |
| Signal at its limit of 0 | 16 | error | 257 | 78 |
| A lower minimum nearby | 48 | 102 | 129 | 106 |
| Level never reached | 438 | 2,531 | 169 | 156 |
| No events observed (linear profile) | 16 | 1,614 | 52 | 39 |

| Result | True | MINOS | lmfit | Sherpa `conf` | Sherpa `proj` |
|---|---|---|---|---|---|
| Straight line | ±0.279 | same | same | same | same |
| Peak on a slope | −0.450 +0.451 | −0.449 +0.452 | same | −0.451 +0.451 | same |
| Width of a small peak | −0.185 +0.299 | same | same | same | same |
| Signal at its limit | limit, +0.065 | flag, +0.065 | **raises** | none, **+0.094** | none, **+0.126** |
| A lower minimum nearby | −2.39 +0.54 | flag "new minimum", +0.54 | **−inf**, +0.54 | −2.39 +0.54, no message | the same |
| Level never reached | none | both sides invalid | −inf, +inf | none | none |
| No events observed | limit, +0.501 | flag, +0.500 | **−inf, +inf** | none, +0.501 | none, +0.501 |

How they search:

- **MINOS** moves along the covariance and fits a parabola. The covariance also gives the start values of the other parameters, which saves calls.
- **lmfit** walks in steps of one error until the level is passed, then finds the root. If the error is larger than the value, the step is 20 % of the value, or 0.001. After 200 steps it gives up and returns infinity ([code](https://github.com/lmfit/lmfit-py/blob/96bffeb1c207f171257f520cca6f90e9938b5cf4/lmfit/confidence.py#L322)). That is the failure in the last row. By default the level comes from an F test and not from χ² + 1. It always uses `leastsq`, whatever method made the fit.
- **Sherpa `conf`** uses a secant, then parabolas, then a root search, and accepts ±0.01 in χ². `proj` is older, halves the interval and is slower. Both run one process for each parameter by default. A failed side is `None`, with the message "hard minimum hit", also if no limit was hit. The flag is always "success", and a comment in the code says so ([code](https://github.com/sherpa/sherpa/blob/b98a9e3e637d9ce9d1859b7d0dd8d6c4e2de3ef2/sherpa/estmethods/__init__.py#L1401)).
- **The wrong upper limits of Sherpa** come from the fit before. At a limit `levmar` cuts its steps and stopped 1.0 in χ² above the minimum. With `neldermead` the result is right, for 784 calls.

**Contours.** Peak with 5 parameters: `mncontour` needs 1,372 calls for 20 points and 3,856 for 100. A grid of 10 × 10 fits needs 1,856 in lmfit and 2,104 in Sherpa. If a grid point is below the minimum, lmfit measures from there without a message.

## Limits

| | Minuit2 | lmfit | Sherpa |
|---|---|---|---|
| Method | sine, square root | the same formulas | cuts the step (`levmar`), reflects or returns a huge number (`neldermead`) |
| Start exactly at a limit, minimum elsewhere | found | found by `leastsq`, `nelder`, `powell`. **Stays at the start and reports success:** `lbfgsb`, `bfgs`, `cg`, `least_squares` (the last one in SciPy itself) | found |
| 1.5 with limits (0, 10⁹) | 953.67 before [#24707](https://github.com/root-project/root/pull/24707) | off by 10⁻⁸ | exact |
| Minimum at a limit | `errors` is useful, the covariance is 0, and a flag | no errors, "at boundary" in the report | error as without the limit, and a warning with the name |
| Two kinds of limits | no | no | yes: soft ones for the fit, hard ones for the intervals |

lmfit does not protect a value at a limit. Minuit2 moves it a little, so that the gradient is not 0.

### Errors near a limit

Limits (0, 100), the exact error is 1, and the best value is close to 0:

| Best value | iminuit `errors` | iminuit covariance | lmfit | Sherpa |
|---|---:|---:|---:|---:|
| 1 | 1.00 | 1.00 | 1.00 | 1.00 |
| 0.1 | 2.37 | 0.99 | 1.00 | 1.00 |
| 0.01 | **12.5** | 0.92 | 1.00 | 1.00 |
| 0.0001 | **16.2** | 0.82 | 1.00 | 1.00 |
| signal at its limit (true +0.065) | 0.065 | **0.00001** | none | 0.42 |

`errors` converts a step of one error back from the internal variable, in both directions. Near a limit this step goes around the sine. lmfit gets it right because it computes only first derivatives of the residuals, which are well behaved here. So each of the two numbers of Minuit2 is useful where the other one is not.

## Minimizers

27 NIST regressions from both starts, each package with its defaults. Right means that the fit reports success and is within 0.01 of the certified χ². Script: [nist_fits.py](lmfit-sherpa/nist_fits.py).

| 54 fits | Right | Success, but wrong | Failure reported | Median calls |
|---|---:|---:|---:|---:|
| iminuit `migrad` and `hesse` | 39 | 4 | 11 | 182 |
| lmfit `leastsq`, default | 51 | 3 | 0 | 52 |
| lmfit `least_squares` | 54 | 0 | 0 | 56 |
| lmfit `nelder` | 41 | 10 | 3 | 283 |
| Sherpa `levmar`, default | 46 | 8 | 0 | 42 |
| Sherpa `neldermead` | 36 | 18 | 0 | 618 |

MIGRAD sees only the sum, the others see every residual. But if a fit fails, MIGRAD says so more often.

| | iminuit | lmfit | Sherpa |
|---|---|---|---|
| Derivative step | adapted to each parameter and to the second derivative | 10⁻⁵ of the value, in the internal variable | 3.5·10⁻⁴ of the value. 3.5·10⁻⁴ if the value is 0, whatever the unit |
| Tolerance | distance to the minimum (EDM) | relative change, 1.5·10⁻⁸ | relative change, 1.2·10⁻⁷ |
| Call limit for 5 parameters | 200 + 100 n + 5 n² = 825 per attempt | 2,000 (n + 1) = 12,000 | 256 n = 1,280 (`levmar`; its documentation says 1,024 n) |
| Counted calls | all | all but 1 to 3 | all but 3 or 4 |
| NaN | the fit goes on and can fail (R32 in the log), or raises with `throw_nan` | raises by default. "omit" fails if the number of values changes | no check in `levmar`, worked in our example |

## Status

| | iminuit | lmfit | Sherpa |
|---|---|---|---|
| Distance to the minimum, and why a fit is not valid | **yes** | no | no |
| Quality of the covariance | **yes** | `errorbars`: yes or no | no |
| Text | no | `message` | `message` |
| Which parameter is at a limit | no | in the report, if the errors are missing | in the report |
| Statistic at the start, all steps | no | callback, can stop the fit | `istatval`, `record_steps` |
| AIC and BIC, probability of χ² | no | AIC, BIC | probability |

**The texts can be wrong.** With a limit of 20 calls Sherpa's `levmar` reports "successful termination", although χ² is 1,509 in place of 37. The reason is `info >= 1 or info <= 4`, which is always true ([code](https://github.com/sherpa/sherpa/blob/b98a9e3e637d9ce9d1859b7d0dd8d6c4e2de3ef2/sherpa/optmethods/optfcts.py#L1426)). lmfit says "Tolerance seems to be too small" for the same case, next to a correct `aborted`. So a text should be made from the status, not next to it.

## Cost functions

| | iminuit | Sherpa |
|---|---|---|
| Prediction of 0 or less in a bin with events | logarithm is 0, so the bin counts little | 10⁻²⁵ in place of the prediction, or an error if this is switched off |
| Sum | pairwise (NumPy) | Kahan |
| One bin with 10¹² or 10¹⁶ events, prediction 10⁻⁵ off (right: 100, 10⁶) | 99.996, 1,000,096 | 99.9992, 999,994 |
| χ² with an error of 0 | the user has to mask it | refused, or the error is ignored, depending on the statistic |
| χ² with the variance from the model | no | `chi2modvar`, never below 1 |
| Background measured separately | no | `wstat` |

Both lose digits for very many events, because they subtract large numbers ([#1389](https://github.com/scikit-hep/iminuit/pull/1389) is about this). Sherpa can use `levmar` for counts, too: it takes the square root of the contribution of each bin as residual.

## Tests worth reusing

lmfit: the NIST errors. Sherpa: [about 60 standard functions](https://github.com/sherpa/sherpa/blob/b98a9e3e637d9ce9d1859b7d0dd8d6c4e2de3ef2/sherpa/optmethods/tests/test_opt_original.py) with their minima, from the Moré, Garbow and Hillstrom collection and from global optimization. Most of the first group is in our [fit cases](../fit-cases/README.md) already. Sherpa is GPL: take the problems from the papers, not its code.

## Run it

[behavior.py](lmfit-sherpa/behavior.py) has the numbers outside of the two main tables. Sherpa is built from source and needs FFTW and a C++ compiler.

```sh
cd notes/lmfit-sherpa
pip install lmfit==1.3.4 sherpa==4.19.0 iminuit==2.34.0 scipy==1.18.1 matplotlib
python intervals.py
python behavior.py
python nist_fits.py ../../fit-cases
```
