# What the errors of a fit mean, and when they are wrong

Evidence for [#1401](https://github.com/scikit-hep/iminuit/pull/1401) and [#1403](https://github.com/scikit-hep/iminuit/pull/1403).

**Wrong errors that are flagged accurate.** The flag says that the matrix changed little in the last steps. With many parameters MIGRAD often converges before it knows the whole matrix. 652 fits with 2 to 100 parameters, strategy 1:

| Rule | Flagged accurate | Of these, an error off by more than 10 % | Calls |
|---|---:|---:|---:|
| Minuit2 now | 599 | 65 | 802,065 |
| HESSE if there were fewer steps than parameters | 599 | 4 | 1,049,895 |
| Always HESSE | 599 | 2 | 1,063,346 |

So call `hesse()` after `migrad()` if you have many parameters.

**Other findings**

| What you see | Why |
|---|---|
| `errors` and `covariance` disagree near a limit (0.59 and 0.50) | `errors` averages two steps to the sides, `covariance` uses the slope at the minimum |
| A failed MINOS side shows a number | It is the HESSE error. Look at the flag |
| `valid` and `covariance` stay after you change a value | They describe the last fit |
| All errors are 0 after a failed HESSE | Minuit2 stores nothing. [Decision open](../../../contributions/iminuit-prepared.md#nan-error-without-covariance) |
| A second `migrad()` calls wrong errors accurate | [Prepared for ROOT](../../../contributions/root-queue.md#covariance-accuracy) |
| MIGRAD keeps calling the function with NaN | [Prepared for ROOT](../../../contributions/root-queue.md#migrad-nan-guard) |

[A check with two calls](../../../notes/experiments.md#checking-a-fit-with-two-calls) finds many wrong fits.

Moved in the clean-up of 31 December 2026. [The full page, patches and programs](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/jan02-leads) are in the Git history. All changes: [contribution log](../../../contributions/README.md).
