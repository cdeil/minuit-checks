# Six more changes to Minuit2 and RooFit, January 2

Reference is [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6). Each patch applies to it alone. All six merge without conflicts with each other and with the eleven earlier branches. Measured on macOS arm64 and Linux x86-64 with the [252,000 generated fits](../validation-1231/README.md).

| Patch | Problem | Smallest example | Status |
|---|---|---|---|
| [derivative-steps-large-fcn](patches/derivative-steps-large-fcn.patch) | Steps of numerical derivatives grow with the function value | Likelihood of 25 and 100 counts plus 10¹⁰: valid with a HESSE error of 9 · 10⁻⁹, exact is 0.2 | ready |
| [migrad-nan-guard](patches/migrad-nan-guard.patch) | The line search cannot leave a point where the function is NaN | `x - 5 log(x)` from 100 always fails | ready |
| [covariance-accuracy-flag](patches/covariance-accuracy-flag.patch) | A second MIGRAD calls the covariance of a fit without HESSE accurate | `x² + y² + 1.8 x y`: error 0.874, accurate, exact is 2.294 | ready |
| [hesse-own-budget](patches/hesse-own-budget.patch) | The calls of MIGRAD count against the limit of HESSE | 4-parameter Rosenbrock with a limit of 125 calls | ready |
| [roofit-invalid-fit-status](patches/roofit-invalid-fit-status.patch) | `migrad()` returns 0 if no function value was valid | `sqrt(-20 + x²)` on [−3, 3] | ready |
| [edm-goal-getter](patches/edm-goal-getter.patch) | The EDM goal of MIGRAD is not accessible | | ready, small |

[examples.cxx](examples.cxx) prints the first three.

## Large function values

HESSE wants its steps to change the function by `sqrt(Eps2) * (|F| + Up)`, the gradient by `8 * Eps2 * (|F| + Up)`. The first is 2.4 · 10⁻⁴ of the value. With a value of 10¹⁰ that is 2.4 million `Up`, 1,500 errors away. The step is right only for a function that is a parabola up to there. This is the cause of the [errors off by a factor of 2](../validation-0101/README.md#fits) found in the last validation. The formula is the one of the FORTRAN version.

The patch limits both to `max(0.5 Up, 1000 Eps |F|)`. A smaller limit gives better curvature, a larger one tolerates more noise. Values from 0.01 to 1 `Up` were tried. 0.3 to 1 lose nothing for noise up to 10⁻⁴ `Up`, and 0.5 does not change the gradient below 10⁶ `Up`.

| 108,000 fits with a constant of up to 10⁸, 10¹⁰, 10¹² | Reference | HESSE limited | HESSE and gradient limited |
|---|---:|---:|---:|
| Valid minima | 105,754 | 105,420 | 107,988 |
| Error off by a factor of 2 after HESSE | 7,931 | 0 | 0 |
| Valid MINOS sides | 203,123 | 201,812 | 215,782 |
| Complete contours | 98,274 | 97,041 | 106,988 |

macOS. The second column used a limit of 0.1 `Up`. Limiting HESSE alone makes MINOS worse, because MINOS then takes the right errors as steps for a gradient that is still wrong.

Checked against [independently minimized profiles](../validation-1231/profile_levels.py), macOS / Linux:

| | New | New and wrong | Lost |
|---|---:|---:|---:|
| MINOS sides | 11,285 / 11,224 | 0 / 0 | 93 / 99 |
| Contours | 9,309 / 9,244 | 25 / 23 | 182 / 221 |

Of the minima, 2,353 / 2,331 become valid and 35 / 62 become invalid. Half of the latter on macOS have an EDM less than 1.4 times the limit. The table counts fits whose minimum is valid before and after.

[noisy_large.cxx](noisy_large.cxx) varies the constant and noise that Minuit2 is not told about, with and without limits. Percent of fits at the right minimum and with errors within 10% after HESSE, strategy 0 / 1 / 2, parameters with limits:

| Constant | Noise in `Up` | Reference | With the patch |
|---:|---:|---:|---:|
| 10⁴ | up to 10⁻⁵ | 99 / 99 / 96 | 99 / 99 / 96 |
| 10⁸ | up to 10⁻⁵ | 1 / 12 / 25 | 99 / 99 / 99 |
| 10⁸ | 10⁻³ | 1 / 19 / 16 | 73 / 68 / 34 |
| 10⁴ | 10⁻³ | 11 / 9 / 3 | 11 / 9 / 3 |

The result no longer depends on the constant. The exception are exact parabolas with noise above 10⁻² `Up`: there the huge steps of the reference averaged the noise away.

## NaN

[nan_costs.cxx](nan_costs.cxx) has ten families of functions with an edge, a hole or random undefined points, 11,967 fits per strategy.

| | Right minimum before | after | Lost | New but wrong |
|---|---:|---:|---:|---:|
| Strategy 0 | 2,465 | 7,482 | 0 | 547 |
| Strategy 1 | 4,095 | 9,193 | 192 | 8 |
| Strategy 2 | 4,112 | 9,594 | 125 | 7 |
| 571 [standalone fits](../../../fit-cases/README.md), default, Linux | 386 | 389 | 0 | 0 |

macOS where not stated. On Linux 2,463 → 7,461, 4,087 → 9,189 and 4,112 → 9,609 of 11,969, with 0, 192 and 125 lost. A function that returns +∞ is not changed. Treating +∞ in the same way saves up to 60% of the calls, and gains 307 fits at strategy 1 and loses 183 at strategy 0. It was left out so that the patch cannot change a fit without NaN.

### In Minuit2 or in the front end?

A front end can also turn NaN into +∞ before Minuit2 sees it. The same program with the argument `inf` does that. 12,000 fits per strategy, macOS:

| Strategy | Variant | Right minimum | Valid but wrong | Calls | Lost |
|---|---|---:|---:|---:|---:|
| 0 | reference | 2,465 | 659 | 1.09 M | |
| 0 | NaN → +∞ in the front end | 8,281 | 1,269 | 5.04 M | 4 |
| 0 | this patch | 7,482 | 1,204 | 2.72 M | 0 |
| 1 | reference | 4,095 | 3 | 2.46 M | |
| 1 | NaN → +∞ in the front end | 9,008 | 246 | 6.65 M | 260 |
| 1 | this patch | 9,193 | 11 | 5.02 M | 192 |
| 2 | reference | 4,112 | 4 | 3.80 M | |
| 2 | NaN → +∞ in the front end | 9,410 | 29 | 8.28 M | 137 |
| 2 | this patch | 9,594 | 11 | 6.90 M | 125 |

At the default strategy the patch finds more minima with a quarter fewer calls, and reports 11 wrong points as valid where the mapping reports 246. The two do not add up: with the mapping Minuit2 never sees NaN, and the result is the same with and without the patch. So the line search is the place for this, and a front end should pass NaN on.

Rejected variants: moving a later NaN point closer to the best one (loses more fits next to an edge), shortening the steps of the gradient (reports valid minima at the edge for a function without a minimum), shortening the steps of HESSE (few gains, could be a second patch).

## Accurate covariance

`Dcovar` is 1 for a new diagonal matrix, then the mean of the last value and the relative change of the matrix in each iteration, and 0 after HESSE. The covariance is accurate below 0.1. A user state with a covariance started at 0. The patch starts at 1 if the covariance status is 1 or 2. The [other half](../../iminuit/jan02-leads/README.md#the-accurate-flag) of the problem, too few iterations for many parameters, is not solved. HESSE after fits with fewer iterations than parameters would fix it for 31% more calls in fits with 2 to 100 parameters. It changes none of the 252,000 fits, which have up to 4.

[sequences.cxx](sequences.cxx) fits 600 correlated functions of 1 to 10 parameters twice.

| Strategies | Between the fits | Accurate with an error off by 10%, before | after | Calls of the second fit |
|---|---|---:|---:|---:|
| 0, 0 | nothing | 28 of 516 | 1 of 2 | 23,665 → 23,687 |
| 0, 0 | one value moved | 100 of 583 | 2 of 2 | 30,469 → 31,505 |
| 0, 1 | nothing | 20 of 600 | 1 of 600 | 30,256 → 48,417 |
| 0, 1 | one value moved | 81 of 600 | 2 of 600 | 32,964 → 56,976 |
| 0, 0 | rebuilt from values and covariance | 28 of 516 | 28 of 516 | unchanged |

If the first fit used strategy 1 or higher, nothing changes. The last row is a covariance set by the user, which is still trusted.

Carrying the value of `Dcovar` in the state, as TMinuit does, gives about the same numbers and needs a new member. MINOS and contours after a fit at strategy 0 take different steps: 35 / 45 new and 147 / 162 lost sides, 98 / 82 new and 63 / 78 lost contours (macOS / Linux). Together with `derivative-steps-large-fcn` the totals stay the same.

## HESSE budget

[budget.cxx](budget.cxx) sets the limit just above the need of MIGRAD, for 3,000 fits with 1 to 30 parameters. 2,300 are valid on the reference and all with the patch. The total is at most 1.32 times the limit. Giving HESSE only what is left plus one pass over the diagonal has the same result and the same calls, so the simpler rule stays.

## EDM goal and the status after HESSE

[goal_status.py](goal_status.py) applies the rule of MIGRAD to HESSE, with [this experiment](patches/edm-goal-status.patch). A change is right if the true distance in the function value agrees.

| Change of status | Right, macOS / Linux | Wrong |
|---|---:|---:|
| Valid to invalid | 214 / 225 | 18 / 25 |
| Invalid to valid | 335 / 344 | 302 / 312 |

288 of the 312 wrong promotions on Linux have a constant of up to 10¹². Rejecting is mostly right. Promoting is not reliable. With `derivative-steps-large-fcn` applied first, 128 changes remain on macOS: 79 right and 42 wrong rejections, 4 right and 3 wrong promotions.

## Callers

Code in ROOT that uses the return value or status of `RooMinimizer`, and what it does with −1 instead of 0:

| Caller | Now |
|---|---|
| `ProfileLikelihoodTestStat`, `ProfileLikelihoodCalculator` | repeat the fit up to 4 times, with a scan and strategy 1. The second also warns |
| `AsymptoticCalculator` | the same, then NaN as value of the likelihood |
| `MaxLikelihoodEstimateTestStat` | the same, then −1 instead of a parameter value |
| `RooMCStudy`, `RooGenFitStudy` | the toy is not used |
| `BernsteinCorrection` | stops with an error |
| `DetailedOutputAggregator` | stores the status |
| xRooFit | has its own check in the retry loop, which reads the status of the minimizer and does not change. `hesse()` with −1 is recorded as failed. The final status is −1 |
| `FitHelpers` (`fitTo`, `chi2FitTo`), `RooProfileLL`, `RooBarlowBeestonLL` | ignore the return value. `fitTo(..., Save())` returns the status |
| Tests and tutorials | `testRooMulti`, `testHS3AuxiliaryMeasurements` and `testLikelihoodGradientJob` compare the status of good fits. No tutorial uses it |

[roofit_status.cxx](roofit_status.cxx) prints the return values for Minuit2 and Minuit, three strategies, with and without the error wall, and for functions that are valid everywhere, in one half or nowhere. Two of 36 rows change, both at strategy 0 with the wall and no valid value.

## Tests

| Patch | New test fails on the reference | Release / ASan / CTest | ROOT, macOS | ROOT, Linux | Changed fits of 252,000, macOS / Linux |
|---|---|---|---|---|---|
| reference | | 30 / 30 / 14 | 720 of 721 | 724 of 725 | |
| `derivative-steps-large-fcn` | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 | 109,908 / 109,533, see above |
| `migrad-nan-guard` | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 | 0 / 0 |
| `covariance-accuracy-flag` | yes | 31 / 31 / 14 | 720 of 721 | 724 of 725 | no first fit, 77,294 / 77,593 second fits, mostly the flag |
| `edm-goal-getter` | does not compile | 31 / 31 / 14 | 720 of 721 | 724 of 725 | 0 / 0 |
| `hesse-own-budget` | yes | 31 / 31 / 14 | [before](../validation-0101/README.md) | before | 1 / 0 valid |
| `roofit-invalid-fit-status` | one of two | | before | before | |
| all six | | 35 / 35 / 14 | | | |
| all six and eleven earlier branches | | 49 / 49 / 14 | 720 of 721 | 724 of 725 | |

`testHistFactory` fails on the reference and with every patch. No other test changes its outcome. All 24 new tests of the last row pass in the integrated build. `hesse-own-budget` and `roofit-invalid-fit-status` are the patches validated before, plus a release note.

## Repeat it

Prepare a scratch directory with [these instructions](../validation-1231/README.md), copy [patches](patches/) into it and build with `check.sh`. Put `validation-1231` and this folder into `PYTHONPATH`. [followups.py](followups.py) is the common probe.

```sh
python quality.py covariance-accuracy-flag derivative-steps-large-fcn
python lost.py derivative-steps-large-fcn
python goal_status.py edm-goal-status
bash probe.sh base nan_costs.cxx nan-base && ./nan-base 200 1
```
