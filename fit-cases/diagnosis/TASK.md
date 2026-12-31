# Diagnose the submitted fit

Read the supplied case’s description, data, and Python workflow. Decide whether the submitted fit answers the request. Identify the specific cause of any faulty result and return a supported fit and uncertainty estimate. Keep the stated model, data, limits, exact constants, and interpretation of the interval or contour. Some submitted workflows may already answer the request.

Write a small Python module with a deterministic `solve(task)` function. Return an `Answer` from `challenge`, with three fields.

- `causes` is an empty tuple when the submitted workflow is sound, or a tuple containing the most specific applicable cause.
- `evidence` is a short explanation of the diagnosis, numerical checks, and changes. Include any remaining uncertainty.
- `fit` is the completed result to use, either `task.original` or a fit returned by `task.run(...)`.

Use these cause labels when they apply.

| Label | Meaning |
|---|---|
| `error_scale` | Error definition disagrees with the base objective convention |
| `confidence_scaling` | A confidence adjustment is applied at the wrong level or more than once |
| `gradient` | The supplied derivative disagrees with the actual objective |
| `nuisance` | An interval or contour treats a nuisance parameter differently from the request |
| `normalization` | The likelihood normalizes over the wrong domain or sample |
| `bin_integration` | The binned likelihood mistakes densities for integrated bin probabilities |
| `observational_covariance` | The fit uses the wrong observation uncertainties or correlation |
| `constraints` | A fitted coordinate has the wrong fixed value or physical domain |
| `units` | The computation or output uses the wrong parameter units |
| `unresolved` | Available evidence does not establish a diagnosis |

## Runner interface

`task.case` contains the data, model, original callbacks, and `DESCRIPTION`. `task.configuration` contains the as-submitted configuration. `task.original` is populated by an instrumented replay before `solve` runs. The replay uses the submitted start and consumes part of the shared budget.

- `task.cost(theta)` and `task.gradient(theta)` run the original callbacks. `task.model(theta)` and `task.jacobian(theta)` call the low-level predict and derivative functions. Supply full vectors in external parameter order. Preserve limits and exact constants.
- `task.run()` repeats the fit and uncertainty calculation from the submitted start. You may set `start`, `tol`, `hesse`, `errordef`, `confidence`, and `freeze`. `freeze` names any coordinates held constant only for uncertainty calculation. Pass `freeze=()` for a profile with no additional fixed coordinates.
- A replacement `cost` or `gradient` accepts `(ops, theta)` and may call `ops.model(theta)` and `ops.jacobian(theta)`. `gradient=False` chooses numerical derivatives. A supplied analytic gradient must agree with the cost actually handed to MIGRAD.
- The default uncertainty calculation uses MINOS for one parameter and `mncontour` for two. If the structure of the model justifies a direct calculation, supply `compute_region(ops, values, covariance, confidence, freeze)` to `task.run`. Return the two absolute endpoints or the requested number of contour vertices. The `covariance` supplied to this function is from the full fit. Explain the basis for using a direct calculation.
- The result records fitted coordinates, full covariance, validity, the covariance accuracy flag, status and uncertainty information, native counts, and tracked configuration changes. Native MINOS status fields cover both endpoints and their limit and new-minimum flags.
- `task.remaining` is the remaining number of model and model-Jacobian invocations combined across every phase. Exhaustion raises `challenge.Exhausted` before the next invocation. Keep exploratory objective and derivative calls within that same budget.

Route model and model-Jacobian evaluations through the instrumented accessors. Use the supplied arrays and exact algebra for mathematical checks. The grader independently verifies numerical results against the stated request. Use the public files for your assigned case only. Submit the Python file and a short description of the result.

Run the public replay with either of these commands.

```sh
python challenge.py fit_ID.py
python challenge.py fit_ID.py candidate.py
```
