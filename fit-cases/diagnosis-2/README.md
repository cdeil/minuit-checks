# Which parts of the skill should change

[Trial protocol](TRIAL.md) · [Task given to each session](TASK.md) · [Proposed edits](skill.patch) · [Measurements](../dimensions/README.md)

The [first trial](https://github.com/cdeil/minuit-checks/blob/8275e11/fit-cases/diagnosis/TRIAL.md) showed no benefit from the [skill](../../skills/iminuit/SKILL.md). The [measurements on 122 further fits](../dimensions/README.md) say which of its advice can matter. They compare fixed sequences of calls, without any agent. **They do not show that the skill improves fitting.** The patch has not been applied or tested with agents.

| Current advice | Measurement | Proposed edit |
|---|---|---|
| "MIGRAD often already estimated the covariance." Stop unless HESSE is needed. | True with few parameters. With 100 the errors of two likelihood fits were 9 to 41% off and flagged accurate. HESSE repaired both. | Run HESSE before quoting errors from a fit with many parameters. |
| Resume after a call limit. | Confirmed. The best follow-up, with 7 to 8 more fits, no loss and 8 to 10% more calls. | Keep. Say that it comes before SIMPLEX, strategy 2 or new steps. |
| Reparameterize if the covariance was forced. | Confirmed. New coordinates turned errors 4,500 times too small into correct ones. A second `migrad()` only turned the warning off. | Say how to do it, and warn about the flag. |
| "Repeat a call if noise is plausible." | Useless for rounding and other reproducible noise. The same point always gives the same value. | Measure the noise with nine nearby points and set `m.precision`. This gained 5 to 7 fits for 16% more calls. |
| "Check the cost rise" when an error is surprising. | Needs a direction. Along one axis a correlated fit rises steeply even when all is well. Along the covariance columns the check found 8 of 18 wrong results without a false alarm among 71 good fits. | Give the formula and use it on every important fit. |
| "Test nearby feasible points" and respect the domain. | Does not mention NaN. Three of six fits failed after one, and all six passed with `+inf` or limits. | Name NaN and the remedy. |
| Try SIMPLEX once in a flat region. | 5 fits for 28% more calls. As a first step with 100 parameters it took about seven times the calls and found fewer minima. | Limit it to few parameters. |
| Try separated starts. | The only thing that finds another basin. It gained 9 to 11 fits and nearly tripled the calls. | Keep. |
| Nothing. | A fit of separated classes has no minimum and is reported valid. | Add a row. |

Two parts could not be judged here. The checks of the statistical question, such as normalization and the error definition, are covered by the [first set](../diagnosis/README.md). The advice on residual solvers is covered by [another comparison](../../ports/residuals/README.md).

The strongest reason for doubt is the plain repeat. On the 449 older cases running `migrad()` twice gained more fits than the whole sequence of checks. A short skill that says little more than "call it again, run HESSE, move one error away" may do as well as the present one. The protocol allows a third arm, and that would be a good candidate.
