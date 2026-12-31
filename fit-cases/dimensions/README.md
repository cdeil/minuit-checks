# Fits in 1 to 100 parameters with a known answer

122 small fits with an independent minimum, covariance and profile interval, run with 24 ways to use iminuit 2.34.0 on macOS arm64 and Linux x86-64. The question is when a fit reports success and is wrong, and which next step is worth its calls.

[All tables](results.md) · [Outcome of every fit](cases.tsv) · [The cases](cases.py) · [A second blinded trial built from these failures](../diagnosis-2/TRIAL.md)

## What to take away

1. **On 117 cases with a minimum the default fit finds it 87 times on macOS and 86 on Linux.** In 13 cases it reports a valid but wrong point. Eleven of those also carry the accurate flag. In another 7 it is at the right point and not valid.
2. **If a fit is not valid, call `migrad()` again.** It costs 8 to 10% more calls over the whole set, repairs 7 to 8 fits and loses none. That is more than SIMPLEX, strategy 2, new steps or four more starts achieve on the same fits, at about a third of their cost. The first call often stopped at its default call limit.
3. **With 100 parameters run HESSE before quoting errors.** MIGRAD reports errors that are up to 41% too small with the accurate flag set. HESSE repairs them for 1.7 to 4 times the calls of the fit alone.
4. **Return `+inf`, or set limits, where the cost is not defined.** After a NaN, MIGRAD moves to NaN coordinates and can spend all its calls there. With `+inf` all six cases succeed. With NaN three do.
5. **Check the errors by moving one error away.** At most 20 calls find 8 of the 18 valid fits with a wrong or missing minimum, and all fits whose Hessian vanishes. There was no false alarm on the 71 good fits.
6. **No flag or local check finds a second basin.** That takes other starts, and those nearly triple the calls.

## Which dimensions were missing

| Parameters | 1 | 2 | 3 | 4 to 9 | 10 | 12 to 40 except 20 | 20 | 100 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Existing cases | 51 | 110 | 87 | 60 | 41 | 8 | 41 | 45 | 449 |
| Added here | 18 | 22 | 23 | 0 | 22 | 0 | 19 | 18 | 122 |
| Together | 69 | 132 | 110 | 60 | 63 | 8 | 60 | 63 | 571 |

The older cases with 10 or more parameters are mostly test functions with a minimum value of zero, and their targets cover the minimum only. The new ones add likelihoods with many nuisance parameters, active limits, finite precision and a reference for the errors and intervals.

## Valid, and wrong

These are candidates for a bug report or a note in the documentation. "Rise" is the distance from the minimum in error definitions.

- **`correlated`**, equal correlations. The fit stops on the floor of a narrow valley 1.5 errors from the minimum and reports errors 140 to 440 times too small. It is common. See the [table below](#a-common-uncertainty).
- **`separable/1` to `separable/3`**, a logistic fit of separated classes. No minimum exists. The fit is valid and accurate, with errors about 20 to 150 times as large as the values.
- **`chain/100`**, a smooth log-rate. The minimum is right, the errors are 12 to 41% too small and flagged accurate. `logistic/100` shows the same with 9 to 13%.
- **`weak`**, two constants known through their sum. The errors are 4,500 times too small. The first fit says so through the accurate flag. **A second `migrad()` sets the flag to true and leaves the errors as they were.**
- **`noisy/2`**, noise of 0.001 on a parabola. On macOS the fit stops at a rise of 0.58, valid and accurate, with errors 10,000 times too small. On Linux the same fit is not valid.
- **`single/2` and `single/10`**, a sum in float32. On macOS the point is right, the errors are up to 33% too small and flagged accurate. Linux behaves differently in both.
- **`wells`, `frequency`, `cauchy/1` and `peaks-far`**, starts in another basin or on a plateau. All flags are good because the local solution is.

`nonfinite` and `peaks-far/3` belong on the list for another reason. MIGRAD calls the cost with NaN as a parameter value, 120 times for one parameter and 5,592 times for twenty.

MINOS did better. At a correct minimum, about 300 of 320 endpoints were within 5% of the reference and **every wrong one was marked invalid**. An invalid endpoint still has a number, the HESSE error. `mncontour` returned no points at all for four or five fits and never a wrong contour with the full number of points.

### A common uncertainty

[common.py](common.py) fits a parabola with unit errors and correlation ρ for 50 random centres. It counts fits that are valid with a rise above 0.01.

| Parameters | 1 − ρ | Method | Valid and wrong, macOS / Linux | Also accurate | Median error, exact is 1 |
|---:|---:|---|---:|---:|---:|
| 10 | 1e-6 | default | 1 / 3 of 50 | 0 / 0 | 0.010 |
| 20 | 1e-6 | default | 47 / 43 | 24 / 19 | 0.007 |
| 20 | 1e-6 | strategy 2 | 29 / 30 | 15 / 13 | 0.007 |
| 20 | 1e-6 | analytic gradient | 41 / 25 | 0 / 0 | 0.007 |
| 20 | 1e-6 | default, twice | 0 / 0 | 0 / 0 | |
| 50 | 1e-5 | default | 9 / 8 | 9 / 8 | 0.007 / 0.008 |
| 50 | 1e-6 | default | 50 / 50 | 26 / 26 | 0.005 |
| 50 | 1e-6 | default, twice | 34 / 34 | 14 / 18 | 0.005 |

There were none with 2 or 5 parameters, or at 1e-3 and 1e-4. With two parameters it starts at 1 − ρ = 1e-7. The condition number is then near 2·10⁷ as it is for 20 parameters at 1e-6. This is about where Minuit2 starts to change the covariance to keep it positive definite, but the cause has not been traced.

## Is a second attempt worth it?

Gains and losses compare each follow-up with the default fit on the 117 cases. A fit counts if it is valid and at the minimum. The follow-up runs only when the first fit is not valid. macOS comes first where the machines differ.

| Follow-up | Gained | Lost | Extra calls | Remark |
|---|---:|---:|---:|---|
| `migrad()` again | 8 / 7 | 0 | 8% / 10% | Best value. Can hide a bad covariance, see `weak`. |
| `hesse()` | 4 | 0 | 4% | Repairs fits whose only fault is the covariance. |
| `hesse()`, then `migrad()` | 7 / 6 | 0 | 12% / 13% | No better than `migrad()` alone. |
| L-BFGS-B or BFGS from SciPy | 7 / 8 | 0 | 9% / 10% | Run on every fit it spoils seven sets of errors. |
| Measured precision, then a new fit | 5 / 7 | 0 | 16% | The only one that repairs errors of noisy costs. |
| Tolerance 0.001 | 5 | 0 | 18% | |
| New coordinates from the covariance | 5 / 1 | 0 | 17% / 18% | Run on every fit it repairs eight sets of errors. |
| SIMPLEX, then `migrad()` | 5 | 0 | 28% | |
| Steps from the curvature | 4 | 0 | 27% / 28% | |
| Strategy 2 | 4 | 0 | 28% / 29% | |
| Four more starts | 5 / 4 | 0 | 42% | On every fit it gains 11 / 9, loses 3 and costs 190% / 187%. |

The three losses are 100-parameter fits that ran out of the 100,000 calls allowed per case. Keep the first result and none is lost.

Choices for the first fit, with calls relative to the default on fits that both find:

- An **analytic gradient** finds 95 / 96 at 0.90 of the calls. With strategy 0 it needs a third of the calls and leaves 21 to 22 valid wrong results.
- **Strategy 0** is not safe when parameters are correlated. It returns 20 / 19 valid wrong results, against 13 for the default on macOS.
- **SIMPLEX first** gains three but costs 1.74 times the calls. With 100 parameters it finds 11 / 12 against 13, for a median of about 50,000 calls against 7,500.
- **`Minuit.scipy()` without a gradient** finds 73 / 72. It fails on every case with parameters near 1e-9, a large offset or float32 because SciPy's derivative step suits none of them. It says so through the valid flag. With a gradient it finds 90.

### The checked sequence, and a warning about it

[workflow.py](workflow.py) combines the lessons. It replaces NaN by `+inf`, measures the noise, repeats a failed fit, runs HESSE, checks the rise and refits in new coordinates if the check fails. It finds 96 / 97 of 117 minima and has all errors within 10% in 87 / 89 of them, against 71 / 72. It uses 1.65 times the calls. It was written after looking at these cases, so that comparison flatters it.

The 449 older cases are a fairer test. There it gains 24 / 25 fits, loses none and costs 1.40 times the calls. **Simply running `migrad()` twice gains 52 / 53, loses 2 / 3 and costs 1.22 times.** The targets in that collection are much tighter than a typical statistical error, and a second pass polishes the point. For finding a minimum to high accuracy the plain repeat wins. The other steps are for the errors, which the older cases do not score.

## The families

| Family | Sizes | Difficulty | Reference |
|---|---|---|---|
| `control`, `wide`, `offset`, `noisy` | 1 to 100 | The same parabola as it is, with limits at ±10⁶, plus 10¹¹, plus noise | Closed form |
| `lifetime` | 1 | Asymmetric interval | Closed-form minimum |
| `correlated`, `weak` | 2 to 100 | Condition numbers up to 10¹⁰ | Closed form |
| `tiny` | 1 to 100 | Errors of 10⁻⁹ and a first step of 0.1 | Closed form |
| `logistic` | 2 to 100 | Units from 10⁻⁴ to 10⁴ | Numerical |
| `separable` | 1 to 20 | No minimum | Known |
| `funnel`, `twist` | 2 to 100 | Curvature changes on the way. MINOS gives +5 where HESSE gives 0.1 | Closed-form minimum |
| `quartic` | 1 to 100 | The Hessian vanishes | Closed-form minimum |
| `edge`, `onoff`, `templates` | 1 to 100 | Active and nearly active limits, many nuisance parameters | Numerical, `onoff` also from a scalar profile |
| `nonfinite` | 1 to 100 | NaN for negative rates | Numerical |
| `single` | 1 to 100 | Thousands of terms added in float32 | Linear least squares |
| `chain` | 2 to 100 | Neighbours tied together | Numerical |
| `student`, `cauchy` | 1 to 100 | Heavy tails | Numerical |
| `wells`, `frequency`, `peaks` | 1 to 10 | Several basins, plateaus | Known basin, polished |

The steps are iminuit's defaults, 1% of the start or 0.1 for a start at zero. Seeds are fixed.

## How the answers were obtained

[reference.py](reference.py) uses L-BFGS-B from several starts, then Newton steps with the analytic gradient and an active set. Profile endpoints come from a root search with all other parameters refitted from four starts. It contains no MINUIT code. The [tests](test_dimensions.py) check every case with up to three parameters in 40-digit arithmetic, all gradients, the closed forms, and the on-off intervals up to 100 parameters with a scalar profile.

## Scoring

- **Found**: valid, and the cost without noise or rounding is within 0.01 error definitions of the reference.
- **Failed**: neither valid nor at the minimum.
- **Errors within 10%**: from the covariance matrix, for every parameter that no limit fixes. `Minuit.errors` can differ from that for a parameter within a few errors of a limit.
- **Interval**: parameters 0 and 1. An endpoint is right within 5% of the half-width. A contour is right if all 12 points rise by the requested amount within 10% and its extent agrees within 5%.
- Every call from the minimizer counts, including failed attempts, noise probes and curvature probes. The rise check, MINOS and contours are counted separately.

The cases were chosen to be difficult. The counts compare methods on this set and are no estimate of failure rates in practice. Fits near a stopping threshold can change with the platform. The [results](results.md) list every outcome that did.

## Repeat it

```sh
out="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-dimensions"
mkdir -p "$out"
uv venv --python 3.14 "$out/env"
uv pip install --python "$out/env/bin/python" iminuit==2.34.0 numpy==2.5.5 scipy==1.18.1 mpmath==1.4.1 pytest==9.2.0
. "$out/env/bin/activate"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m pytest -q -p no:cacheprovider test_dimensions.py
python run.py --cases '*/3' --methods default then-again --output "$out/small.jsonl"
python run.py --output "$out/macos.jsonl"
python workflow.py --output "$out/older-macos.jsonl"
python common.py
```

The full comparison takes about a minute with six processes. Run the same on a second machine, copy its two files over and build the tables.

```sh
python summarize.py "$out/macos.jsonl" "$out/linux.jsonl" "$out/older-macos.jsonl" "$out/older-linux.jsonl"
```

`python reference.py` recomputes [reference.json](reference.json) in about two minutes.
