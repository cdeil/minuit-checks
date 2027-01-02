# Can MIGRAD see that it stops too early?

2 January 2027, Linux x86-64. Experiment 4 of the [literature survey](../literature/README.md#seventeen-experiments-ranked-by-expected-benefit).

MIGRAD stops when its estimated distance to the minimum (EDM) is below the goal. In a narrow valley the estimate can be far too small, and the fit is called valid well above the minimum. The PORT library guards against this: before it accepts a minimum, it compares the real decrease of the last step with the predicted one. MIGRAD has no such test. Would it help?

## Result

**No. The steps of MIGRAD do not show that it stops too early.** The [rule](rule.md), written before the run, asked for a number that marks at least 50 % of the early stops and at most 3 % of the right fits. The best one marks 28 % and 3.0 %. The test of PORT itself, real against predicted decrease of the last step, marks 8 % and 4.7 %, which is no better than chance.

**A flag that MIGRAD already has does better.** Of the valid fits with a covariance that is *not accurate*, two of three are wrong:

| Valid fit | Fits | Right | Stopped early | Other minimum |
|---|---:|---:|---:|---:|
| Covariance accurate | 4,416 | 3,904 (88.4 %) | 127 (2.9 %) | 385 (8.7 %) |
| Covariance not accurate | 466 | 159 (34.1 %) | 224 (48.1 %) | 83 (17.8 %) |

The flag marks 64 % of the early stops and 3.9 % of the right fits. This table was made after the result above was known. It is not a test of a rule, and it was not split into two halves.

## The fits

The 5,087 fits of [FUMILI first, then MIGRAD](../fumili-then-migrad/README.md): typical fits and published least-squares problems with up to 24 parameters, each from several starts. MIGRAD at strategy 1 with the retries of iminuit, no gradient given. 4,882 end valid.

- **Right:** valid and less than 0.01 above the best known minimum: 4,063.
- **Stopped early:** valid, 0.01 or more above it, and a strict fit from the end point goes down by 0.01 or more: 351. The median drop is 2.1, so these are not border cases.
- **Other minimum:** valid, above the best, and a strict fit does not go down: 468. No local test can see these.

Two valid fits have too few states for the numbers below. The end point is the same as in the first run in 4,876 of the other 4,880.

## The numbers that were tried

From the states of the last MIGRAD call: the function value F and the EDM after each iteration, k is the last one.

| Number | What | Early fits marked | Right fits marked | Area under the curve |
|---|---|---:|---:|---:|
| S1 | (F[k−1] − F[k]) / EDM[k−1]: the last step, real against predicted | 12 of 155 (8 %) | 4.7 % | 0.54 |
| S2 | Largest (F[i] − F[k]) / EDM[i] over the last five states | 39 of 155 (25 %) | 2.6 % | 0.58 |
| S3 | EDM[k] times S2: the decrease that is left if the EDM is as wrong as before | 43 of 155 (28 %) | 3.0 % | 0.67 |
| S4 | EDM[k] alone, for comparison | 5 of 155 (3 %) | 2.1 % | 0.60 |

The thresholds come from one half of the problems, chosen so that 2 % of the right fits are marked. The columns are for the other half. An area of 0.5 is chance, 1 is a perfect separation. [Full output](early.txt).

- In the last step the real and the predicted decrease agree, in right and in early fits alike: the median of S1 is 1.03 and 1.07.
- A fifth of the early fits (71 of 350) have a history in which the EDM was wrong by a factor of hundreds or more (S2 above 778). The others look like right fits.
- The final EDM says almost nothing. The median is 2.6e-5 for early and 8.6e-6 for right fits, with a goal of 2e-4.

## What helps a fit that stopped early

The other methods of the first run, from the same start, for the 351 early fits:

| Method | Ends 0.01 or more below MIGRAD |
|---|---:|
| SciPy `least_squares`, `trf`, scaled | 314 |
| FUMILI, then MIGRAD | 296 |
| FUMILI with HESSE | 287 |
| A second call of MIGRAD | 150, and 81 of them reach the minimum |

A second MIGRAD, by what the first one reports:

| After the first MIGRAD | Fits | Solved | Gained by a second MIGRAD | Lost | Calls of the second one, relative to all first calls |
|---|---:|---:|---:|---:|---:|
| Valid, covariance accurate | 4,416 | 3,904 | 25 | 0 | 7.0 % |
| Valid, covariance not accurate | 466 | 159 | 32 | 0 | 3.7 % |
| Not valid | 205 | 14 | 2 | 0 | 1.2 % |

## What follows

- **Do not add the test of PORT to MIGRAD.** It does not separate the fits here.
- **"Valid" with a covariance that is not accurate is a warning, and the documentation should say it with these numbers.** iminuit shows the flag, but a user who only checks `Minuit.valid` does not see it.
- **A second MIGRAD only for such fits** gains 32 of the 59 fits that a second MIGRAD gains in all, for a third of the calls. It cures only 32 of the 224 early stops with the flag, so it is a small help.
- **Gauss-Newton goes on where MIGRAD stops early,** in 287 to 314 of 351 fits. FUMILI *first* loses 5 % of the fits that MIGRAD solves. FUMILI *after* a MIGRAD that is not accurate, kept only if it ends lower, cannot lose them. That experiment is done: [it gains 125 fits and loses none](../fumili-after-migrad/README.md).

## Not checked

- Why the estimate is wrong: a poor matrix from the updates, numerical derivatives in a narrow valley, or a function that is far from a parabola. The states were recorded, the matrices were not.
- Strategy 0 and 2, exact gradients, other tolerances, macOS.
- Whether the flag works as well on fits of real data. Half of the early fits are published test problems with narrow valleys.

## Programs

[trace.py](trace.py) runs MIGRAD through the harness of the first run and records the states. [early.py](early.py) applies the rule, [accurate.py](accurate.py) makes the two tables with the flag. [trace.sh](trace.sh) shows the memory guard.
