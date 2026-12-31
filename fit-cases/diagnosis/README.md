# Diagnosing a valid fit

The twelve small cases ask whether an apparently successful fitted result answers the stated statistical request. They use Gaussian regression with two or three free coefficients and conditional multinomial counts with one parameter. Every submitted fit in the saved replay reports a valid minimum and an accurate covariance flag. Only five workflows are sound. A sixth matches the requested point, covariance and interval despite a wrong supplied gradient.

Use these cases to test fit-diagnosis instructions or a repair helper with access to the user's data and workflow. The six open cases include two clean controls. The six held-out cases include three clean controls and introduce two-dimensional confidence regions, observation-covariance errors, missing bin integrals, and an intentionally conditional interval. A task supplies the full submitted script and statistical request. It can be understood without seeing any other case.

[Task given to each participant](TASK.md)

**Result of the trial with the skill.** 24 fresh agent sessions, half of them with the [iminuit skill](../../skills/), solved these twelve cases. Both groups solved all twelve. The sessions with the skill used 28 more model or Jacobian calls in total. So this trial gives no evidence that the skill helps. [Protocol, answers and counts](https://github.com/cdeil/minuit-checks/tree/8275e11/fit-cases/diagnosis/TRIAL.md) in the history.

## Replay

The saved replay used Python 3.14.10, NumPy 2.5.5 and iminuit 2.34.0 on macOS arm64. The paired trial also uses SciPy 1.18.1. The observations are embedded in the case scripts.

```sh
out="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/diagnosis"
export UV_CACHE_DIR="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/uv-cache"
mkdir -p "$out"
uv venv --python 3.14 "$out/env"
py="$out/env/bin/python"
uv pip install --python "$py" numpy==2.5.5 iminuit==2.34.0 scipy==1.18.1
export PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1

"$py" -m unittest -q
"$py" benchmark.py run \
  --policy as_received --policy tight_hesse --policy chi2_reset \
  --policy planted_fix --policy planted_quadratic --output "$out/replay.jsonl"
"$py" diagnosis_summary.py "$out/replay.jsonl" \
  --pair as_received tight_hesse --pair planted_fix planted_quadratic
```

[Measured aggregate and paired counts](RESULTS.md) · The replay writes per-case records to `$out/replay.jsonl`.

## Blind trial

Prepare one empty output directory per assignment, containing the common prompt and harness and just one case.

```sh
"$py" benchmark.py pack "$out/open-assignment" --split open --case fit_28
"$py" benchmark.py pack "$out/heldout-assignment" --split holdout --case fit_59
```

Give each fresh session [TASK.md](TASK.md), its case file and `challenge.py`. Give the skill-guided arm the skill in addition to those same files. Hold the model, reasoning level, budget, environment, case distribution, and scoring constant. Keep the case registry, saved answers, reference code and other case files private to the evaluator. Run each case in both arms. Freeze prompts, candidate scripts and any general repair policy before held-out evaluation. A task-solving agent receives the held-out source at evaluation time, like a user-provided debugging example.

Replay reviewed candidate scripts by case. Record unmodified answers and any manual intervention, keep labels unique across trials, and report paired costs across common complete passes.

```sh
"$py" benchmark.py run --case fit_28 --policy guided=guided.py --output "$out/guided-28.jsonl"
"$py" benchmark.py run --case fit_28 --policy plain=plain.py --output "$out/plain-28.jsonl"
"$py" diagnosis_summary.py "$out/guided-28.jsonl" "$out/plain-28.jsonl" --pair guided plain
```

The runner executes candidate Python locally. Keep participants' work in independent public packs, and execute only reviewed programs. The challenge measures responses to explicit fit-diagnosis tasks. Skill selection and confidence-interval coverage are outside this trial.

## Scoring and accounting

- The diagnosis score checks the reported cause. A false positive is an issue claimed on a clean control. A separate count records replacements of cost or gradient callbacks and changes to uncertainty settings on controls.
- The numerical score independently checks validity, coordinates, covariance, and both endpoints or the contour. The point tolerance is 0.005 reference standard deviations per free coordinate. Covariance entries may differ by 0.02 in units of the product of reference standard deviations. Endpoints must agree within 0.01 reference standard deviations and reach the target cost rise within 0.06 in likelihood-ratio units. For contours, check the cost rise at every raw vertex, the requested number of distinct vertices, angular coverage and ordering.
- The workflow audit tests objective differences in the declared error units at several feasible points. It independently checks any analytic gradient actually used, the confidence level, and the requested treatment of nuisances. A complete pass needs the diagnosis, numerics, audit, and preservation of the bounds and exact constants. The bad-gradient case illustrates why a correct fit alone can be insufficient.
- A strict combined budget guards low-level model and model-Jacobian invocations. The measured counts show objective callbacks, gradient callbacks, model invocations, and Jacobian invocations separately. One analytic WLS gradient callback here calls the model and the model Jacobian. Numerical differentiation goes through the instrumented objective. Reproduction, diagnostic probes, retries, HESSE, and uncertainty computation are included and listed by phase. The independent audit's model calls are listed separately in the JSONL and have no impact on the candidate's budget.
- The Gaussian oracle uses eigendecomposition and SVD to solve the full problem and derives profiled and conditional intervals from the covariance blocks. The multinomial oracle reparameterizes the slope to yield a strictly convex scalar problem, bisects the score for the optimum, derives the observed curvature, and bisects the two likelihood-ratio crossings. Both references avoid the submitted callbacks. Tests check their profile values using direct integrals or an independently solved conditional normal equation.

## Measured controls and faults

The unchanged and tighter-MIGRAD-plus-HESSE baselines each passed five of twelve cases. On the five shared successes, tightening and recomputing the covariance increased model and model-Jacobian calls from 899 to 1,888. The policy that applies `errordef=1` everywhere and releases interval-only fixed parameters incorrectly changed four of the five healthy workflows.

| Case | Finding | Independent check |
|---|---|---|
| `fit_28` | Error definition is twice the correct value for half chi-square | Slope interval [0.46287, 0.91880] instead of [0.52964, 0.85203] |
| `fit_31` | Slope derivative has the wrong sign | Correct final fit in the replay, despite a failed derivative check |
| `fit_46` | The slope interval fixes the offset | Interval [0.58369, 0.79798] instead of [0.52964, 0.85203] |
| `fit_62` | Likelihood normalization uses the acquisition range | Shape estimate 0.10193 instead of 0.21941 |
| `fit_24` | The joint-confidence factor enters twice | Contour at Δχ² = 21.20759 instead of 4.60517 |
| `fit_37` | The fit treats correlated observations as independent | Slope 0.49615 instead of 0.43029 |
| `fit_59` | Bin densities are treated as integrated probabilities | Shape estimate 0.50487 instead of 0.28191 |
| `fit_92` | Correct conditional interval and full-fit covariance | Conditional slope interval [0.23733, 0.62325] with offset held at its fitted value |

Two positive controls know the planted fault and replay its correction. Both pass all twelve cases. Calculating the exact Gaussian regions from the corrected fit covariance reduced total model and Jacobian work from 2,972 calls to 2,208 while retaining all passes. The largest saving was the incorrect joint-confidence example, from 1,350 to 730 across reproduction and correction. The cases support that comparison because the independent references validate the same requested results. See the [independent guided and plain submissions](https://github.com/cdeil/minuit-checks/blob/8275e11/fit-cases/diagnosis/TRIAL.md) for a comparison without the answer key.
