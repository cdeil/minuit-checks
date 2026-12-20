# Starting values and steps in Gammapy

[Gammapy 638746ca9](https://github.com/gammapy/gammapy/tree/638746ca98d685b35f4e2c56152ff719ab315370) · [Scaling primer](../../checks/scaling/) · [Results and profiles](README.md)

## 1. Keep the limits in order

[Proposed change and tests](factor1.patch). This affects the optional `factor1` choice. The default `scale10` works on these examples.

| Physical value | Transform | Current effect | Proposed factor, scale |
|---|---|---|---|
| −2 in [−3, −1] | Linear | Scale −2 reverses the limits to [1.5, 0.5]. iminuit rejects them. | −1, 2 |
| 0 | Linear | Division by zero | 0, 1 |
| 0.3 in [0.1, 2] | Log | log(0.3) is negative. The limits reverse again. | −1, 1.204 |
| 1 | Log | log(1) is zero. The factor becomes NaN. | 0, 1 |

Keep the sign in the factor. At zero keep the existing scale, initially 1. **Compatibility decision** — an existing test explicitly expects a negative scale and a factor of +1. The proposal changes that representation to match the documented positive scale. The physical value stays the same. Custom negative scales supplied by the caller remain a separate question.

## 2. Convert the starting step

[Proposed change and tests](initial-step.patch) · [Reproducer and comparison](../../checks/scaling/steps.py)

Take x = 10⁻¹² and a physical step of 10⁻¹³. With logarithmic scaling Gammapy sends log(x)/10 to iminuit. It currently sends a step of 10⁻¹⁴. A step that moves x up by 10% is **log(1.1)/10 ≈ 0.00953**. The proposal transforms both endpoints of the step. It uses the local derivative if subtraction would lose precision. This also handles a square root at zero, where a derivative alone fails.

A real failure on a synthetic parabola, in units of 10⁻¹². Start at 0.001 in [10⁻⁶, 6], step 0.1. F = ((x − 1.5)/0.1)². All three methods report a **valid** fit in 34 calls.

| Step choice | Step seen by iminuit | Result | Cost |
|---|---:|---:|---:|
| Gammapy 2.2 | 10⁻¹⁴ | 0.001606 | 224.52 |
| Divide by local derivative | 10 | 1.500056 | 3.11 × 10⁻⁷ |
| Transform the step | 0.4615 | 1.500056 | 3.13 × 10⁻⁷ |

Across seven sets of units and two upper limits the proposal recovered 16 missed log fits. A second grid includes one-sided limits, starts on a boundary and very small steps. It exposes four regressions. Results from the released adapter with the step overridden match running the patched adapter directly.

| Grid | Transform | Cases | Current passes | Proposed passes | Lost | Misses still flagged valid |
|---|---|---:|---:|---:|---:|---:|
| Finite | Log | 420 | 404 | 420 | 0 | 0 |
| Finite | Square root | 420 | 420 | 420 | 0 | 0 |
| Stress | Log | 600 | 523 | 590 | 2 | 10 |
| Stress | Square root | 600 | 572 | 580 | 2 | 20 |

The derivative alternative got the same pass counts. A finite step works at the square-root origin and avoids overestimating large log steps. **Keep the step change experimental.** Even after the conversion, 30 fits reported success with cost above 0.01. The same underlying parabola is repeated with different units and starts. Negative square-root domains and zero flux under a log transform fall outside these checks.

## Reproduce

Run `uv run --python 3.13 checks/scaling/steps.py` from minuit-checks. The script pins Gammapy 2.2 and iminuit 2.33.0. ROOT may print diagnostics when a trial matrix fails. The score uses the returned physical point and requires valid status and cost ≤ 0.01.

In a temporary checkout at the pinned Gammapy revision with the test dependencies installed

```sh
dir="$HOME/code/projects/minuit-checks/patches/gammapy"
for change in factor1 initial-step profile-units; do
    git apply --check --whitespace=error-all "$dir/$change.patch" && git apply "$dir/$change.patch" || exit 1
done
python -m pytest -q -c /dev/null gammapy/modeling/tests/{test_iminuit,test_fit,test_parameter,test_covariance,test_scipy}.py
python - < "$dir/../../checks/scaling/steps.py"
```

On macOS arm64, the four factor checks and five step checks failed before their respective patches. The individual changes gave 76 and 79 passes. With all three patches above, 88 tests passed, eight optional tests skipped and one existing SciPy BFGS warning remained. Ruff passed for the seven touched files.
