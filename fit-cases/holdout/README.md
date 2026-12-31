# Standalone nonlinear fit holdout

This holdout adds 89 deterministic cases in nine families, with 1 to 100 parameters. It uses short analytic models and simulated observations. The case names, starts, tolerances and targets were frozen after checking their mathematical construction and before comparing recovery methods. Multiple starts of one dataset and matched changes to its implementation are paired cases. The pass counts describe this collection.

A pass requires a valid Minuit result, a feasible returned point and an independently scored objective within the case tolerance. The resolution cases also check the parameter coordinates. Frequency aliases and swapped decay components can attain the same minimum and pass on objective alone. [Shared scoring and counters](../run.py)

## Replay

Run from `fit-cases/` with an environment containing iminuit, NumPy, SciPy and pytest. The baseline uses the fixture's initial values, steps, limits, fixed coordinates, error definition and precision. `once` runs one MIGRAD pass with `iterate=1, use_simplex=False`. `default` uses `migrad()` with the ordinary Python retry sequence. `--with-gradient` adds a single pass with the supplied analytical gradient for the 60 eligible cases.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fits-holdout
mkdir -p "$out"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m pytest -p no:cacheprovider holdout/test_holdout.py
python -m holdout.baseline --budgets 300 1500 10000 --with-gradient --output "$out/baseline.jsonl"
```

Use the case generator with the existing driver by calling `drive(case, name, solve, budget)` for each `case` from `holdout.fixtures.suite()`. Fixture SHA-256 is `2b00e26ca7c8dfeaec419a3cc4d623f3125f8f70d28e7bfd78e6ec1b12a9e6d8`. [Fixtures](fixtures.py) · [Baseline runner](baseline.py) · [Oracle and accounting tests](test_holdout.py) · [Recovery driver](../drive.py)

## Reference minima

The oscillation, double-decay and dose-response families use paired observations at each input. A specified model prediction $m_*$ receives opposite simulated errors $e$ and $-e$. At any prediction $m$, their total squared residual is $2\lVert m-m_*\rVert^2 + 2\lVert e\rVert^2$. The supplied feasible parameters attain this global lower bound. Centered pairs provide noisy readings with known means by construction.

| Family | Cases | Reference and challenge |
|---|---:|---|
| Oscillation | 12 | Fit a sinusoid with unknown frequency, offset and two quadrature coefficients. Distant and zero-amplitude starts probe competing frequency basins. For integer sample times, `frequency → 1 - frequency` and `sine → -sine` preserve predictions exactly on the alias cases. |
| Double decay | 12 | Fit two positive amplitudes and two rates to sampled exponential decays. Equal initial rates make the components indistinguishable at the start. Other starts include a zero amplitude, a zero rate and swapped component labels. Swapping both rates and amplitudes preserves every prediction. |
| Dose response | 8 | Fit a four-parameter sigmoid with a positive midpoint and slope. The midpoint appears in units spanning twelve powers of ten. Paired starts isolate the effect of using the same numeric midpoint step across those units. Saturated starts have weak sensitivity to parts of the curve. |
| Binomial power | 12 | Two groups have log odds `base` and `base + intensity²`, with nonnegative intensity. When the observed rates satisfy their ordering, both observed rates give the optimum. Otherwise the constrained fit pools the groups at total successes divided by total trials. The binomial objective is strictly convex in the two finite log odds. |
| Survival | 8 | Repeated independent exponential lifetimes are right-censored at a common cutoff. The likelihood depends on the number of events $d$ and total exposure $T$, with MLE $d/T$. A zero-event sample has rate zero at the physical boundary. Some starts use both a high initial rate and a small step. |
| Multinomial | 8 | Uneven simulated category counts include one baseline count per category. Probabilities are fitted by normalized exponentials. With the last logit fixed to zero, the exact optimum has logit $\log(c_i/c_{\mathrm{last}})$ in normalized units. Plain and scaled cases share counts and starting logits. |
| Coupled channels | 9 | Two Poisson means are `a` and `a + contrast`. Each observed count is its unconstrained MLE, and their inverse coordinate map is feasible. A negative mean gives an infinite objective. An empty second channel reaches a tilted boundary that intersects the fit box. |
| Chained calibration | 8 | Increasing softplus responses overlap with their neighbors. The lower triangular map has diagonal one, so equality of predictions recovers the transformed levels uniquely. The generated inputs attain zero residual. The mixed configuration combines a larger overlap with a wide range of coordinate units. |
| Resolution | 12 | Matched logarithmic response calculations use either `log1p` or `log(1 + x)` for small signals. Each implementation generates its own exact reading at the same coordinate, so both have a zero target. Three matched float32 curved valleys add an objective offset after summing squared residuals. The known parameter coordinates distinguish an accurate fit from a rounded plateau. |

## Baseline measurements

These runs used macOS arm64, Python 3.14.10, iminuit 2.34.0, NumPy 2.5.5 and SciPy 1.18.1. The callback cap includes objective and explicit gradient evaluations. Function probes for numerical derivatives count as objective calls. The returned objective is independently evaluated once for each finite feasible result and reported separately. Completed fits agreed with iminuit's native callback counters.

| Budget | Method | Eligible | Pass | Valid | Exhausted | Total objective calls | Total gradient calls |
|---:|---|---:|---:|---:|---:|---:|---:|
| 300 | Once | 89 | 56 | 67 | 15 | 10,642 | 0 |
| 300 | Default | 89 | 57 | 68 | 21 | 12,216 | 0 |
| 300 | Once with gradient | 60 | 40 | 49 | 11 | 7,171 | 559 |
| 1,500 | Once | 89 | 62 | 74 | 8 | 22,429 | 0 |
| 1,500 | Default | 89 | 63 | 75 | 8 | 25,573 | 0 |
| 1,500 | Once with gradient | 60 | 48 | 57 | 3 | 12,268 | 851 |
| 10,000 | Once | 89 | 67 | 79 | 3 | 63,244 | 0 |
| 10,000 | Default | 89 | 68 | 80 | 3 | 66,388 | 0 |
| 10,000 | Once with gradient | 60 | 50 | 59 | 1 | 25,827 | 854 |

Default retries gained `resolution/f32-11/offset` at all three caps. Its one-pass and default fits used 62 and 218 calls. At 10,000 calls the single pass reported 12 valid results that missed the reference. For example, `oscillation/23/far` returned a valid fit after 110 calls with RSS 25.13235 against a global target of 0.50949. `coupled-channels/6-0/wall` reached its objective criterion after 75 calls with an invalid status and 27 nonfinite callback values during the fit.

On the same 60 gradient-eligible cases, the numerical single pass scored 37, 43 and 48 passes at the three caps. Supplying the gradient gained 3, 5 and 2 passes respectively with no losses. Both gains at 10,000 calls came from 100-category multinomial fits. The median gradient-supplied to numerical callback ratio was 0.73 among cases that both methods passed at that cap. Frequency basin misses persisted with the exact gradient.
