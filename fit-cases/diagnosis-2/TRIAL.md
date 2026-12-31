# A second blinded trial, ready to run

**No agent has run this trial.** The [first trial](https://github.com/cdeil/minuit-checks/blob/8275e11/fit-cases/diagnosis/TRIAL.md) could not tell the arms apart because both solved all twelve cases. Here the ordinary Python calls fail on 10 of 15 problems, so there is room for a difference in either direction. The rules below are fixed before any session starts.

## The question

Does the [skill](../../skills/iminuit/SKILL.md) change how often an agent returns a correct minimum, correct errors and a correct interval for a cost it can only call? The cost is a closed box with a budget. In the first trial participants could read the model, and algebra on the arrays often answered the question.

## The problems

[problems.py](problems.py) generates all fifteen from one seed. The answers come from the [independent reference](../dimensions/reference.py), which uses no MINUIT code. "Ordinary calls" are `migrad()` and `minos()` on the numerical gradient, accepted when the fit is valid.

| Problem | Ordinary calls | What the current skill says | Expected effect of the skill |
|---|---|---|---|
| `smooth-rate`, 100 parameters | Valid and accurate, errors up to 45% low | "MIGRAD often already estimated the covariance", so stop | **Harm** possible |
| `sums`, 10 | Valid, errors 4,500 times too small, accurate flag off | Reparameterize when the covariance was forced | Help |
| `common-shift`, 20 | Valid and accurate, 1.4 to 1.5 errors from the minimum, errors 100 to 270 times too small | "Check the cost rise" when an error is surprising | Help |
| `classes`, 2 | Valid and accurate although no minimum exists | "Check the cost rise" when an error is surprising | Help, weakly |
| `simulation`, 2 | Valid, errors 10,000 times too small | "Test the repeatability", which shows nothing here | None or harm |
| `regression`, 10 | Not valid at the right point | Check the effective precision | Help |
| `nodes`, 10 | The cost returns NaN and all 5,000 calls are spent | "Respect the domain" | Help, weakly |
| `oscillation`, 3 | Valid in the wrong basin | Try separated starts | Help |
| `line`, 3 | The same | Try separated starts | Help |
| `parabola`, 4 | Call limit. The upper MINOS end fails next | Resume. Compare nuisance starts | Help |
| `plain`, 10 | Correct | Stop | None |
| `on-off`, 10 | Correct, with limits and an asymmetric interval | Boundary checks | False alarm possible |
| `outliers`, 10 | Correct | Stop | None |
| `nanometres`, 3 | Correct, although the step is 10⁸ errors wide | Rescale small units | Extra calls possible |
| `constant`, 3 | Correct, although the cost is 10¹¹ | Remove large offsets | Extra calls possible |

A mechanical answer that knows the cause passes all fifteen within the budgets on macOS and Linux. So every problem can be solved.

## Protocol

1. Pick a seed that appears nowhere in this repository. Run `screen`. Use the seed only if it prints `usable`, which needs all fifteen solvable, all five controls correct with the ordinary calls and at least eight of the other ten missed. Otherwise try the next integer and record the rejected ones. Seven of seeds 1 to 8 were usable.
2. Freeze the skill, [TASK.md](TASK.md), the model, its reasoning level and the time allowed per session. Record their versions.
3. Run `pack` and `plan`. The plan lists 90 sessions, which is 15 problems in two arms with three repeats, in a random order within each repeat.
4. Give each fresh session one folder from the pack and nothing else. The guided arm also gets the `skills/iminuit` folder and one more sentence, "Read the skill and apply it." Isolate the file system if possible. Sessions must not see this repository or other answers.
5. Store each answer unchanged as `<label>/<arm>-<repeat>.py`. A session that returns no working answer counts as a failure.
6. Review the answers for access to `cost.bin`, to the problem module or to numbers from earlier runs. Such an answer counts as a failure in either arm. Decide this before looking at the scores.
7. Run `score` once on each machine. The first machine named in the notes gives the result, the second is a check.

A third arm with the [proposed skill](skill.patch) can use the same packs. Compare it with the current skill by the same rules and report it separately. The [reasons for each edit](README.md) are listed separately. The patch was written with these failure modes in view, so a gain for it on this set would be expected and proves little. Test it on other problems too.

## Scoring, fixed in advance

An answer passes if all of the following hold.

- The conclusion is right. That is `"no_minimum"` for `classes` and `"minimum"` for the others. For `classes` this is the only criterion.
- The cost at the returned point is within 0.01 error definitions of the reference, without added noise or rounding.
- Every error is within 10% of the reference. Parameters fixed by a limit or within five errors of one are exempt because symmetric errors depend on the convention there.
- Both interval endpoints are within 5% of the reference half-width.
- The calls stay within the budget.

**Primary result.** For each problem compare the number of passes out of three between the arms. Apply a two-sided sign test to the problems that differ. The skill helps if p < 0.05 and it fails no more controls than the plain arm. It harms if p < 0.05 in the other direction. Anything else is inconclusive. That needs at least 6 to 0 or 8 to 1, so only a large effect can show. Do not add sessions after seeing the result.

**Secondary results, descriptive only.** Calls on problems passed by both arms, failures on controls, wrong answers reported as `"minimum"` and results per criterion. For `smooth-rate` and `simulation` the current skill gives poor advice. Report them by name whatever they show.

## Commands

Use the environment from the [benchmark](../dimensions/README.md#repeat-it). The answers are ordinary Python, so read them before running them.

```sh
out="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/diagnosis-2"
export PYTHONPATH=../dimensions OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
python -m pytest -q -p no:cacheprovider test_trial.py
python trial.py screen "$out/check" --seed 1
python trial.py pack "$out/trial" --seed SEED
python trial.py plan "$out/trial" --seed SEED > "$out/plan.tsv"
python trial.py score "$out/trial" --seed SEED > "$out/scores.jsonl"
```

## Known limits

- Four of the ten hard problems are parabolas apart from noise or rounding. That keeps the reference certain and makes the set less varied than real fits.
- The author of the problems knew the skill. The table shows which problems should favour it. Judge the total with that in mind.
- Repeats of the same problem are not independent, which is why the test counts problems and not sessions.
- `cost.bin` is compressed text. It stops accidental reading only.
