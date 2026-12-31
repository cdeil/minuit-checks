# Profiles and recovery

## Cost and confidence level

For regular asymptotic likelihood intervals the target increment is the error definition times the chi-square quantile for the number of **jointly tested** parameters. At about 68.27% this is approximately one error definition for one parameter and 2.30 for two. Python's high-level `minos` and `mncontour` take a confidence level and manage the increment. Do not scale it twice. With direct Minuit2 ensure the chosen FCN increment and the minimum's error scaling agree before profiling. Preserve and restore settings after a temporary change.

For a new minimum found during profiling, make a distinct fit there, release only the scanned parameters that were originally free, and compare the objective with the original solution. If a lower solution wins, recompute its covariance and intervals. For a physical limit identify endpoints clipped by the feasible region. Flat directions, boundaries, very small samples and multiple modes can invalidate a simple confidence interpretation. Use simulation to check coverage when it matters.

A profile endpoint is an absolute coordinate. When comparing runs with different centres, compare both absolute endpoints and signed errors. A shifted centre can make the latter look very different. Profile nuisance parameters from more than one plausible starting point when a saddle or a competing basin is possible. Check the objective change using an independent implementation or analytic conditional minimum when available.

## Finite budget

Record a counter at the user callback. Charge every attempted start and retry. If the evaluator provides both cost and gradient in one pass, also count the expensive model invocations. Numerical derivatives call the objective repeatedly. For many parameters check a supplied gradient with a few reproducible directional derivatives before paying for a full coordinate check. Respect fixed coordinates and the feasible region. Report both counts, plus any residual-vector calls for a least-squares solver. Equal numbers of calls do not imply equal execution time.

For a strict cap, have all wrappers consult the same counter before evaluating and raise a dedicated exception on exhaustion. Catch that exception outside the optimizer and retain completed attempts separately. Reserve calls for checks. Do not present an interrupted attempt as a converged fit. Avoid repeat scans or a blind multistart policy on high-dimensional fits.

## Linear parameters in a nonlinear least-squares fit

If some coefficients enter linearly, compare the direct fit with **variable projection**. For each nonlinear trial, form the design matrix and solve the linear least-squares problem. Give the residual sum of squares to MIGRAD. Use the same weights and constraints. Coupled bounds need a constrained linear solver. Track the rank, charge the extra solves and check the reconstructed solution against the original residuals. Changing the path can lead to another basin. Keep the direct result for comparison. Projected covariance covers only the nonlinear coordinates. Use the full fit or recover the linear block and cross terms before quoting errors on all coefficients.

## A short diagnostic sequence

1. Compare a repeat evaluation and a small feasible perturbation. If a large offset swamps the change, centre the formula before rounding or use a numerically stable expression. Subtracting a constant after rounding cannot recover the lost precision.
2. Check gradients against central differences using a range of steps related to parameter units. Use inward differences near a boundary. Check event normalization and the gradient of every term, including constraints.
3. If a single parameter spans many orders of magnitude, fit a scaled variable and transform the result and covariance back. A log transform excludes zero. Preserve a feasible zero when it is a candidate solution.
4. For a sum of squares, consider fitting the residual vector with a least-squares solver and then setting the Minuit starting values. Count every residual call, including calls for numerical Jacobians. Compare a local restart, a SIMPLEX exploration followed by MIGRAD, or a few separated starts only as warranted. Start from the original constraints. Check that improvements exceed measured numerical noise.
5. Stop with a clear unresolved diagnosis if none of these checks support the result. Include the smallest data generator or formula, start, step, limits, fixed mask, version, flags, counts and an independent target.
