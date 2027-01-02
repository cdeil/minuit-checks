# FUMILI first, then MIGRAD: is it better than MIGRAD alone?

2 January 2027, Linux x86-64. Experiment 3 of the [literature survey](../literature/README.md#seventeen-experiments-ranked-by-expected-benefit).

The literature says that a Gauss-Newton method followed by a quasi-Newton method is the best remedy for fits that get stuck. FUMILI is the Gauss-Newton method of Minuit2, MIGRAD the quasi-Newton method. So the test is: run `fumili()`, then `migrad()`.

## Result

**No, by the [rule](rule.md) that was written down before the first fit.** The sequence solves more fits in total, with less than half of the calls. But it loses 5 % of the fits that MIGRAD solves, and 1 % was allowed.

5,087 fits of 259 problems. Solved: less than 0.01 above the best known minimum, whatever the method says.

| | Limit | A: FUMILI, then always MIGRAD | B: FUMILI, MIGRAD only if not valid | Control: MIGRAD twice |
|---|---|---:|---:|---:|
| 1. Lost, of 4,077 fits that MIGRAD solves | 1 % | **207 (5.1 %), fails** | **211 (5.2 %), fails** | 0 |
| 2. Gained | more than lost | 453 | 453 | 59 |
| 2. Problems better / worse, sign test | p < 0.01 | 74 / 37, p = 0.0006 | 74 / 38, p = 0.0009 | 23 / 0, p = 2e-7 |
| 3. Valid but not solved, MIGRAD has 819 | not more | 554 | 506 | 759 |
| 4. Median calls relative to MIGRAD | 1 | 0.43 | 0.54 | **1.16, fails** |

| Method | Solved | Valid, not solved | Gained | Lost | Calls, median |
|---|---:|---:|---:|---:|---:|
| MIGRAD | 4,077 (80.1 %) | 819 | | | 1 |
| FUMILI alone, with HESSE | 4,266 (83.9 %) | 402 | 431 | 242 | 0.54 |
| A | 4,323 (85.0 %) | 554 | 453 | 207 | 0.43 |
| B | 4,319 (84.9 %) | 506 | 453 | 211 | 0.54 |
| MIGRAD twice | 4,136 (81.3 %) | 759 | 59 | 0 | 1.16 |
| SciPy `least_squares`, `trf`, scaled | 4,384 (86.2 %) | 643 | 474 | 167 | 0.27 |

The counts of this table were made a second time from the raw records with a separate short program, and agree.

## What it means

- **The gain is real and it is not a better way to the right minimum.** Of the 453 gained fits, MIGRAD had stopped too early in 263 and was in another minimum in 125. Against these 125, the sequence loses 152 fits to another minimum. So the gain is mostly a cure for early stops of MIGRAD in narrow valleys (16 PALMER problems, LANCZOS1 to 3, Bennett5), and that is better cured in MIGRAD.
- **The gain is in the published test problems, not in the typical fits.** Corpus of typical fits: 164 gained, 135 lost, p = 0.11. Binned likelihoods: 40 gained, 39 lost.
- **MIGRAD after FUMILI adds little.** FUMILI alone solves 83.9 %, the sequence 85.0 %. In all 207 lost fits FUMILI alone fails too: MIGRAD does not get out of the place where FUMILI ended.
- **"Gauss-Newton is better far away" is not confirmed here.** Relative to the fits that MIGRAD solves, the sequence loses 1.5 % from near starts, 3.3 % from middle and 7.4 % from far starts.
- **A right result can become a wrong one that is called valid.** With A, 164 fits that MIGRAD solves end valid at a wrong place. That is the dangerous kind.
- **The errors need HESSE.** After A, 13 % of the fits have an error that is more than 10 % off, after MIGRAD 4 %. MIGRAD starts from the covariance of FUMILI, needs few steps, and so stays close to the Gauss-Newton errors.
- **The cheap safe gain is a second MIGRAD:** 59 gained, none lost, 16 % more calls. The larger one is to take the lower of MIGRAD and A from the same start: 4,530 solved (89.1 %) for 1.46 times the calls.

## The lost fits

| How the sequence A ends | Fits |
|---|---:|
| Valid, in another minimum | 152 |
| Call limit reached in MIGRAD after FUMILI | 33 |
| Valid, stopped early | 12 |
| Not valid, other reason | 9 |
| Time limit | 1 |

- **Models with peaks: 136 of 207.** A peak leaves its place, becomes very wide or as narrow as one point, or changes its sign. Example: eight Gauss peaks from a near start. FUMILI moves the peak at 65 to 85.9 with a width of 0.08 and is valid at a cost of 8,020. The minimum is 466.
- **A parameter that runs away: 66 of 207.** MGH10: (13,300, −313,000, 4.4e6) in place of (0.0023, 6,950, 370). The model is flat there, so both methods call it valid.
- **Negative predictions: 5,** all binned likelihoods without limits, see [notes on FUMILI](../fumili.md).
- `least_squares` fails in 101 of the 207 too. Half of the loss belongs to Gauss-Newton as such, half to FUMILI.

The classes follow from the names of the problems and from the end points of about 60 lost fits, not of all.

## Two results for other work

**How strict can a rule be?** MIGRAD loses 3.6 to 5.4 % of its solved fits if every start is moved by another random 10 %. `least_squares` fails the 1 % limit too (4.1 %). So a method that takes another path will hardly lose less than about 5 % on these problems. A limit of 1 % fits a change inside one method, where most fits take the same path. To compare methods, the loss has to be set against that of a shifted start.

**What the four FUMILI fixes of the [queue](../../contributions/root-queue.md) change**, on the same fits:

| | Solved without | with | Gained | Lost | Valid, not solved without | with | Calls with / without |
|---|---:|---:|---:|---:|---:|---:|---:|
| FUMILI with HESSE | 3,955 | 4,266 | 356 | 45 | 259 | 402 | 0.68 |
| FUMILI without HESSE | 3,955 | 4,266 | 356 | 45 | 398 | 566 | 0.65 |
| MIGRAD | 4,077 | 4,077 | 0 | 0 | 819 | 819 | 1.00 |

They gain most with limits. They also make more wrong results valid: 143 more with HESSE.

**Is that a problem? No: these fits now end in another minimum, where they ran to the call limit or failed before.** The four fixes one by one, FUMILI with HESSE, each row with all fixes above it:

| Fix added | Solved | Gained | Lost | Valid | Valid, not solved | Not valid before, valid and wrong now | Calls, million |
|---|---:|---:|---:|---:|---:|---:|---:|
| none | 3,955 | | | 4,074 | 259 | | 4.58 |
| `fumili-limit-curvature` | 4,180 | 264 | 39 | 4,372 | 319 | 42, all with limits | 2.90 |
| `fumili-nan-step` | 4,194 | 14 | 0 | 4,386 | 319 | 0 | 2.94 |
| `fumili-degenerate-parameters` | 4,266 | 78 | 6 | 4,592 | 400 | 79 | 3.22 |
| `fumili-stop` | 4,266 | 0 | 0 | 4,588 | 402 | 7 | 3.12 |

- Of the 42 and 79 fits that become valid and wrong, a strict fit from the end point goes lower in 1 and in 0. So they are other minima, not early stops.
- The 42 were all at the call limit before, and 29 end lower now. Of the 79, 56 end lower and 22 at the same value.
- MIGRAD is valid and wrong in 32 of the 42 and solves the other 10. Of the 79 it solves 40 and is valid and wrong in 36.
- `fumili-limit-curvature` gains most and saves a third of all calls. `fumili-degenerate-parameters` is the second, also outside of the scattering fits it was made for. `fumili-stop` changes the result of no fit here and saves 3 % of the calls.

Programs: [steps.py](steps.py), [newwrong.py](newwrong.py).

## How it was done

- **Fits:** 548 fits of the corpus of typical fits (388 least squares, 160 binned likelihoods, 230 with limits) and 514 starts of published least-squares problems with up to 24 parameters (CUTEst, Moré-Wild, FitBenchmarking), each also from 5 starts moved by a random ±10 %. The same problem in two collections counts once. A side set of 432 unbinned and template fits: MIGRAD solves all, the sequence loses 2.
- **Methods:** no gradient given. MIGRAD at strategy 1 with the retries of iminuit. A: FUMILI at strategy 0, then MIGRAD at strategy 1 from its values and covariance. B: FUMILI at strategy 1, MIGRAD only if FUMILI is not valid. Five more variants are in [tables.txt](tables.txt); none passes.
- **Calls:** every evaluation of the model, also those for derivatives and HESSE. 2000 + 1000 n calls for all stages together, and 20 s for each fit, 10 s for the published problems.
- **Versions:** iminuit branch `fumili-minimizer-2` at `6c25251a`, Minuit2 `035820a7` with the source part of `fumili-limit-curvature`, `fumili-nan-step`, `fumili-degenerate-parameters` and `fumili-stop`. Python 3.14.10, NumPy 2.5.5, SciPy 1.18.1, GCC 16.2.1.
- **Check against the existing [benchmark](../scipy/benchmark/):** `trf` has the same outcome in all 1,062 shared fits, MIGRAD in 1,055.
- **Programs:** [gn.py](gn.py) runs the fits on top of the programs of the existing benchmark, [analyse.py](analyse.py) makes [tables.txt](tables.txt), [lists.py](lists.py) lists every gained and lost fit. [build.sh](build.sh) and [run.sh](run.sh) show the build and the memory guard.

## Not checked

- Exact gradients, other strategies and tolerances, noise, more than 24 parameters, macOS.
- A FUMILI that hands over to MIGRAD before it converges. Published hybrids switch during the fit; here FUMILI always runs to its own end.
- A smaller first trust region, or a check that parameters do not run away. The lost fits suggest it. That is a guess.
- "Another minimum" means that two strict MIGRAD fits from there do not go lower. It is no proof of a minimum.
- The sign test takes problems as independent, and many are similar. With families of problems as one: 48 better, 22 worse, p = 0.003.
- 11 to 20 fits per method ended at the time limit, mostly SPECAN and FBRAIN3LS. They depend on the load of the machine.
