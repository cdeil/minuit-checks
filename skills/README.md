# An iminuit and Minuit2 skill

[Read the skill](iminuit/SKILL.md) · [Python](iminuit/references/python.md) · [C++](iminuit/references/cpp.md) · [Profiles and recovery](iminuit/references/diagnostics.md) · [Gradients](iminuit/references/gradients.md) · [Stable costs and bounds](iminuit/references/precision.md)

The portable unit is the [iminuit](iminuit) folder. It works as a short guide for a person and as instructions for an agent. For a local trial copy that folder into a project's designated skills directory or point an agent to its `SKILL.md`. The examples, short description and references travel with it. An iminuit distribution could ship that same folder after review. The evaluation scripts live outside it. Nothing here changes the behaviour of either minimizer.

The starting point was the [Julia package's agent instructions](https://github.com/fkguo/NativeMinuit.jl#using-nativeminuit-with-an-ai-coding-agent-agent-skill) and previous attempts to automate fit recovery. The transferable ideas were to record failure evidence, put a price on every retry and preserve the best defensible solution. The [small fitting problems](../fit-cases/README.md) let us test those choices with known answers, without an application framework, external observations or a simulator.

The [gradient experiment](../fit-cases/gradients/README.md) tests the two-direction check with deliberately wrong derivatives. Eight objective calls flag 824 of 840 doubled gradients at the starting points. At known solutions, 540 of 696 checks of correct gradients have too little signal. The portable example shows the check on a smooth cost.

## Does the advice help?

**The three pilots do not establish an improvement.** The most useful outcome so far is a set of small, repeatable failures. The pilots used independent fresh sessions of the same model (`gpt-6.2-sol`, high reasoning). Neither group saw the other answers. The guided sessions were directed to the skill. The plain sessions received just the same task. These are exploratory tests with a small number of agent runs. They do not measure automatic skill selection.

### Diagnosing success with a faulty workflow

A [paired comparison on twelve workflows](https://github.com/cdeil/minuit-checks/blob/8275e11/fit-cases/diagnosis/TRIAL.md) used 24 fresh sessions. Both groups identified all seven faults, retained all five controls and returned the requested uncertainties. The guided scripts saved 16 model or Jacobian calls on refits and used 44 more on checks. The net increase was 28 on both macOS and Linux. The common task already gave both groups substantial guidance.

### Diagnosing a fit

One agent per group solved [five tasks](evaluation/problems.md). Both made all five numerical decisions correctly. Replaying the [plain](evaluation/examples/plain.py) and [guided](evaluation/examples/guided.py) scripts with a [separate callback counter](evaluation/count_examples.py) gave the following costs on macOS. The counter also checks the fixed coordinate and all stated bounds.

| Task | Check | Plain FCN + Grad | Guided FCN + Grad | Budget |
|---|---|---:|---:|---:|
| Fixed likelihood | x = 1.75, error 0.30, correlation 0.514496 | 41 + 2 | 53 + 2 | 120 |
| Tilted wells | The valid positive solution loses to x ≈ −1.63710 | 71 + 7 | 79 + 2 | 320 |
| Rounded objective | No unique rounded minimum. Unrounded x = 0.31, error 0.08 | 47 + 1 | 56 + 2 | 150 |
| Zero amplitude | A boundary and a flat direction preclude ordinary two-sided errors | 55 + 5 | 68 + 2 | 320 |
| Competing profiles | Local MINOS endpoint 1. Global endpoint √4.5 | 42 + 0 | 54 + 2 | 500 |
| **Total** | | **271** | **320** | |

The first skill asked for repeated setup checks and derivative tests on every fit. The guided script built gradients solely for those checks. It also checked the boundary profile explicitly. The current text asks for derivative checks on new or suspect implementations and for HESSE when it adds information. It suggests verified gradients and residual solvers where their structure applies. These revisions came **after** the five problems.

### Driving the solver under a budget

Six new agents each wrote a short deterministic policy from the [same interface description](evaluation/policy.md). They had no case names, formulas, targets, data, tuning feedback or access to the actual trials. Three used the revised skill. The [saved programs](evaluation/policies) preserve their logic. Automatic formatting was applied after checking the 80-line limit and the resulting syntax trees were compared with the originals.

Each program then ran without an agent on 150 cases with budgets of 300, 1,500 and 10,000 calls. The set includes 90 fixed cases and 60 generated ones from seeds 11, 97 and 101. At each budget the driver runs all the policies from scratch. Each whole cost, gradient or residual vector costs one. The independent score is charged separately. The baseline uses one numerical MIGRAD pass. All policy writers could use more methods than that baseline, so a gain over it says little about the instructions themselves.

| Machine | One MIGRAD | Three plain runs | Three guided runs |
|---|---:|---|---|
| macOS arm64 | 237 | 336, 331, 327 | 327, 320, 331 |
| Linux x86-64 | 237 | 338, 332, 327 | 330, 321, 333 |

Each number counts passes out of 450 case and budget pairs. On the 228 macOS pairs all seven methods passed, the single pass used 76,220 calls. Plain policies used 67,091–75,880 and guided policies 68,560–87,820. [Full results by budget](evaluation/results.md) include validity, gains, losses and paired costs.

The [same six programs on 89 new cases](../fit-cases/experiments/README.md) gave 220, 217 and 210 passes without the skill and 217, 211 and 216 with it, out of 267 case and budget pairs. On both machines each pass set was identical. These outcomes still give no clear evidence of an advantage from the skill. The frozen policy files preserve what was evaluated. The warning about a residual warm start changing basins was added to the skill after the holdout.

Two findings suggested follow-up experiments.

- At 300 calls all six policies lost the same six successes on both machines. These were the ten-dimensional tridiagonal problem and the second ENSO start plus both starts of Gauss1 and Gauss2. The [first-pass control](../fit-cases/experiments/first.py) kept all baseline successes on both sets but substantially raised the median cost on shared passes.
- Even at 10,000 calls no policy solved `well` or `tilted_himmelblau`. Neither the objective's shape nor a hint about multiple basins was available. Test an independently justified alternate start against its cost on the single-basin controls.

## After the pilots

The same policies ran on [another 210 classic and bounded examples](../fit-cases/generalization/README.md). Their scores still overlap. A 100-parameter problem exhausted the budget during numerical checks despite having a gradient. A bounded example returned a valid coordinate just outside the requested interval. A [separate single-precision experiment](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/profile-precision/stable/README.md) recovered 8,000 Poisson intervals and 2,000 contours on each platform by changing the arithmetic inside the objective. The current guide adds these checks and a worked example with a known optimum. The pilot scores describe the earlier instructions.

The [variable projection experiment](../fit-cases/projection/README.md) motivated a short note on linear nuisance parameters. On two sets of 48 starts with a 1,500-unit budget, eliminating them saved work on common passes and lost five direct-fit passes per set. Advice to compare the original residuals and retain a direct fit comes from these cases. The new note has yet to be tested in another agent trial.

## Repeat the checks

Use the [benchmark Python environment](../fit-cases/README.md) and a shell with `root-config` on the path. For a standalone Minuit2 build, pass `--standalone` and the scratch directory prepared by the [standalone script](../patches/root/validation-1231/check.sh) to `check_examples.py`.

```sh
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/skill
mkdir -p "$out"
export VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python skills/check_examples.py --output "$out/examples"
python skills/evaluation/count_examples.py
python -m pytest -q -p no:cacheprovider fit-cases
python fit-cases/drive.py skills/evaluation/policies/*.py --output "$out/first.jsonl"
python skills/evaluation/report.py "$out/first.jsonl"
```

To compare a second machine, pass its JSONL as a second argument to the report. Review policy files before running them. They are ordinary local Python. For a fresh agent trial, provide the prompt alone or with the candidate skill, freeze all responses, then score them on the same new cases. Compare quality first, and compare paired costs on successful fits. Report failures and any manual changes.
