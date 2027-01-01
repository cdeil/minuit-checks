# What iminuit could learn from least-squares fitters

Ideas only, nothing is built. FUMILI is left out because it exists already. Numbers are from the [comparison](README.md). Sizes: S under 100 lines, M a few hundred.

| | Idea | Size | How often it helps |
|---|---|---|---|
| 1 | Right errors for robust losses | M | Every fit with `loss="soft_l1"` |
| 2 | Respect a small first step of the user | S to M, in Minuit2 | Rare, but the result is wrong and valid |
| 3 | Covariance from the Jacobian, next to HESSE | M | Every χ² fit, as a cross-check |
| 4 | Guide: when to use `curve_fit` and when MIGRAD | S, documentation | Every new user |
| 5 | One sentence on errors when those of the data are unknown | S, documentation | Fits without known errors |
| 6 | A hint if the parameters are not determined | S | Fits with too many parameters |
| 7 | Test properties, not only results | S, tests | Every change of the minimizer |

**1. Robust losses.** iminuit reports errors that are 1.3 times too large without outliers and 1.15 times with 10 % outliers. The sandwich formula gives 1.02 and 1.03. It needs the derivative of the model for each point: from the model gradient, or n extra pairs of calls. The notebook warns already, so this is an improvement, not a bug fix. No other package in this comparison has it.

**2. The first step.** A peak of width 1.2 at 1e8 gives a valid fit with χ² 37,557 in place of 112. The step is at least 5e-7 of the value, even if the user gave a smaller one. A first idea is to respect the step of the user down to the rounding of the value, which is 1e-8 here. It needs tests with noisy functions.

**3. Covariance from the Jacobian.** After the same MIGRAD fits, errors from the Jacobian agree with NIST within 1 % in 40 of 40 cases, HESSE in 16. HESSE is not wrong: it includes the curvature of the model. But the difference shows how far the fit is from linear, and the Jacobian always gives a positive matrix. It is also right close to a limit, where `errors` is not (see the [earlier study](../../lmfit-sherpa.md#errors-near-a-limit)). Not tested: which of the two covers better for few points.

**4. A guide.** The table "Which one for a fit of data?" can go into the documentation. `Minuit.scipy` has the scalar methods of SciPy but not its least-squares ones, and a user cannot see that `curve_fit` is the faster tool for a simple χ².

**5. Unknown errors of the data.** `curve_fit` and lmfit scale the covariance by default, which is a trap if the errors are known. iminuit does the right thing, but a user without errors has to know that the covariance must be multiplied by `fmin.reduced_chi2`.

**6. Too many parameters.** For `(a + b) * x`, MIGRAD says valid and accurate, with errors of 7 for `a` and `b`. The sum is known to 0.004. The only sign is the correlation of −0.9999992. The [global correlation](https://github.com/scikit-hep/iminuit/pull/1414) shows it. A hint in the printed result would be the next step.

**7. Properties.** Random problems with a known answer found the error of `dogbox` within a minute, after eleven years of normal tests. The same idea for MIGRAD with limits: random parabolas in a box, where the minimum is known. Does a valid fit always end there? And does the path stay the same if a parameter changes its unit?

**Do not copy**

- Stopping rules on the size of the steps or of the gradient. The distance to the minimum (EDM) does not depend on units. It is why MIGRAD had no trouble with small data, small parameters and the offset of 1e8.
- A fixed derivative step. Adapting it is better, apart from idea 2.
- A pseudo-inverse without a warning. An undetermined parameter gets the error 0.
