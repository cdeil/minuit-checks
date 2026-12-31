# Do the fitting instructions help diagnose a valid fit?

**Both groups solved all twelve cases.** Each identified seven causes, retained the five clean workflows and returned the requested region and covariance. The guided scripts used **28 more** model or Jacobian invocations overall. They saved 16 calls on refits and used 44 extra checks. The sign of the difference was the same in both independent replays.

This is a small comparison with a high baseline. Both groups received a detailed diagnosis checklist and a working replay. The comparison measures the extra help from the [skill as tested](https://github.com/cdeil/minuit-checks/tree/0a906a9b6b38546809c9533ba0c36a6f09fc7622/skills/iminuit). It says little about what would happen with an unstructured question, automatic skill selection or other models. Several cases also share data within a split. A single answer per case and arm gives no estimate of run-to-run variation.

## What was counted

Every entry below is a combined count of model and model-Jacobian invocations. Reproduction includes the original uncertainty calculation. Refits include the replacement uncertainty calculation.

| System | Group | Original | Refits | Checks | Total |
|---|---|---:|---:|---:|---:|
| macOS arm64 | Plain | 1,933 | 465 | 18 | 2,416 |
| macOS arm64 | Guided | 1,933 | 449 | 62 | 2,444 |
| Linux x86-64 | Plain | 1,944 | 463 | 18 | 2,425 |
| Linux x86-64 | Guided | 1,944 | 447 | 62 | 2,453 |

The budgets cover execution of the saved answers, including their explicit diagnostic probes. They exclude the work of writing the scripts, trial runs during development, algebra on the supplied arrays, the grader and the independent reference solutions. In particular a matrix solve or an analytic interval can cost no model calls. Compare the scripts as well as the counts before choosing a method. The paired tables also report objective and gradient calls separately.

- [macOS results by case](macos.md) with Python 3.14.10
- [Linux results by case](linux.md) with Python 3.14.8
- [Unmodified answers](responses) and [assignment order](responses/plan.tsv)

On both systems the guided scripts used fewer calls in two cases, the same count in three and more in seven. The largest increase was 15 for the joint contour with confidence scaling applied twice. The largest saving was 10 for unequal-width bins. All runs used iminuit 2.34.0, NumPy 2.5.5 and SciPy 1.18.1.

The [independent calculation](crosscheck.py) forms the Gaussian precision matrix directly and solves the constrained normal equations. For the multinomial example it integrates each bin and solves for the optimum and endpoints in the original parameter. The largest error in the likelihood-ratio rise was below 0.000020 on the macOS replay. The audit checks the supplied callbacks, numerical results and diagnosis labels. A separate review of the saved answers confirmed that the five clean cases returned their original fits. The score does not grade the prose.

## Protocol

Twenty-four fresh `gpt-6.2-sol` sessions used high reasoning. Each received the [task](TASK.md), [public runner](challenge.py) and **one** generated source file. Each guided session also received the same frozen skill and its references. The only task-specific changes to the common prompt were the assigned directory, case filename and the extra instruction in the guided arm to read and apply the supplied skill. Each session was instructed to reproduce the fit, preserve the budget, verify a single answer and avoid the repository, online resources, scoring files and other trials. Sessions did not inherit the experiment conversation. This was instruction-based separation on a shared filesystem.

The two blocks for each split placed each case once in each block. Three cases per split received the guided condition first. [The seeded assignment function](trial.py) reconstructs the frozen plan. The open and held-out splits were set before the trial. No answers, prompt or skill changed after seeing the results. Replaying a second architecture checks the numerical programs, without adding independent participants. The held-out cases are public now. A future confirmatory comparison needs a fresh set.

## Reproduce the comparison

Use the environment in the [benchmark instructions](README.md#replay). The trial reads the checked-in Python answers after verifying their digests. Review any new answers before executing them. Keep generated files in the data directory.

```sh
out="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/diagnosis"
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
"$out/env/bin/python" -B trial.py "$out/trial.jsonl"
"$out/env/bin/python" -B diagnosis_summary.py "$out/trial.jsonl" --pair guided plain
"$out/env/bin/python" -B report.py "$out/trial.jsonl"
"$out/env/bin/python" -B crosscheck.py "$out/trial.jsonl"
```
