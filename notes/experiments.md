# What we tried and did not keep

Each of these looked like a fix and then lost good fits, or was too rare to matter. This page keeps the conclusion, so that nobody has to repeat the work. The patches, programs and full tables are in the Git history, in the state [before the clean-up of 31 December 2026](https://github.com/cdeil/minuit-checks/tree/8275e11/patches). "Up" is the error definition: 1 for χ², 0.5 for a likelihood.

## Machine limit

**Idea:** MIGRAD stops if the distance to the minimum is below what the machine precision can resolve, and calls the fit invalid. Try again, or accept it.

**Result:** a second try can end on a shoulder nearly 50 Up above the only minimum and call it valid, with a covariance marked accurate. Requiring a good HESSE and a tighter limit both still accept one such case. The same rule in MINOS accepts wrong intervals. The stop stays as it is. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/migrad-machine-limit)

## Limits

**Idea:** MIGRAD can stop at a limit although the function falls inwards. Test one step inwards, or try again. [Watch such a fit](https://christophdeil.com/minuit-checks/transforms/turn.html).

**Result:** of 600,000 fits, retrying gains about 2,800 and loses 3. A wider check gains 3,900 and loses 33 to 36. The rescued fits are real, but so are the losses, and the search becomes harder to follow. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/boundary)

**Idea:** measure the internal angle from the closer limit. **Result:** the errors at that end become right. The other end is hard to resolve, and two fits that worked before fail. [See the plots](https://christophdeil.com/minuit-checks/scaling/angle.html) · [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/coordinates)

**What was adopted instead:** formulas that keep small distances to a limit ([ROOT #24613](https://github.com/root-project/root/pull/24613), [#24707](https://github.com/root-project/root/pull/24707)).

## HESSE steps

**Idea:** choose the steps of HESSE in physical distances. For a limit far away HESSE reports 0.55 for an exact error of 1. **Result:** the errors become right, but MIGRAD uses HESSE too and takes another path. 20 good fits on macOS and 15 on Linux are lost. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/hesse)

**Idea:** mark such a covariance as not accurate. **Result:** it finds 918 wrong errors without changing a number. Eight tests of iminuit expect the present flag. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/hesse/resolution.md)

**Idea:** a second, smaller step if HESSE repeats its measurement. For x² + x⁴ it can report 0.707 instead of 1 and call it accurate. **Result:** better local errors, but some fits and almost singular covariances get worse. The shorter steps of [derivative-steps-large-fcn](../contributions/root-queue.md#derivative-steps-large-fcn) solve the common case. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/hesse-pairs)

**Idea:** give HESSE a step after SIMPLEX, which has none. **Result:** four variants, and each returns wrong errors called accurate for simple smooth functions. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/hesse-missing-gradient)

## HESSE status

**Idea:** let HESSE decide again whether the minimum is valid, because its distance to the minimum is better. **Result:** rejecting is mostly right (214 of 232 on macOS). Accepting is not (335 right, 302 wrong). The status stays with MIGRAD. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/edm-goal)

## Contours

**Idea:** correct the first guess of a contour point. 24 of 64 points on a circle miss by more than 1 %. **Result:** the error of a narrow ellipse falls from 5.4 % to 0.04 % with fewer calls. For a circle cut by limits it costs 53 % more calls for nothing. The error is invisible in a plot. [See the points](https://christophdeil.com/minuit-checks/issues/#contours) · [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/contours)

**Idea:** restart two-parameter contours from a better point. **Result:** 376 complete contours gained and 25 lost, and a restart can send the next points to another minimum. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/held-profiles)

**Idea:** iminuit returns a partial contour as an open line. **Result:** 94 of 284 drawings would stop, and most of them are close to right. A warning is enough ([#1402](https://github.com/scikit-hep/iminuit/pull/1402)).

**Idea:** interpolate MINOS crossings with another formula. **Result:** only the case of an exactly linear function was worth a fix ([minos-linear-profile](../contributions/root-queue.md#minos-linear-profile)). Rounded function values make the wider versions accept wrong points. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/parabola)

## Units

**Idea:** Minuit2 replaces a small positive curvature by 1, so a fit in other units can stop at its start. Keep the value. **Result:** Poisson fits work in any unit. But fits on the flat tails of two other smooth functions fail, where the replacement happened to help. [Scale the parameter yourself](https://christophdeil.com/minuit-checks/scaling/). [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/scaling/units)

## NaN

**Idea:** iminuit gives Minuit2 infinity instead of NaN. **Result:** many more fits work, but a step back inside Minuit2 finds more minima with fewer calls and fewer wrong ones. [Numbers](../contributions/root-queue.md#migrad-nan-guard)

## SciPy

**Idea:** after `Minuit.scipy`, give HESSE the parameter steps instead of the Hessian from SciPy. **Result:** in the first grid 18 fits gained and none lost. A second grid gained 216 and lost 186. If HESSE after SciPy looks wrong, set `m.errors` to a sensible step and call `m.hesse()` again. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/scipy-steps)

## Cost functions

| Change to iminuit | Why not |
|---|---|
| `NormalConstraint` for errors below 1e-19 or above 1e19 in float32 | Too rare for one more stored value |
| Dense constraints with very different units | Still wrong for some of them |
| Small weights in templates | Fits with weights of 1e-20 fail with and without it |
| Gradient of the soft L1 loss for extreme scales, empty sums, a mask that selects nothing, likelihoods without parameters | Nobody meets these cases |
| No NumPy warning for a negative density | The warning is useful, and it is not new |
| Global correlation coefficients | `1 - 1 / (diag(C) * diag(inv(C)))` gives their squares. iminuit had them until version 2.0 |

A cross-check of all cost functions against direct formulas made 3,752 comparisons. 500 fits before and after the fixes moved by at most 4 · 10⁻⁸ errors. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/iminuit-audit.md)

## Checking a fit with two calls

Move one reported error along the direction with the largest eigenvalue of the correlation matrix, up and down. The function should rise by about one Up. In 105 valid fits this found 19 of 30 wrong results and raised no false alarm. It does not see errors that are off by 10 to 40 %. For that, call `hesse()`. This is advice for users, not a change of iminuit. [Details](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/jan02-leads)
