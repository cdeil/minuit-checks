# Which recovery rules generalize?

We tried five short rules after seeing the [first policy trial](../../skills/evaluation/results.md). A separate author supplied [89 additional cases](../holdout/README.md). The five rules were frozen before seeing the new cases. The six programs from the first trial were used unchanged. [Input hashes](frozen.sha256) · [All results](results.md)

**A least-squares warm start helps on many fits, yet can send MIGRAD to a different local minimum.** The strongest rule on the original sample, [structured](structured.py), increased the pass count from 237 to 359 on 450 case and budget pairs, with zero losses on both machines. It used 223,834 calls instead of 278,721 on macOS. On the new sample it improved 28 pairs and lost three. Those three losses are one objective at three budgets. The best starting method depends on the problem.

## The smallest useful failure

Run in `fit-cases/`. The [oscillation model](../holdout/fixtures.py) fits a sinusoid from zero initial amplitude. The paired simulated errors guarantee a known residual sum of squares. A frequency near 0.307 attains the reference. The data need no download.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-policy
mkdir -p "$out"
uv run --python 3.14 drive.py experiments/structured.py experiments/derivative.py \
    --suite holdout --cases holdout/oscillation/32/zero --budgets 300 --output "$out/oscillation.jsonl"
```

| Method | Frequency | Residual sum of squares | FCN | Grad | Outcome |
|---|---:|---:|---:|---:|---|
| Target | 0.307 | 0.931896 | | | |
| One MIGRAD pass | 0.306988 | 0.931924 | 235 | 0 | Pass |
| MIGRAD with gradient | 0.306998 | 0.931900 | 112 | 18 | Pass |
| Least squares, then MIGRAD with gradient | 0.231004 | 34.624532 | 255 | 1 | Valid, misses target |

The third method spends 194 residual-vector calls and 61 objective calls. Its Minuit refinement stays in the wrong basin. A retry triggered only by a bad status never sees the problem. A useful countercheck is to keep the original start and compare the two results when the budget permits it.

## Other trade-offs

| Rule | What it does | What to watch |
|---|---|---|
| [retry](retry.py) | Regular `migrad()`, including the built-in retry policy | Three additional passes per sample, counting the budgets separately. |
| [derivative](derivative.py) | Supply an available analytical gradient for one pass | On the holdout, ten gains, zero losses, 51,958 total calls versus 96,315. Two losses on the first macOS sample. |
| [strict](strict.py) | Also tighten the tolerance unless a precision is declared | Ten losses on the original sample, zero on the holdout. Precision information is incomplete on some cases. |
| [first](first.py) | Preserve an ordinary one-pass result before trying to improve accuracy | No losses on either machine in either sample. The median extra cost on shared passes is substantial. |
| [structured](structured.py) | Reserve a Minuit check and use least squares first when feasible. Otherwise use gradients and selective tightening | Its three holdout losses all come from the example above. |

The policy starting with one ordinary pass is an informative control. It reaches 320 of 450 and 206 of 267 targets, with median call ratios 1.414 and 1.764 on shared passes. Retaining an accepted result helps if a follow-up fails. An inaccurate alternative with a slightly lower objective can still replace the original result, for instance on rounded functions scored by parameter accuracy.

Three independent [policies written with the skill](../../skills/README.md) passed 217, 211 and 216 of the 267 new pairs. The three without it passed 220, 217 and 210. **There is no clear advantage for the skill in these trials.** The six programs were written without access to any test cases. The five additional rules were informed by the first trial. Neither trial establishes which advice, if any, caused a difference. All budgets share the same starts and many cases are deliberately related.

## Protocol

The original 150 cases are 90 fixed examples including 54 NIST starts, plus 60 generated fits from seeds 11, 97 and 101. The holdout has nine different families. Budgets are 300, 1,500 and 10,000 calls. The [driver](../drive.py) starts each method from the specified point. The policies see bounds, steps, fixed coordinates, declared precision, error definition and the availability of gradients and residuals. The driver enforces one total budget across all attempts. It selects the lowest finite objective among valid Minuit fits, reports a failed candidate separately if needed and checks the selected point independently. That final validation call is recorded separately. A SciPy fit can provide a starting point for Minuit. It cannot itself earn a pass in this comparison.

One FCN is a complete objective or residual evaluation. One analytic gradient also costs one, independent of how expensive it is internally. All numerical differentiation calls and all failed attempts count. A pass needs both a valid status and the [case target](../README.md#cases-and-targets). Higher budgets can change a policy's decision about which solver to use first. Compare pass sets and paired costs, not just totals.

The recorded runs used Python 3.14.10 on macOS arm64 and 3.14.8 on Linux x86-64, both with iminuit 2.34.0, NumPy 2.5.5 and SciPy 1.18.1. All policies on each machine received identical starting vectors. Transcendental functions in the second generator produce minor differences across machines, at most `2.51e-15` after division by `max(1, |start|)`. Holdout pass sets matched between machines for every policy. A few pass sets on the original cases differed.

## Reproduce

Run from `fit-cases/` with the [test environment](../README.md). The original records stay in scratch. The [publisher](../publish.py) checks budgets, callback subtotals, native Minuit counts, selected attempts, targets, duplicate records and completeness. The browser data contain the first machine's results.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/fit-policy
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
shasum -a 256 -c experiments/frozen.sha256
python -m pytest -q -p no:cacheprovider
for suite in main holdout; do
    python drive.py --suite "$suite" experiments/*.py ../skills/evaluation/policies/*.py \
        --output "$out/$suite-all.jsonl"
done
python publish.py "$out" --output "$out/scores.json"
python ../skills/evaluation/report.py "$out/holdout-all.jsonl"
```

For the cross-platform table, set `second` to the directory containing the other pair of JSONL files. Run `python publish.py "$out" --other "$second" --output "$out/scores.json" > "$out/results.md"`. Only use trusted local Python policies.
