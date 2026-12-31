# MINOS for functions in single precision

If a function is computed in float32, or is large compared with the changes that matter, tell iminuit with `m.precision = 1e-7` or similar. MIGRAD then takes larger steps. This page says what happens to MINOS and contours, and what helps.

## What to do

**Keep the numbers small before you add them up.** Form the difference for each observation and sum afterwards. For a Poisson likelihood this is the deviance per bin, for a Gaussian the sum around the sample mean. With this change and the unmodified Minuit2, all 18,000 MINOS intervals and all 6,000 contours of the test below work. Subtracting a constant from the finished sum does not help: the digits are already lost.

## The problem

Since [ROOT #24774](https://github.com/root-project/root/pull/24774) Minuit2 keeps the precision after a fit. That is right, but MINOS now uses it too. Its fits at fixed values of a parameter then take steps that are too large, and stop early. iminuit 2.34.0 has the older Minuit2 and is not affected. A [test](https://github.com/scikit-hep/iminuit/pull/1388) in iminuit will show the problem when Minuit2 is updated.

2,000 data sets each for a Gaussian, an exponential and a Poisson likelihood, in float32 with `precision = 1e-7`. Complete MINOS intervals of at most 18,000:

| Method | macOS arm64 | Linux x86-64 |
|---|---:|---:|
| Before #24774 | 17,637 | 17,585 |
| ROOT now | 9,905 | 9,915 |
| Repeat a failed fit, with a check of the curvature | 17,956 | 17,951 |
| Follow the minimum in small steps | 17,978 | 17,992 |
| Refine the center first, then follow | 17,992 | 17,996 |
| **ROOT now, with the better formula for the likelihood** | **18,000** | **18,000** |

## Why no repair of MINOS was filed

Every repair that finds the missing intervals also accepts a wrong one somewhere:

- With a second minimum in another parameter, the repeated fit returns ±1 for an exact ±2.
- Following the minimum gives good end points. But the center of the fit is shifted too, so about 180 of the new errors are off by more than 3 %.
- Refining the center costs twice the calls and misses a narrow dip in a smooth function of two parameters.
- 113 contours became complete and enclosed the wrong region.

There is also a limit that no program can beat. [Two smooth functions with one minimum each](https://christophdeil.com/minuit-checks/fit-cases/rounding.html) give the same float32 value for every input, but their exact MINOS errors differ by several percent. [Run it](../checks/rounding/).

A repair that is worth another look is a smaller step for the gradient. It is part of [derivative-steps-large-fcn](../contributions/root-queue.md#derivative-steps-large-fcn). We have not measured what it does to the table above.

[All experiments, programs and tables](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/profile-precision) in the Git history.
