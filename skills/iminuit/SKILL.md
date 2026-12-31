---
name: iminuit
description: Fit models with Python iminuit or ROOT Minuit2 in C++. Use for choosing a MINUIT cost, reducing evaluations, diagnosing MIGRAD, HESSE, MINOS or contour failures, and checking parameter uncertainties. Skip for unrelated optimizers and plotting alone.
---

# Fit and check a MINUIT model

Keep the user's model, data, constraints, confidence level and evaluation budget. Reproduce the original fit first when debugging. Check the installed version and use its public API. See [Python examples](references/python.md) or [C++ examples](references/cpp.md) as needed.

## Before the first call

1. Write down what the objective returns, its domain and the expected units of one error. Use `errordef` in Python or `Up()` in C++. For a sum of squared standardized residuals, chi-square or −2 log likelihood use 1. For a negative log likelihood use 0.5. Keep the definition supplied by an iminuit cost. Multiplying a cost by a positive constant requires the same factor on its error definition. An arbitrary loss has no automatic confidence interpretation.
2. Check shapes, parameter order, masks, support and normalization. A shape likelihood needs a probability density normalized over the selected range. An extended likelihood also fits the expected event count. For variable-width bins use integrated probabilities or counts. For weighted data establish the meaning of the weights before choosing a likelihood.
3. Choose meaningful initial steps, keep exact constants fixed and respect the domain. Test a new or suspect objective at the start and nearby feasible points. Repeat a call if noise is plausible. [Check a new analytic gradient](references/gradients.md) at a feasible point with measurable slopes. A valid fit can accept a wrong gradient. Use existing checks for an established model. Avoid writing a derivative just to test it.
4. Save the original configuration. Count every objective and gradient evaluation across all attempts, including failed fits, checks, HESSE and profiles. Separate setup, fitting and validation costs. Reserve calls for final numerical checks, especially at high dimension. If there is a hard cap, guard the callbacks. A native call limit can be exceeded during a step.

## Decide from the evidence

For a scalar objective start with MIGRAD. Use a verified analytic gradient when available, especially with many parameters. For a genuine sum of squared residuals, a residual solver can cheaply supply a starting point for MIGRAD. Keep weights, bounds and fixed coordinates identical. A residual solver works on the vector of residuals. Passing the scalar sum squares the cost again. A warm start can change basins. For an oscillatory model, a mixture or another objective with competing solutions, keep the original start and compare both fits when the budget allows.

For one diagnostic pass in Python use `m.migrad(iterate=1, use_simplex=False)`. The ordinary Python call can retry internally. Inspect the returned point, actual objective, estimated distance to minimum (EDM), target, validity, call limit, parameter limits and covariance flags. A valid local result can miss the intended solution. A covariance marked accurate can still give the wrong error scale. Check the cost rise or the known curvature when an error is surprising.

| Observation | Next check or action |
|---|---|
| Good value and stable curvature | Stop the search. MIGRAD often already estimated the covariance. Spend extra calls on HESSE or MINOS only if needed. |
| Good status but insufficient accuracy | Compare the desired accuracy with the EDM and numerical resolution. For a smooth objective with precision to spare, try a tighter tolerance from the best point. Retain the earlier valid result. |
| Call limit reached | Check whether the value is still falling and whether the model is finite. If it is making progress, resume from the best feasible state within the remaining budget. |
| Large, negative or nonfinite EDM | Inspect scales, gradient conventions and steps. For noisy costs test the repeatability and effective precision. Remove large parameter-independent offsets before rounding if possible. See [stable costs](references/precision.md). |
| Flat region, cusp or stalled search | Inspect a slice or a small grid. Try SIMPLEX once, then polish with MIGRAD and verify the result. |
| Multiple basins plausible | Try a few reproducible, physically distinct starts. Preserve fixed parameters and limits. Compare finite valid solutions on the same objective and include every attempt in the cost. |
| Boundary solution | Check actual callback coordinates against the bounds, the feasible inward direction, a one-sided profile and whether the parameter can be identified there. Report truncated intervals. |
| Missing, forced or ill-conditioned covariance | Check degeneracies and parameter units. Profile or reparameterize as appropriate. Recompute HESSE at the chosen point and recheck all flags. |

Change one thing at a time. Preserve the best defensible result if a retry fails. Stop when the requested accuracy is met, further attempts have no evidence behind them, or the budget is spent. Report remaining ambiguity. Do not silently drop observations, remove physical bounds, relax the tolerance, or call a failed fit successful.

## Verify the result

- Re-evaluate the objective at the reported parameters. Compare with an analytic solution, known simulation truth, separate implementation or a direct feasible scan when available. Quantify any disagreement.
- For an interval, check MINOS lower and upper statuses separately, including new minima and limits. Add signed errors to the fitted centre. At each free endpoint, refit nuisance parameters and check the requested change in cost. Compare different nuisance starts when competing solutions are possible. A parameter slice fixes nuisances and answers a different question.
- For a contour, check the dimensionality and confidence level, the number of distinct vertices, bounds, closure convention and profiled cost at the raw points. Smooth interpolation can obscure missing or inaccurate points. See [profiles and recovery](references/diagnostics.md).
- Give the configuration, version, result, validity, uncertainty caveats, total function and gradient calls, and an independent check. Say which attempts helped and which failed. If the result is still suspect, reduce it to a short deterministic example.
