# Return profile results in physical units

Related proposals for [reversed limits and initial steps](scaling.md).

[Proposed patch with tests](profile-units.patch) · [Gammapy base 638746ca9](https://github.com/gammapy/gammapy/tree/638746ca98d685b35f4e2c56152ff719ab315370) · [Flux scaling experiment](../../checks/scaling/)

**With the optional log or square-root transform**, a successful fit can return profile errors and contour coordinates in transformed units. Gammapy’s default linear scaling works for this example.

For F = (x − 2)² + (y − 3)² the unit profile interval is [1, 3]. The expected lower and upper distances are both 1. On Gammapy 2.2 and iminuit 2.33.0, starting at the minimum gives

| Transform | Lower distance | Upper distance | Contour x intercepts |
|---|---:|---:|---|
| Linear | 1 | 1 | 1, 3 |
| Log | 0.69315 | 0.40547 | ≈ 0, 1.09861 |
| Square root | 0.41421 | 0.31784 | 1, 1.73205 |

Multiplying by the scale turns a factor back into log(x) for the log transform. Apply the inverse to each endpoint, then subtract the physical centre. The iminuit backend repeats the fit, so use its actual fitted centre even if the caller starts elsewhere. Convert contour coordinates in the same way. Use transformed search bounds for the SciPy backend. Keep the existing linear error calculation to avoid subtracting nearby values.

## Verification

From a disposable checkout of the pinned source with the usual test dependencies and iminuit installed

```sh
change="$HOME/code/projects/minuit-checks/patches/gammapy/profile-units.patch"
git apply --check --whitespace=error-all "$change"
git apply "$change"
python -m pytest -q -c /dev/null gammapy/modeling/tests/{test_iminuit,test_fit,test_parameter,test_covariance,test_scipy}.py
```

macOS arm64 with Python 3.13.14, iminuit 2.33.0, NumPy 2.5.5 and SciPy 1.18.1. The six regression cases failed on the parent. With the patch the five test modules had 79 passes, 8 optional skips and one existing SciPy BFGS warning. No observations or external data needed. The tests cover positive, monotone domains. They do not address negative square-root inputs, a zero scale, or the choice of initial step.

The low-level iminuit result gains a `factor_at_min` entry. The public `Fit.confidence` result keeps its keys. Suggested release note if accepted for submission

> Return confidence intervals and contours in parameter units when using logarithmic or square-root scaling.

## Missing covariance

[Independent patch and two tests](missing-covariance.patch) · [Current adapter](https://github.com/gammapy/gammapy/blob/638746ca98d685b35f4e2c56152ff719ab315370/gammapy/modeling/iminuit.py#L94-L112)

With a constant cost, there is no curvature to measure. iminuit sets `m.covariance` to `None`. NumPy accepts `np.array(None)` and creates a scalar object array. The existing exception handler never runs.

| Public Gammapy result | Current | Proposed |
|---|---|---|
| `Fit.covariance(...).success` | True | False |
| `Fit.run(...).covariance_result.success` | True | False |
| Three-parameter matrix | All NaN | All NaN |

This changes the **covariance status**. The optimization has its own status. The proposal also rejects nonfinite matrices. A finite matrix can still be approximate. Changing how to report that distinction would be a separate decision.

Use the same instructions above with `missing-covariance.patch`. Both cases failed before the change. The patch alone gave 75 passes. Applying this patch followed by the [two scaling patches](scaling.md) and the profile patch gave 90 passes, eight skips and the existing BFGS warning.
