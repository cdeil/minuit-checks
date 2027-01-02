# FUMILI after a MIGRAD fit that is not accurate

2 January 2027, Linux x86-64. The experiment that [early stops](../early-stops/README.md) pointed to.

A MIGRAD fit that is valid with a covariance that is not accurate is wrong in two of three cases, and half of these fits stopped early. Gauss-Newton ends lower in most of them. FUMILI *first* loses 5 % of the fits that MIGRAD solves ([result](../fumili-then-migrad/README.md)). So the test here is FUMILI *after* MIGRAD, only for such fits, and kept only if it is better.

## Result

**It passes its [rule](rule.md): 125 fits gained, none lost, 6 % more calls.** The rule was written before the run. The gain is almost all in published test problems with a narrow valley. In the typical fits it is 10 of 3,288.

The 5,087 fits of the first run. MIGRAD at strategy 1 with the retries of iminuit. If the fit is valid and not accurate, `fumili()` starts from its values and errors with its own default call limit. Its result replaces that of MIGRAD only if it is valid and lower.

| | MIGRAD alone | With FUMILI after it | A second MIGRAD for every fit |
|---|---:|---:|---:|
| Solved | 4,077 (80.1 %) | 4,202 (82.6 %) | 4,136 (81.3 %) |
| Gained / lost | | 125 / 0 | 59 / 0 |
| Problems better / worse, sign test | | 31 / 0, p = 9e-10 | 26 / 0 |
| Valid but not solved | 819 | 694 | 759 |
| All calls, relative to MIGRAD | 1 | 1.060 | 1.119 |
| Fits with a second stage | | 466 | 4,977 |
| Valid before and not valid after | | 0 | |

| The rule | Limit | Result |
|---|---|---|
| 1. Fits lost | none | 0 |
| 2. Gained, against a second MIGRAD under the same condition | at least twice as many, p < 0.01 | 125 against 4 |
| 3. Valid but not solved | not more | 694, before 819 |
| 4. All calls | at most 10 % more | 6.0 % more |
| 5. Valid before, not valid after | none | 0 |

- **Where the gain is:** 115 of 1,799 published fits and 10 of 3,288 typical fits. 122 are sums of squares, 3 binned likelihoods. By problem: eight PALMER problems from all 7 starts, WATSON with 12 parameters, MGH09, COOLHANS, LSC2, brown-almost-linear.
- **By class of the MIGRAD fit:** of the 224 that stopped early, 122 are solved now. Of the 83 in another minimum, 3. The 159 that were right stay right, and 102 of them get the slightly lower value of FUMILI.
- **The flag stays.** Of the 284 kept FUMILI results only 45 have an accurate covariance. The fit is better, and it still says that its errors cannot be trusted.
- **Also if MIGRAD is not valid?** FUMILI then runs for 95 more fits and gains 2. Not worth it.

## The first run, and why there were two

The first form ran FUMILI with the call limit of the harness (2000 + 1000 n) and kept every lower result.

| | First form | Second form |
|---|---:|---:|
| Gained / lost | 185 / 0 | 125 / 0 |
| Valid but not solved | 613 | 694 |
| All calls, relative to MIGRAD | 1.163 | 1.060 |
| Valid before, not valid after | 34, and 6 of them were right | 0 |

It failed condition 4. 52 FUMILI runs that reached the call limit made 56 % of the extra calls. And a lower result was kept also from a FUMILI that was not valid. The second form changed both, and its rule was added before it ran. No third form was tried. Of the 60 fits between the two forms, 7 were gained from a FUMILI that is not valid, and the others need more calls than the default limit of FUMILI.

## What "not accurate" means here: a flat direction, not a saddle

In all 466 fits the matrix of HESSE was not positive definite and was forced to be. That could mean a saddle: a direction in which the function curves downwards. Then a step along that direction would help. A prototype measured the second derivatives with differences and searched along the lowest direction ([rule](rule-escape.md), [program](escape.py)).

| MIGRAD fit | Fits | A direction that curves downwards | Lowest curvature is zero within the noise | Solved after the step |
|---|---:|---:|---:|---:|
| Right | 159 | 25 | 132 | |
| Stopped early | 224 | 18 | 206 | 1 |
| Other minimum | 83 | 18 | 64 | 1 |

**It gains 2 fits, so the idea is dropped.** 402 of the 466 fits have a direction without curvature: a valley whose floor is flat within the accuracy of the differences. The estimated distance to the minimum is meaningless along it, which is why MIGRAD stops, and why a Gauss-Newton step with damping goes on.

## What follows

- **For iminuit, once `Minuit.fumili` exists:** a documented recipe, or a step inside `migrad()`, for cost functions that FUMILI can use. The open point is whether 10 typical fits of 3,288 are worth a new behaviour. It is logged as a decision.
- **The recipe today:** if `m.valid` and not `m.accurate`, run a least-squares method from the result and keep it if it is lower.
- **Not a change for Minuit2:** FUMILI needs the single terms of the sum, which MIGRAD does not have.

## Not checked

- FUMILI without the four fixes of the [queue](../../contributions/root-queue.md). This run uses them.
- Strategy 0 and 2, exact gradients, unbinned likelihoods, macOS.
- Whether the errors after FUMILI are better. Only 8 fits allow the comparison.
- A call limit between the two forms.

## Programs

[after.py](after.py) and [after2.py](after2.py) are the two forms, [judge.py](judge.py) makes the tables: [first form](after.txt), [second form](after2.txt), [prototype](escape.txt). They run on the harness of [FUMILI first, then MIGRAD](../fumili-then-migrad/README.md).
