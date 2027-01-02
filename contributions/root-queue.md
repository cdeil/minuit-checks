# ROOT changes that wait for a slot

ROOT allows ten open pull requests per contributor, and ten are open. These changes follow in this order. Each is one [patch](patches/) against [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6). They merge without conflicts with each other and with the ten that are open.

| Order | Change | Commits | After |
|---|---|---:|---|
| 1 | [derivative-steps-large-fcn](#derivative-steps-large-fcn), filed as [#24898](https://github.com/root-project/root/pull/24898) | 1 | |
| 2 | [covariance-accuracy](#covariance-accuracy) | 2 | 1 |
| 3 | [negative-seed-edm](#negative-seed-edm) | 1 | [#24877](https://github.com/root-project/root/pull/24877) |
| 4 | [migrad-nan-guard](#migrad-nan-guard) | 1 | |
| 5 | [minos-linear-profile](#minos-linear-profile) | 1 | |
| 6 | [hesse-own-budget](#hesse-own-budget) | 1 | better after 1 |
| 7 | [call-counts-limits](#call-counts-limits) | 5 | better after 6 |
| 8 | [roofit-fit-status](#roofit-fit-status) | 3 | |
| 9 | [message-output](#message-output) | 3 | |
| 10 | [search-status](#search-status) | 4 | |

With few free slots, file 4 next.

These came later and are not in the numbers below. They passed the standalone tests on both systems. **The ROOT and RooFit tests were run only for `fumili-degenerate-parameters` and for the last two,** on Linux: all 725 have the same result as the reference. Each new test fails on the reference, or does not compile there.

| Change | How often it matters |
|---|---|
| [fumili-limit-curvature](#fumili-limit-curvature) | everyday for users of FUMILI. Needed before iminuit can offer it |
| [fumili-nan-step](#fumili-nan-step) | rare |
| [fumili-degenerate-parameters](#fumili-degenerate-parameters) | models with redundant parameters, as a scale and a contrast in small-angle scattering. Before iminuit offers FUMILI |
| [migrad-refused-seed](#migrad-refused-seed) | a start where the function curves downwards and the start step is tiny, for example next to a single limit. ROOT's own tests expect the error message for a plain Gaussian fit with an offset |
| [simplex-nan-guard](#simplex-nan-guard) | common for direct users of SIMPLEX with an undefined region. In iminuit only after a failed MIGRAD |
| [fumili-stop](#fumili-stop) | fits with a large cost and numerical derivatives, with or without degenerate parameters |
| [fumili-scaled-region](#fumili-scaled-region) | only with a special option |
| [strategy-storage-level](#strategy-storage-level) | rare, hundreds of parameters |
| [minos-user-strategy](#minos-user-strategy) | rare, strategy 2 |
| [timing-messages](#timing-messages) | rare in C++. In Python, Ctrl-C at print level 2. Before `message-output` |
| [message-handler](#message-handler) | on top of `timing-messages`, optional |


## Tests of all of them together

The ten changes of the first table, with the ten open pull requests, on macOS arm64 and Linux x86-64. No test of ROOT with RooFit changes its outcome: 720 of 721 pass on macOS and 724 of 725 on Linux, with and without the changes (`testHistFactory` fails on the reference too). The new tests bring the standalone unit tests from 30 to 65. They pass in Release and with assertions and AddressSanitizer.

[252,000 generated fits](../validation/README.md), macOS / Linux:

| | Reference | All together |
|---|---:|---:|
| Valid minima | 249,614 / 249,639 | 251,932 / 251,908 |
| HESSE errors called accurate but off by more than 10 % | 19,842 / 20,003 | 1,771 / 1,772 |
| The same, off by a factor of 2 | 9,860 / 9,920 | 3 / 1 |
| Valid MINOS sides, of 504,000 | 487,537 / 487,623 | 503,371 / 503,320 |
| Complete contours | 238,117 / 238,253 | 249,404 / 249,402 |

Price: 35 / 62 minima are no longer valid. An [independent check](../validation/profile_levels.py) of fits that are valid in both builds finds 67 / 81 lost MINOS sides and 170 / 208 lost contours. None of the new sides is wrong, 26 / 24 of the new contours are.

## derivative-steps-large-fcn

Filed as [#24898](https://github.com/root-project/root/pull/24898).

**A large constant in the function gives wrong errors that look valid.** A likelihood of two counts plus 10¹⁰ has a HESSE error of 9 · 10⁻⁹. The exact one is 0.2. [Example](examples-errors.cxx).

HESSE chooses its step so that the function changes by a fixed fraction of its value. For a value of 10¹⁰ this is 2.4 million error definitions, far outside the parabola. The patch limits the change to 0.5 error definitions.

| 108,000 fits with a constant of up to 10¹², macOS | Reference | With the patch |
|---|---:|---:|
| Valid minima | 105,754 | 107,988 |
| Error off by a factor of 2 after HESSE | 7,931 | 0 |
| Valid MINOS sides | 203,123 | 215,782 |

Without a large constant almost nothing changes in the result. Exact parabolas with noise above 10⁻² error definitions get worse, because the huge steps averaged the noise away.

**Decision:** is 0.5 a good fixed limit? 0.3 to 1 lose nothing for noise up to 10⁻⁴.

## covariance-accuracy

**A second fit calls the errors of the first one accurate.** For x² + y² + 1.8xy at strategy 0, the error is 0.874 and flagged accurate after a second `migrad()`. The exact one is 2.294. The seed trusts any covariance it gets. With the patch it trusts only one from HESSE or from the user. A covariance that was made positive definite by a shift is no longer called accurate either.

Of 516 second fits at strategy 0, 28 had wrong errors flagged accurate before and 1 of 2 flagged ones after. After a first fit at strategy 0, a second fit at strategy 1 needs up to 1.7 times the calls.

## negative-seed-edm

**A fit that never started is a valid minimum.** 5 − x² from 1 is valid at x = 3.57 with an EDM of −7.7. x² + y² with a start covariance that is not positive definite returns its start point. With the patch the first is invalid and the second ends at (0, 0). [Example](examples-queue.cxx). The patch applies on top of #24877.

## migrad-nan-guard

**MIGRAD cannot step back from a point where the function is NaN or infinite.** It goes on with NaN as parameters. x − 5 log(x) from 100 always fails, because the first step goes to a negative x. Many people return infinity where a model is not defined. Such a fit often recovers with more calls, 548 in place of 159 in this [example](../notes/fitbenchmarking/inf_cost.py). It is lost if the model raises an error for NaN: all three Poisson fits of [FitBenchmarking](../notes/fitbenchmarking/README.md#minuit).

Two places make the NaN. The line search evaluates the full step first and interpolates with the result, also if it is NaN, or infinity minus infinity. And the numerical gradient uses a point outside of the domain, so the second derivative and the next step are not finite. With the patch the line search shortens the step until the function is defined. The gradient measures again with a tenth of the step. A start on the edge uses the difference to the side where the function is defined. A start outside gives an invalid fit with its own message. NaN, infinity and minus infinity now give the same fits, and **no fit below is called with NaN parameters**.

2,800 fits of seven models with an edge: Poisson peaks, a decay, a line, square root, logarithm and a fraction. macOS; Linux agrees within one fit. [Program](migrad-nan-guard/edges.cxx).

| Strategy | Right before, function returns infinity | Returns NaN | After, both | Lost, infinity | Lost, NaN | Calls with NaN parameters before, infinity | After |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 2,236 | 1,050 | 2,535 | 48 | 0 | 100,644 | 0 |
| 1 | 2,394 | 1,327 | 2,665 | 25 | 3 | 99,032 | 0 |
| 2 | 2,461 | 994 | 2,568 | 58 | 0 | 77,488 | 0 |

Valid at a wrong point at strategy 0 / 1 / 2: 42 / 8 / 9 before with infinity, 53 / 9 / 7 after. At strategy 1 all of them are other minima.

The three Poisson fits of FitBenchmarking, run again in the tool with iminuit built on the patched Minuit2. Before, the model stopped each of them with an error for a NaN parameter.

| Fit | Best cost of any method in the study | MIGRAD with the patch | Calls |
|---|---:|---:|---:|
| Muon counts | 503.408 | 503.408, valid | 380 |
| Simulated, 4 parameters | 163.394 | 163.395, valid | 262 |
| Simulated, 6 parameters | 315.011 | 315.003, not converged | 1,988 |

This is with all digits of the parameters. As the tool rounds them, the first two work, and the third is still stopped by a NaN parameter at call 329. That NaN comes from SIMPLEX, which iminuit runs after a failed MIGRAD. With [simplex-nan-guard](#simplex-nan-guard) it is gone, and the fit stops at call 938 instead: the tool returns the largest finite number, 1.8e308, as a penalty, and neither guard treats that as undefined.

11,967 artificial fits: walls next to the minimum, holes, and random undefined points.

| Strategy | Right before, infinity | NaN | After, both | Lost, infinity | Lost, NaN | Valid but wrong before, infinity | NaN | After |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 8,281 | 2,465 | 8,221 | 287 | 1 | 1,269 | 659 | 1,228 |
| 1 | 9,008 | 4,095 | 9,397 | 277 | 197 | 246 | 3 | 13 |
| 2 | 9,410 | 4,112 | 9,751 | 156 | 126 | 29 | 4 | 11 |

**The tests of ROOT with RooFit do not change:** 724 of 725 pass on Linux with and without the patch (`testHistFactory` fails on the reference too). **2,400 ordinary fits are the same in every bit** at strategies 0 and 1. At strategy 2 one of three fits whose function overflows by itself is lost. A fit with an edge takes 76 in place of 95 microseconds, an ordinary fit the same time.

**In Minuit2 or in the wrapper?** A wrapper could pass infinity instead of NaN. That is the column "before, infinity": at strategy 1 it finds 9,008 minima with 6.65 million calls and calls 246 wrong points valid. The patch finds 9,397 with 4.89 million calls and 13 wrong ones. So Minuit2 is the right place.

- Very large finite values such as 1e308 still overflow in the gradient. The [additions](#two-additions-huge-values-and-a-gap-in-the-domain) below cover them. MINOS and contours were not checked; SIMPLEX has its own [patch](#simplex-nan-guard).
- **One test of [call-counts-limits](#call-counts-limits) fails with this patch.** It provokes an invalid covariance with a gradient of NaN at the start and expects more than one call. Those calls had NaN parameters and are gone, so of the 66 tests of all changes together 65 pass. A replacement was tried and is not right yet: with a gradient that is NaN only near the minimum, at strategy 1, the function is called 3 times and Minuit2 reports 1. All changes together report 3, but `call-counts-limits` alone still reports 1, so another open change repairs that path. The test still needs a case of its own. At strategy 2 with a Hessian of the user the same function runs forever, on the reference and with this patch: more than 100,000 gradient calls. The open [#24888](https://github.com/root-project/root/pull/24888) ends that loop after 396 calls.
- The numbers of all changes together, above, were made with the first version of this patch, which only covered NaN in the line search. The final patch alone changes none of 216,000 generated fits without NaN or infinity (Linux).

**Decision:** accept the lost fits? On the artificial set at strategy 0, fits that return infinity lose 60 right minima in all, and of those that return NaN 571 more end valid at a wrong point.

### Two additions: huge values and a gap in the domain

Two small changes on top of the patch above, found on 2 January 2027 when the edge fits were run with a finite penalty. Together about 30 lines of source in five files, and two tests. [Patch on top](patches/root-migrad-guard-additions.patch), branch `migrad-huge-penalty`.

**1. The largest number as a penalty is as bad as infinity, and the guard does not see it.** Many functions return `1.8e308` (the largest number) or `1e300` where they are not defined. Differences of such values overflow, so the gradient and the interpolation of the line search are infinite, and MIGRAD goes on with NaN as parameters. With the first addition a value counts as defined only if it is below the square root of the largest number, 1.3e154. Everything above is treated like infinity.

**2. The guard gives up if the function is undefined in the middle of a step.** If the end of the step is defined but the point that the interpolation proposes is not, the line search returned without a gain and MIGRAD ended at the start. That happens when a step jumps over a region without values, for example a decay time that changes its sign. On the reference such a fit often recovers through steps with NaN parameters, so the guard alone loses it. With the second addition the search goes on along the part of the step before that point. [Example](migrad-nan-guard/gap.cxx): the square root of 1 + (x − 1)², not defined from −20 to 0, from x = 4.

| The example, strategy 1 | Function returns infinity | Returns NaN |
|---|---|---|
| Reference | valid at 0.9969 after 98 calls, 52 of them with NaN as parameter | not valid, stays at 4 |
| Guard alone | not valid, stays at 4, 14 calls | not valid, stays at 4 |
| With the additions | valid at 1.0000 after 31 calls | the same |

The 2,800 edge fits, macOS. Right minima at strategy 0 / 1 / 2, and in brackets the right fits of the reference that are lost:

| What the function returns outside | Reference | Guard alone | With the additions |
|---|---:|---:|---:|
| NaN | 1,050 / 1,327 / 994 | 2,535 / 2,665 / 2,568 (0 / 3 / 0) | 2,549 / 2,666 / 2,598 (0 / 2 / 0) |
| Infinity | 2,236 / 2,394 / 2,461 | 2,535 / 2,665 / 2,568 (48 / 25 / 58) | 2,549 / 2,666 / 2,598 (35 / 24 / 29) |
| 1.8e308, the largest number | 2,238 / 2,391 / 2,459 | 2,238 / 2,392 / 2,459 | 2,549 / 2,666 / 2,598 (37 / 27 / 24) |
| 1e300 | 2,290 / 2,538 / 2,482 | the same | 2,549 / 2,666 / 2,598 |
| 1e100 | 2,293 / 2,587 / 2,562 | the same | the same |
| 1e10 | 2,294 / 2,605 / 2,579 | the same | the same |

- **With the additions the result does not depend on what the function returns,** as long as it is NaN, infinity or above 1.3e154. No call has NaN as a parameter. With the guard alone and 1.8e308, 1,239 to 1,462 of the 2,800 fits still have such calls.
- **Infinity is then the best thing to return.** At strategy 1 it gives 2,666 right minima, a penalty of 1e10 gives 2,605 and of 1e100 2,587. At strategy 0 a finite penalty makes 324 to 377 wrong results valid, infinity with the patch 53. On the reference it is the other way round: a penalty of 1e10 beats infinity at every strategy.
- **The 2,400 ordinary fits keep their result at every strategy,** also the one that the guard alone loses at strategy 2. Four or five of them take another path, with up to 6 calls fewer or 5 more: a decay model that overflows to values above 1.3e154 by itself.
- The 11,967 artificial fits with infinity: 8,250 / 9,397 / 9,754 right, with the guard alone 8,221 / 9,397 / 9,751. Lost 263 / 276 / 155 in place of 287 / 277 / 156.
- The unit tests pass on macOS and Linux, in Release and in Debug with AddressSanitizer: 34 tests. Each of the two new tests fails without its addition.

- **None of 216,000 ordinary generated fits changes** (Linux and macOS), as with the guard alone.
- **The tests of ROOT with RooFit do not change:** 724 of 725 pass on Linux, as on the reference, and the four tests of the guard pass inside ROOT.
- **The three Poisson fits of FitBenchmarking all run through in the tool as it is,** with iminuit built on the guard, the additions and [simplex-nan-guard](#simplex-nan-guard). The third one, whose cost returns 1.8e308, ends at 315.03 after 1,321 calls, not converged, for a best value of 315.01. Before, a NaN parameter stopped it at call 329.

Open: the name and the place of the helper `IsUsableFcnValue` in `MnFcn.h`, which is a public header. Not run: the additions together with the other queued changes.

## minos-linear-profile

**MINOS fails if the function rises in a straight line and the last point is exactly on the target.** The parabola through the points then has no curvature, and the code divides by it. Of 252,000 fits 26 / 18 records change, all of them errors or contours that were invalid before.

## hesse-own-budget

**MIGRAD uses up the call limit of HESSE.** With a limit of 125 calls, a Rosenbrock function of four parameters converges and is then invalid. With the patch HESSE counts its own calls. Of 3,000 fits with a limit just above the need of MIGRAD, 2,300 are valid before and all after.

**Decision:** the total was at most 1.32 times the limit in these fits. In principle it can reach twice the limit.

## call-counts-limits

Five commits: the remaining wrong counts of MIGRAD, FUMILI, SIMPLEX and the combined minimizer, the call limit of the combined minimizer (it dropped the better point of MIGRAD), a safe counter with OpenMP, and documentation. [Function-call study](../notes/function-calls/README.md).

## roofit-fit-status

**RooFit does not say why a fit failed.** The status is −1 for every failure, and 0 if no function value was valid. With the patch it keeps the code of the minimizer (2 HESSE failed, 3 EDM too large, 4 call limit), and is −1 if there was no valid value. Also adds `getPrintLevel()`.

### Callers

Code in ROOT that would see −1 instead of 0: `ProfileLikelihoodTestStat`, `ProfileLikelihoodCalculator` and `AsymptoticCalculator` repeat the fit up to four times. `RooMCStudy` and `RooGenFitStudy` drop the toy. `BernsteinCorrection` stops with an error. `fitTo`, `RooProfileLL` and `RooBarlowBeestonLL` ignore the value. No tutorial uses it.

**Decision:** two changes of a returned value, both with a release note.

## message-output

A fit no longer changes the ROOT message level of other threads, each message is written in one piece, and HESSE does not print gradients as warnings. [Message study](../notes/messages/README.md).

**Decision:** `Info` messages from the function of the user become visible at print level 0.

## search-status

**The reason of a failure as data.** `FunctionMinimum::GetStopReason()` and `EdmGoal()`, `MnCross::GetStatus()`, `ContoursError::GetStatus()`. iminuit could then say why a fit, a MINOS side or a contour stopped.

**Decision:** it is new interface. File it, and with or without the last commit (EDM goal)?

## fumili-limit-curvature

**FUMILI does not converge if the best value of a parameter is at its limit**, for example a yield of zero. At a limit the slope of the conversion is zero, and FUMILI leaves out the only term that remains. MIGRAD's code for a Hessian from the user has it. Line with a peak, best amplitude at the limit, 50 data sets:

| Limit of the amplitude | Valid before | After | Calls before | After |
|---|---:|---:|---:|---:|
| (0, ∞) | 3 | 50 | 2,955 | 90 |
| (0, 100) | 1 | 50 | 2,653 | 89 |
| none | 50 | 50 | 60 | 60 |

[What FUMILI could do for iminuit](../notes/fumili.md).

## fumili-nan-step

**FUMILI repeats a step to a point with NaN until the call limit.** No comparison with NaN is true, so the trust region kept its size. Now it shrinks. Fits without NaN do not change.

## fumili-degenerate-parameters

**FUMILI does not leave the start if two parameters are exactly degenerate**, for example a scale and a contrast that enter the model only as a product. MIGRAD and Levenberg-Marquardt solve such fits. Of the 40 scattering fits of [FitBenchmarking](../notes/fitbenchmarking/README.md#minuit), 28 with such a pair, FUMILI ends within 1 % of the best cost in 12, and in 35 with the patch. MIGRAD does in 34. These fits use numerical derivatives and the default tolerance. Valid are 8 before and 22 after, and 31 together with [fumili-stop](#fumili-stop). MIGRAD has 30. Four of the 22 are at another minimum, which MIGRAD confirms when started there.

The Gauss-Newton matrix is singular. Its inversion fails, and the code goes on with the half-inverted matrix, which has an infinite element. Every step is rejected until the call limit. If rounding lets the inversion succeed, the result is meaningless, and a fit can stop early and be called valid. The patch detects a matrix that is singular within rounding errors, enlarges its diagonal by one part in a million, and marks the covariance as made positive definite.

300 generated fits of six models with degenerate parameters, exact derivatives, macOS. Right: valid and at most 0.01 above the lowest cost found. [Program](fumili-degenerate/bench.cxx).

| Method, strategy | Right before | After | Calls before | After |
|---|---:|---:|---:|---:|
| FUMILI, 0 | 78 | 300 | 583 | 15 |
| FUMILI, 1 | 141 | 300 | 547 | 64 |
| FUMILI with line search, 0 | 179 | 300 | 24 | 18 |
| FUMILI with line search, 1 | 277 | 300 | 96 | 68 |
| MIGRAD, 1 | 271 | same | 188 | same |

On Linux x86-64 the valid fits go from 79, 143, 182 and 283 to 300 in each row. Before the patch, 6 fits of each row were valid at a wrong place. **1,200 fits without degeneracy are the same in every bit**, with both methods and on both systems. A fit of the example takes 16 in place of 392 microseconds.

- **The errors of the degenerate parameters have no meaning.** Their true error is infinite, FUMILI reports 0.18 at strategy 1. The errors of the other parameters and of the product are right. The only sign is the status "made positive definite" (`accurate` is false in iminuit). MIGRAD does the same at strategy 1 and 2. At strategy 0 it calls its covariance accurate, with an error of 0.72 (R86 in the log).
- **Derivatives must be accurate to about 1e-7.** With a relative error of 1e-7, 183 of 300 fits are valid, with 1e-5 the patch does not help.
- **The option `trs` calls more of its wrong results valid**: 30 in place of 13 of 300 control fits at strategy 0, of which it solves 3. [fumili-scaled-region](#fumili-scaled-region) repairs that option, so file that one first or together.
- Parameters that are degenerate only to 15 digits end where MIGRAD ends. Before, FUMILI found a cost lower by 0.6 with amplitudes of 650,000 that cancel.

The tests of ROOT with RooFit do not change: 724 of 725 pass on Linux with and without the patch. Not checked: limits on degenerate parameters, likelihoods, and FUMILI through the fit classes of ROOT.

**Decision:** is "valid" with the status "made positive definite" enough, or should degenerate parameters get an own status or infinite errors? That would need new interface, in HESSE as well.

## migrad-refused-seed

**A fit that never started is returned as a valid minimum.** With a lower limit at 0 and a start 1e-9 above it, MIGRAD returns 3e-6 for a minimum at 0.5, valid, with an error of NaN. At the start the second derivative is negative. Three line searches do not leave that region, because the steps are tiny. MIGRAD then refuses the matrix with the message "Initial matrix not pos.def." and returns the start of the search. Nothing sets the status, so it stays valid, and the number shown as estimated distance is the function value. No limit is needed: a dip from a flat start does the same. [Example](../notes/literature/one_sided_limit.py).

The patch turns the matrix around, so that the first step goes downhill with the same length, and marks a fit that still does not start as not converged. It is 9 lines.

144,000 generated fits with 1 to 4 parameters, Linux. Right: valid and at most 0.01 above the minimum. [Program](migrad-refused-seed/fits.cxx).

| 36,000 fits each | Right before | After | Lost | Changed |
|---|---:|---:|---:|---:|
| One limit, starts down to 1e-16 from it | 33,352 | 33,732 | 0 | 614 |
| Two limits | 32,623 | 32,954 | 0 | 418 |
| No limits, one minimum | 35,997 | 35,997 | 0 | 0 |
| No limits, two minima, start near the maximum between | 27,910 | 29,228 | 0 | 1,582 |

The 2,614 changed fits are exactly those that never started. All were valid with an error of NaN. 2,029 are right now, 14 are invalid, and none ends higher than before. All other fits agree in every bit.

- **ROOT's own tests know the message.** `testLikelihoodGradientJob` requires it for a Gaussian fit with an offset of the likelihood. With the patch these fits start, in all 12 cases of the test, so the patch makes the message optional there. With that, 724 of 725 tests of ROOT with RooFit pass, as on the reference.
- **The case next to a single limit has a second cause,** where rounding gives a positive second derivative and MIGRAD stops at once. [migrad-stuck-at-limit](#migrad-stuck-at-limit) repairs that one. Of 18,360 fits next to a single limit 2,388 are wrong on the reference, 1,694 with this patch, 1,663 with that one and 905 with both. All that stay wrong have a start step of 1 % of a start that is very close to the limit.
- [negative-seed-edm](#negative-seed-edm) does not catch this case, because it tests the number that is shown, and that is the function value.
- Two tests of [search-status](#search-status) use a function without a minimum that MIGRAD refused. It now runs to the call limit, so these tests have to change when both are in.
- Tried and not taken: more line searches gain more (483 in place of 380 with one limit) and lose 4 right fits.

The unit tests also pass on macOS, in Release and in Debug with AddressSanitizer, and both new tests fail there on the reference. None of 216,000 ordinary generated fits changes (macOS). Not checked: the 144,000 fits on macOS, MINOS and contours after such fits, and FUMILI, which has the same return without a status.

## simplex-nan-guard

**SIMPLEX calls the function with NaN parameters after a value of infinity or NaN.** It puts a parabola through three points. If one value is infinite, the position of its minimum is NaN, both tests of that number are false, and the next point is NaN. A NaN at a vertex is never the worst point and is never replaced, so SIMPLEX can return a valid minimum at the start. The patch counts a value that is not finite as infinity, keeps the reflected or expanded point if there is no parabola, and replaces an infinite start step. iminuit runs SIMPLEX after a failed MIGRAD.

7,000 fits of seven models with an edge, SIMPLEX alone, Linux. Right: valid and within 0.1 of the best minimum. [Program](simplex-nan-guard/edges-simplex.cxx).

| Function returns | Right before | After | Calls before | After | Calls with NaN parameters before | After |
|---|---:|---:|---:|---:|---:|---:|
| infinity | 2,776 | 2,776 | 817,867 | 811,692 | 6,197 | 0 |
| NaN | 1,353 | 2,776 | 2,008,236 | 811,692 | 482,207 | 0 |

With infinity, 1,859 of the 7,000 fits had a call with NaN before. A model that raises an error for NaN loses them. **8,000 ordinary fits are the same in every bit**, and the tests of ROOT with RooFit do not change: 724 of 725 pass with and without the patch.

In the order that iminuit uses, MIGRAD, then SIMPLEX and MIGRAD, with [migrad-nan-guard](#migrad-nan-guard) in both builds: 6,710 of 7,000 fits that return infinity are right before and after, and the calls with NaN parameters go from 1,045 to 0. For a model that raises an error for NaN this is 6,710 in place of 6,639 right fits.

- SIMPLEX says little about the distance to the minimum: 3,823 of the 7,000 fits are valid and wrong, before and after, and 3,850 of the 8,000 ordinary ones.
- With NaN more fits end valid at a wrong point, 3,823 in place of 2,423. They are the same ones as with infinity.
- It replaces the older change for flat functions (part of R45 in the log), which has the same condition and does not help with NaN.
- Not covered: a start in a corner where several first points are outside can stay stuck, as before. The unit tests also pass on macOS, in Release and in Debug with AddressSanitizer, and both new tests fail there on the reference. Not run: the generated fits on macOS, MINOS and contours.

## fumili-stop

**FUMILI reaches the minimum and then runs to the call limit.** Its trust region has no exit for a function that cannot be improved any more. With numerical derivatives and a large cost the estimated distance to the minimum stays just above the goal. The next step changes the cost only by rounding errors and is rejected, the region shrinks, and the same step is tried again, in one real fit 129 times. The patch ends the loop if a rejected step changes the function by not more than 10 rounding errors. The existing checks then decide whether the fit is valid. The line search of FUMILI and MIGRAD have such an exit already.

The 40 scattering fits of FitBenchmarking, numerical derivatives:

| | Within 1 % of the best cost | Valid | At the call limit | Calls |
|---|---:|---:|---:|---:|
| FUMILI | 12 | 8 | 26 | 16,360 |
| with this patch alone | 12 | 8 | 26 | 16,360 |
| with [fumili-degenerate-parameters](#fumili-degenerate-parameters) | 35 | 22 | 14 | 12,589 |
| with both | 35 | 31 | 5 | 12,075 |
| MIGRAD | 34 | 30 | 10 | 21,402 |

Nine fits become valid and none is lost. The five that stay at the limit have not converged: with 20,000 calls 36 are valid. The defect does not need degenerate parameters: of 300 ordinary fits with a cost of 5e7 and derivatives with an error of 1e-8, 286 are valid before and 300 after.

**1,200 ordinary fits are the same in every bit** with exact derivatives and with errors of the derivatives up to 1e-7, on macOS and Linux. With errors of 1e-5, 24 differ: 4 become valid and 3 invalid at each strategy. A valid fit can now have a distance above the goal, by the existing rule for the machine limit that MIGRAD uses as well.

Not checked: likelihoods, limits, a precision set by the user, and the tests of ROOT with RooFit.

**Decision for later:** with derivatives that have an error of 1e-7 the errors make the matrix of degenerate parameters invertible, and 183 of 300 generated fits are valid. A higher threshold in `fumili-degenerate-parameters` (1e-12 in place of 7e-15) makes all 300 valid, but calls 20 of 220 nearly degenerate fits valid above the minimum, in place of 1. Left as it is.

## fumili-scaled-region

**The option `trs` fails in most fits.** It decides with scaled lengths and cuts with unscaled ones. NIST regressions that reach the known minimum: 24 % before, 93 % after. The default `tr` reaches 89 % and does not change.

**Decision:** worth it for an option that few people use?

## strategy-storage-level

**`MnStrategy::SetStorageLevel(0)` does nothing.** Minuit2 reads another setting with the same name. With the change, a fit with 1,000 parameters needs 31 MB in place of 250 MB. The results are the same. The patch conflicts with others of the queue in one function signature.

**Decision:** make it work, or remove the setting?

## minos-user-strategy

**MINOS in the ROOT interface always uses strategy 1**, because the strategy of the user is not passed on. In 3,000 fits at strategy 2 the change takes 6 % more calls. All errors are valid before and after. Nothing changes at strategy 0 and 1.

**Decision:** accept slightly different numbers at strategy 2?

## timing-messages

**An error while printing a run time ends the program.** Minuit2 prints run times from a destructor in five places, and an exception must not leave a destructor. The patch prints them with ordinary calls. iminuit built with it, and without its own protection, survived all 300 interrupted runs in four setups on both systems. It adds a small class `ElapsedTime` to MathCore, and touches the same two lines as `search-status`.

## message-handler

**Receive the messages without building Minuit2 yourself.** `MnPrint::SetHandler` sets a function per thread that gets level, source and text. Today a front end has to replace a source file at build time. iminuit does that and does not need the handler.

**Decision:** file it at all?

## Memory errors found by the sweep

Fourteen small fixes for the [memory errors](../notes/memory-sweep/README.md) that sanitizers and a code audit found, in the order to file them. "Finding" is the number in that note. They are not in the numbers of the tests above.

| Change | Finding | How often it matters | Source lines |
|---|---|---|---|
| [minos-exact-hit](#minos-exact-hit), filed as [#24892](https://github.com/root-project/root/pull/24892) | 1 | rare: clipped losses, rounded functions, constants of 10¹³ or more | +4 |
| [trace-object-lifetime](#trace-object-lifetime) | 3 | rare: print level 100 or 10000 to 19999, then another fit | +17 −8 |
| [fumili-debug-temporaries](#fumili-debug-temporaries) | 2 | every FUMILI fit at print level 3 or higher | +3 −1 |
| [eigen-empty-covariance](#eigen-empty-covariance) | 5 | rare: after SIMPLEX or a failed fit | +3 |
| [minos-copy-minimum](#minos-copy-minimum) | 6 | rare, easy to write by accident | +4 −4 |
| [check-derivative-sizes](#check-derivative-sizes) | 8 | rare: the user returns the packed triangle or only the free parameters | +34 −13 |
| [plot-outside-buffer](#plot-outside-buffer) | 4 | rare: x more than about 5·10⁷ times its range, or NaN | +39 −27 |
| [minos-parameter-check](#minos-parameter-check) | 14, 15 | rare: after `ReleaseVariable` without a new fit, or a fixed parameter in `Contour` | +25 −2 |
| [scan-arguments](#scan-arguments) | 13 | rare: a mistake of the caller | +6 −1 |
| [minimizer-options-getters](#minimizer-options-getters) | 9 | rare. The race only in the standalone build, ROOT takes a lock | +11 −8 |
| [missing-variables](#missing-variables) | 18, 19 | rare: a mistake of the caller | +31 −5 |
| [covariance-size-check](#covariance-size-check) | 15, 19 | exotic: a mistake of the caller | +14 |
| [checked-fcn-cast](#checked-fcn-cast) | 12 | exotic: nothing in ROOT calls it this way | +18 −2 |
| [fumili-wrong-fcn](#fumili-wrong-fcn) | 16 | exotic | +9 −2 |

**Tested on macOS arm64 and Linux x86-64.** Each passes the standalone checks in Release and in Debug with AddressSanitizer: 31 unit tests and 14 CTests. Each new test fails or crashes on the reference; the one of `fumili-debug-temporaries` only with AddressSanitizer. With all fourteen in one tree, 16 of 18 programs of the sweep run clean under the sanitizers. Still failing there: MINOS for a fixed parameter and a covariance that is too small, when the core classes `MnMinos` and `MnUserParameterState` are called directly. Not run: ROOT as a whole, RooFit. The run of all fourteen together was on macOS only. The source files merge with all other queued changes; the tests are added at the same place of `testMinuit2.cxx`, so each branch needs a small rebase when it is filed.

## minos-exact-hit

**MINOS and contours read past an array of three.** If the third point of the parabola has exactly the value minimum + `Up`, no point is above the target and an index stays 3. The patch returns that point as the crossing: 4 lines. Measured on 866,000 MINOS sides with known profiles: 4,917 hit the case. On the reference 4,832 of them failed and 85 were valid; with the patch all are valid, and 15 are off by more than 10 % of `Up`, all for rounded function values. No hit in 462,198 sides of smooth functions. All 252,000 records of the fit corpus with MINOS, contours and HESSE are identical. It merges cleanly with `minos-linear-profile`; with both, none of the 109 cases of the sweep is left.

## trace-object-lifetime

**The next fit uses a deleted trace object.** `Minuit2Minimizer::Minimize` deletes the object, the builder keeps the pointer. The patch holds it in a `unique_ptr` whose deleter tells the builder to forget it. It adds one virtual method, `MinimumBuilder::ClearTraceObject`. The ROOT-only branch of the code was compiled against stand-in headers, not run.

## fumili-debug-temporaries

**FUMILI uses two destroyed temporaries at print level 3.** The comparison gradient keeps references to an `MnFcn` and an `MnStrategy` that live for one statement. The patch gives them names: 3 lines. The test fails on the reference only with AddressSanitizer.

## eigen-empty-covariance

**`MnEigen` of an empty covariance crashes.** The patch returns an empty vector: 3 lines.

## minos-copy-minimum

**`MnMinos` and `MnContours` keep a reference to the minimum.** With a temporary, as in `MnMinos minos(fcn, migrad());`, the next line crashes. The patch stores the `FunctionMinimum` by value. It is one shared pointer: 7 ns in place of 6 ns per `MnMinos`. Source code of callers does not change, but the two classes change their size.

## check-derivative-sizes

**Derivatives of the wrong size are accepted.** `G2` was checked, gradient and Hessian were not. The patch checks all three and returns an invalid fit with a message. It also removes an `assert(false)` for a Hessian function that returns `false`. Open: should this be an exception?

## plot-outside-buffer

**The text plot writes outside its line buffer.** The patch keeps the line in a `std::string` and clamps the column. 20,000 ordinary plots are identical to before, 50,000 extreme ones ran clean under the sanitizers.

## minos-parameter-check

**MINOS and contours for a parameter that was not free in the last fit.** The covariance of the minimum has no row for it. One shared check in `Minuit2Minimizer` returns `false` with a message.

## scan-arguments

**`Scan` checks its arguments.** `>` becomes `>=`, and 0 points are refused.

## minimizer-options-getters

**Getters of `MinimizerOptions` write global strings** (MathCore). Calling `DefaultMinimizerAlgo()` before `DefaultMinimizerType()` returns an empty name and removes the default "Migrad" for the rest of the program, in ROOT too. The getters no longer write. ThreadSanitizer reported the race in 20 of 20 runs of the standalone build before and in none after.

## missing-variables

**Fewer variables than dimensions.** `Minimize` refuses to start and says how many are missing. Before, the function of the user read behind the vector and the fit could come back valid. `Errors`, `CovMatrix`, `GetCovMatrix`, `GetHessianMatrix`, `Correlation` and `GlobalCC` return "no result" in that state and no longer read past the end. With `ROOT::Fit::Fitter` and two parameters of one name, AddressSanitizer reports an overflow before and nothing after, and the fit is invalid without errors.

## covariance-size-check

**`SetCovariance` and `SetCovarianceDiag` check the size** and return `false`.

## checked-fcn-cast

**Unchecked cast before a Hessian function is set.** A `dynamic_cast` with an error message. RooFit and `Fitter` call `SetFunction` first and are not affected.

## fumili-wrong-fcn

**FUMILI with an FCN of the wrong type** returns an invalid minimum with the start values in place of a state without parameters.

## matrix-vector-storage

**The matrix classes on `std::vector`.** The second step of the [modernisation study](../notes/modernisation/README.md), as a branch on top of [#24879](https://github.com/root-project/root/pull/24879). `LAVector` and `LASymMatrix` keep their elements in a `std::vector<double>`, and the unused `StackAllocator` is removed: 137 lines added, 429 removed. All 216,000 fits of the corpus are identical in every bit, on both systems. It changes the size of two public classes and removes three unused ones. Waits for a decision, and for #24879.

**Speed, for a trivial function:** on macOS arm64 the time is 0.94 to 1.09 times that before, which is the noise of the measurement. On Linux x86-64 with gcc 16 it is 1.02 to 1.08 times. Why:

| Checked on Linux | Result |
|---|---|
| Does the vector allocate more often? | No. Without inlining both versions make exactly 144,202 allocations in 200 fits with 10 parameters |
| And with optimisation? | gcc removes 3,400 of them from the code with `malloc` and `free`, and none from the vector |
| Is that the time? | No. The old code built so that gcc cannot remove them is as fast as before |
| The way the memory is obtained? | Yes, mostly. The old code with `operator new` and `operator delete` in place of `malloc` and `free` is 3 to 5 % slower. A fit of 20 µs makes about 700 allocations |
| A vector that allocates with `malloc` | closes the gap for 2 to 5 parameters (1.01 to 1.02), 3 to 4 % remain for 10 and more. Not explained; there is no profiler on that machine |

The better answer is to allocate less: see [expression-operand-references](#expression-operand-references). Both together take 0.78 to 0.99 times the time of today on Linux.

## remove-unused-line-searches

**523 lines that no build can compile.** The fourth step of the [modernisation study](../notes/modernisation/README.md). `MnLineSearch` has a cubic and a Brent line search behind the macro `USE_OTHER_LS`. They include `Math/Minimizer1D.h`, which does not exist in ROOT. The patch only deletes: the unit tests and CTests pass and all 216,000 fits of the corpus are identical, on macOS arm64 and Linux x86-64.

## expression-operand-references

Filed as [#24895](https://github.com/root-project/root/pull/24895). The numbers below are from 1 January; the pull request has a newer table, measured on the master of 2 January: 0.76 to 0.95 times the time for a quadratic function and 0.62 to 0.84 for a Rosenbrock function on macOS.

**Expressions copy every operand.** An expression such as `a + 2. * b` is built from objects that each keep a copy of their vector or matrix, and are copied again into the enclosing expression. The patch keeps a reference: 27 lines in `MnMatrix.h` and a test for expressions that use their own target. It is independent of the storage of the matrix classes.

| Trivial function of n parameters, time relative to before | macOS arm64 | Linux x86-64 |
|---|---:|---:|
| MIGRAD, n = 2 | 0.63 | 0.74 |
| MIGRAD, n = 10 | 0.72 | 0.85 |
| MIGRAD, n = 100 | 0.94 | 0.96 |
| MINOS, n = 2 to 10 | 0.72 to 0.82 | 0.79 to 0.88 |

Allocations in 200 MIGRAD fits with 10 parameters: 140,802 before, 68,602 after. All 216,000 fits of the corpus are identical in every bit on both systems, and the unit tests pass with AddressSanitizer, which would report an expression that outlives its operand. No file of Minuit2 outside of `MnMatrix.h` names an expression type. A fit whose function costs much more than a few microseconds does not notice the change.

## ports-invert-zero-diagonal

**`Invert` accepts a zero on the diagonal.** The check is `si < 0`, so a matrix with a zero variance gives NaN and the function reports success. The patch makes it `si <= 0`: one line and a test. Found again by the second Linux run of the [memory sweep](../notes/memory-sweep/README.md). Tested on macOS arm64.

## hesse-first-step

ROOT with RooFit on Linux, 2027-01-02: all 725 tests have the same result as the reference (one test of HistFactory fails in both), and the new test passes in the full build.

**HESSE uses steps that are too large if it does not follow MIGRAD.** Found through `Minuit.scipy`: after a Nelder-Mead fit of the Rosenbrock function the error is 1.386 for an exact 1.000, and the covariance is called accurate. HESSE aims at steps 32 times those of MIGRAD's gradient, and for a function with a large constant at about one standard deviation. The one-sided formula for the mixed derivatives is not accurate there. After MIGRAD this stays hidden, because HESSE starts with the small step of the gradient and stops at once.

The patch changes two lines: the step is two times that of the gradient, and a first step that is too large shrinks by up to 1000 per cycle. 0 of 216,000 MIGRAD fits change. Of 87,544 fits through SciPy, 16,862 more have right errors and 40 fewer, with one call less per fit. A second `hesse()` after MIGRAD changes in 8 % of cases: 1,088 more are right within 2 % and 1 fewer.

**The price:** a function with single-precision noise, where the precision is not declared, gets wrong errors: right within 2 % in 39 of 200 fits in place of 199. With the precision declared nothing is lost. [Numbers, the choice of the factor, and the central formula as an alternative](../notes/hesse-first-step/README.md).

**Decision:** the factor (16, or 64 to protect undeclared single precision), and whether iminuit should carry the patch before a ROOT release. Conflicts in one line with `derivative-steps-large-fcn`.

## migrad-stuck-at-limit

ROOT with RooFit on Linux, 2027-01-02: all 725 tests have the same result as the reference (one test of HistFactory fails in both), and the new test passes in the full build.

**MIGRAD reports a valid minimum at a limit although the function falls inwards.** The smallest example: `10 (y - 2 - 0.9 (x - 1))² + (x - 1)²` with `x >= 0` and a start at (0, 0) ends at x = 0 with a value of 1, valid and accurate, with an EDM of 6e-19. The minimum is 0 at (1, 2). In internal coordinates the gradient is zero at a limit, and so is the EDM. The second derivative there is negative, which MIGRAD has already computed and does not use.

The patch looks, before a fit is accepted, for limited parameters with a negative second derivative and tries one or two steps inwards. If the function falls by more than the EDM goal, MIGRAD continues from there.

On 2,000 convex problems in a box at a condition number of 1e3, valid fits that are more than 1e-3 above the known minimum go from 24 to 0, with 1.4 % more calls. In 18,000 realistic fits (yields, a peak on a background, a fraction, exponentials), 685 valid fits were stuck, 651 of them with a parameter that started on its limit; 6 remain. The standard corpus of 216,000 fits without limits is identical in every bit. With limits added to it, 174 wrong fits become right, and 72 of 192,263 right ones become invalid: they end lower, but cannot reach the EDM goal. [Mechanism, tables and scripts](../notes/migrad-box/README.md).

**Decision:** accept the few fits that change from valid and slightly too high to invalid and lower? File it before the rest of the queue?
