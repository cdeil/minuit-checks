# Parabola interpolation and the MINOS linear crossing

**The narrow candidate is [bracket-limit-hit](bracket-limit-hit.patch), based on ROOT `5a24534344`.** The problem occurs when the last measured point is exactly on the target and the fitted parabola has zero curvature. Simply returning that point [accepts rounded levels at wrong coordinates](precision/README.md). Directly using the linear solution changes results away from an exact hit.

The candidate requires a finite positive slope. It estimates the rounding floor using the magnitude of the minimum, target and error definition, with a lower limit on the assumed machine precision. It checks that the slope can resolve a location within the requested window. For a resolvable hit, it minimizes at two nearby positions starting from the last conditional solution and requires a strict bracket in objective value. The probe spacing shrinks if a physical limit is near. The result records the original evaluated point and the additional calls. The new check reports a lower minimum or exhausted budget if encountered.

The [regression](bracket-limit-hit.patch) requires the correct lower and upper endpoints of a smooth join to an affine tail, including callback counts. It also checks a rounded version and an insufficient budget. The main assertion fails against the original library. All 31 tests and 14 standalone CTests pass on both platforms. This covers the tested subset of affine crossings. It leaves the original interpolation on the other paths. Forcing an immediate invalid return whenever the checks were unresolved lost 13 valid results in the 500,000-case macOS test.

### Paired results

Counts below use the same inputs within each comparison. The first two panels deliberately sample a large number of linear tails. They cannot predict the fraction of failures in a general fit.

| Test | macOS arm64 | Linux x86-64 |
|---|---:|---:|
| [Huber crossings](probe.cxx), 786,432, pass the independent level test | 482,441 → 544,496 | 481,254 → 544,050 |
| [Units and offsets](scale-grid.cxx), 500,000, new valid crossings | 22,956 | 23,875 |
| [Profiled calibration](nuisance/README.md), 8,100 fits, checked intervals | 5,730 → 7,239 | 5,302 → 6,900 |
| [Bounds](range/README.md), 12,012 sides, newly correct | 3,223 | 3,990 |
| [Full follow-up grid](../../root/validation-1231/README.md), 252,000, new sides | 24 | 11 |
| Full follow-up grid, newly complete eight-point contours | 24 | 17 |

There are no losses on the independent accuracy checks in the table. The Huber score requires a positive displacement within 2% of the target level. The [unit grid](scale.py) also checks position within 3%. In that grid the total FCN count increases by 30,900 on macOS and decreases by 132,088 on Linux. In the 6,000-case [contour comparison](../independent/contours.cxx) every row stays identical.

The full follow-up records change in 25 and 17 cases respectively, with 4,125 and 2,943 additional calls. MIGRAD and HESSE stay unchanged. No previously valid side or complete contour moved or disappeared. For the new sides the largest independent level errors are 0.077% and 0.041% of `Up`, rounded up. For the 192 and 136 new vertices the corresponding bounds are 0.336% and 0.144%. The [independent profile calculation](../../root/validation-1231/profile_levels.py) fixes the reported coordinates and minimizes over the other variables.

**Limits of the change.** The bracket does not establish a global nuisance minimum. If the crossing is exactly on a physical limit, there is no outward point to check. A few returned endpoints are already outside the specified range on the baseline. Numerical differentiation can overrun a small remaining budget before checking it. The [bounded probe](range/README.md) records these separately. The [rounding test](precision/README.md) includes a centered shallow example on which the original search already accepts a wrong position before reaching this code.

## Earlier candidates

Keep the next three arithmetic changes for comparison. Each has a counterexample. An intermediate [return on exact hits](linear-profile-hit.patch) also fails the [precision test](precision/README.md).

The [exact-linear crossing patch](linear-crossing.patch) recovers a public MINOS failure on an objective with linear tails by using the affine solution when the interpolated curvature is zero. The two broader arithmetic alternatives below are retained for comparison. Results use ROOT revision `5a24534344` and Apple clang 21 on ARM64, with one replacement object linked against the same standalone Minuit2 archives for each comparison.

## Reproducing the MINOS failure

The regression test fits a one-dimensional even function whose outer branch, for `|x| >= 0.5`, is `|x| - 0.25`. The polynomial inside that interval has a minimum at zero, curvature 8 there, and matches the outer branch in value and first derivative at both joins. With `Up = 1`, the Hessian error is 0.5. Each side of MINOS samples the outer branch at `|x| = 0.5, 1, 1.25`, where the objective values are 0.25, 0.75 and 1. In the dimensionless crossing coordinate `a`, the interpolant is exactly `0.25 + 0.5*a`.

The existing crossing formula divides by twice the zero curvature. Both sides return invalid after eight total FCN calls, even though MINOS has evaluated the exact level. The exact-linear branch solves `(aim - C) / B` for `A == 0` and `B > 0`. It returns both endpoints exactly at ±1.25 in six total calls. Both patch variants for the crossing pass all 31 tests in `testMinuit2.cxx`. The baseline fails only the new regression.

The [stable quadratic root comparison](stable-crossing-root.patch) also works for small nonzero curvature. For `A*a*a + B*a + c = 0` with `c = C - aim`, the rising root has slope `sqrt(B*B - 4*A*c)`. When `B > 0`, the equivalent expression `-2*c / (B + sqrt(B*B - 4*A*c))` avoids cancellation as the curvature approaches zero. This change recalculates the root and slope in ordinary quadratic crossings as well.

## Independently scored crossings and contours

The [probe](probe.cxx) computes Huber crossings with one fixed parameter and no nuisance minimization. For width `h`, the objective above its minimum is `x*x` for `|x| <= h` and `(2*|x| - h)*h` otherwise. The positive root at level `Up` is `sqrt(Up)` inside the quadratic portion and `(Up/h + h)/2` outside. The grid crosses four widths and four levels with 128 initial positions and 48 directions, giving 98,304 deliberately sampled geometries per objective offset. A valid crossing passes the independent level check if it lies on the positive side and its absolute objective-level error is less than 2% of `Up`.

| Unshifted Huber crossings | Reported valid | Passed level check | Level-check losses vs baseline | Level-check gains vs baseline |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 77,526 | 77,445 | 0 | 0 |
| Divided differences | 84,679 | 84,667 | 5,181 | 12,403 |
| Stable quadratic root | 98,304 | 98,304 | 0 | 20,859 |
| Exact-linear crossing | 98,051 | 97,970 | 0 | 20,525 |

The exact-linear branch loses no valid crossing at the tested offsets through `+2^44`. At `+2^48`, `+2^50` and `-2^48` it loses 4, 8 and 16 previously valid results, respectively. The paired positive-side level check loses 0, 0 and 3 cases, respectively. At these offsets the absolute-ordinate interpolant, the level calculation and the quantization of FCN evaluations all affect the result.

The existing [smooth and bounded contour grid](../independent/contours.cxx) covers 6,000 cases. The exact-linear output is byte-for-byte identical to baseline, including the 5,356 eligible parent fits, 3,569 complete contours and 2,909 complete contours with every vertex in bounds and within 2% of the requested level. The stable quadratic root gives the same sets of eligible fits, complete contours and complete contours passing the independent check. Among jointly complete contours, the worst level error changes by more than `1e-8` in six cases in each direction. Total objective calls decrease by 918 with the stable quadratic root.

## Objective-offset interpolation comparison

For the three samples of `offset + 16*x*x - 6*x` at `0, 0.125, 0.375`, the exact slopes of successive secants are −4 and 2. Thus the quadratic coefficient is `(2 - (-4)) / 0.375 = 16`, and the linear coefficient is −6. At `offset = 2^50` all three input ordinates are exactly representable. The baseline calculation in that order gives a quadratic coefficient of 14 and a vertex of about 0.18452 instead of 0.1875.

The [divided differences comparison](divided-differences.patch) subtracts each pair of ordinates before division, so a common objective offset cancels when the differences are representable. It gives the exact normalized quadratic coefficient and vertex in all 540 combinations of offsets, coordinate units, origins and point orders in the probe, compared with 106 for the baseline. Coordinate units span `2^-500` through `2^530`. At a translated origin of `2^40` in normalized units, evaluating the resulting monomial representation can still erase the 0.5 difference in the original samples even when the curvature and vertex are exact.

The alternative also exposes a finite-range limitation. At `x = -0.75, +0.75, 0`, take `y = x*(A*x + B)`, with `A = 2^1017` and `B = 1.5*2^1023`. The baseline recovers the finite coefficients in every point ordering. The direct subtraction between the ordinates of opposite sign can overflow, and divided differences fail in four of the six orders.

Downstream changes are mixed. The unshifted line search grid changes neither the analytic loss at tolerance `1e-10` nor the call counts. With shifts, 44 line searches improve by more than 0.01 in analytic loss and 44 worsen by that amount, counting each dimensionless search once. The result repeats at each parameter unit of `2^-500`, 1 and `2^500`. In the smooth and bounded contour grid, divided differences change the parent-fit eligibility in ten cases, with four losses and six gains. They lose 21 complete contours and gain ten. On the Huber profiles the new interpolant can yield exactly zero curvature where rounding previously produced a small nonzero value, which exposes the existing division by zero in the crossing logic.

## Replay

First [build the standalone baseline](../../root/validation-1231/README.md). Pass its build directory as the optional argument. The script uses the prepared archives and writes regenerated binaries under `MINUIT_CHECKS_DATA`, which defaults to `$HOME/data/minuit-checks`. It streams the Huber comparisons without saving the individual trial rows.

```sh
q=$PWD/patches/audit-2026-12-31/parabola
v=$PWD/patches/root/validation-1231
scratch=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/minuit2-validation
bash "$q/replay.sh" "$scratch"
bash "$q/nuisance/run.sh" "$scratch"
bash "$q/precision/run.sh" "$scratch"
(
    set -eu
    cd "$scratch"
    cp "$q/bracket-limit-hit.patch" patches/
    bash "$v/check.sh" bracket-limit-hit
    python3 "$v/precise.py" bracket-limit-hit
    python3 "$v/profile_levels.py" --all bracket-limit-hit
)
bash "$q/range/run.sh" "$scratch"
```

The [standalone test runner](../../root/validation-1231/README.md) can also build each patch end to end. Apply the crossing variants individually because they test the same MINOS regression.
