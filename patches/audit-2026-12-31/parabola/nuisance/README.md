# MINOS with a profiled calibration parameter

The objective is `F(x,z) = H(x-z) + k*z^2`, with `x` the signal and `z` a calibration error. The asymmetric Huber loss `H(r)` is `r^2` for `|r| ≤ h` and `2*h*|r| - h^2` beyond that point. The width is `h-` for negative residuals and `h+` for positive residuals. The joint minimum is `F(0,0) = 0`. MINOS fixes `x` and reoptimizes `z` during each scan.

For a fixed `x`, the derivative in `z` vanishes at `x/(1+k)` in the quadratic region and at `-h-/k` or `h+/k` in the tails. The exact conditional minimizer is `x/(1+k)` clipped to `[-h-/k, h+/k]`. The bounded fits clip that solution again to the calibration box `[-1/8, 3/16]`. For the unconstrained profile on either side, set `A = k/(1+k)` and take that side's width `h`. The profile is `A*x^2` up to `|x| = h/A` and `2*h*|x| - h^2/A` beyond it. The crossing magnitude at level `U` is `sqrt(U/A)` in the quadratic region and `(U + h^2/A)/(2*h)` in the tail. For the box-constrained profile, the check evaluates `F` at the exact conditional minimizer and bisects for the crossing on each side.

The deterministic grid crosses all ordered pairs of widths in `{1/32, 1/16, 1/8, 3/16, 1/4, 3/8, 1/2, 3/4, 1}`, five weights from `1/4` to `4` by powers of two, and five requested levels from `1/8` to `2` by powers of two. It repeats these settings with and without calibration bounds and with starts at `(0,0)` and `(3/32,-1/16)`. MIGRAD and MINOS receive analytic derivatives and tolerance `1e-4`. An endpoint passes if its side and the nuisance bounds are correct, its position and profile increment differ from their analytic targets by less than 1%, and the loss at the returned state exceeds the exact profile at that state's fixed `x` by less than 1% of `U`. Both endpoints must pass for an interval to pass.

## Results

ROOT `5a24534344`, Apple clang 21, ARM64. All 8,100 parent fits were valid. Every side reported valid passed the independent checks.

| Calibration and start | Baseline passing sides | Patched passing sides | Baseline passing intervals | Patched passing intervals | New return taken |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unconstrained, center | 3,006 | 3,672 | 1,167 | 1,680 | 666 |
| Unconstrained, displaced | 3,014 | 3,687 | 1,169 | 1,695 | 673 |
| Box-constrained, center | 3,717 | 3,924 | 1,711 | 1,903 | 207 |
| Box-constrained, displaced | 3,693 | 3,986 | 1,683 | 1,961 | 293 |
| Total | 13,430 | 15,269 | 5,730 | 7,239 | 1,839 |

All 1,839 additional passing sides took the new return. They made 1,509 additional complete intervals, with zero losses of passing sides or intervals. The largest relative profile increment error among the 1,839 was `1.01e-7`, the largest relative endpoint error was `9.85e-8`, and the largest conditional objective excess divided by `U` was `8.0e-15`. Two rescues had a strictly active nuisance bound. Observed FCN calls during MINOS fell from 231,524 to 217,723. [Patch](../bracket-limit-hit.patch)

- With `k = 1/2`, `U = 1/8`, `h- = 1/32`, `h+ = 1/16` and an unconstrained nuisance, the exact interval is `[-2.046875, 1.09375]`. The two conditional nuisance optima are `-0.0625` and `0.125`. Both baseline endpoints were invalid. Both patched endpoints took the new return and equal the analytic targets exactly. MINOS needed 40 observed FCN calls before the patch and 24 after.
- With `k = 1/2`, `U = 2`, `h- = 1/8`, `h+ = 1/4` and a box-constrained nuisance, the displaced start gives a valid lower side and an invalid upper side on baseline. The patched upper side took the new return and gave `x = 4.2773438605952201`, compared with the analytic value `4.27734375`. The fitted nuisance was at its upper bound `z = 3/16`.

The grid deliberately emphasizes affine tails, includes the exact optimum as one start, and uses binary fractions. Its recovery rate is specific to these settings. The exact equality in the patch makes branch incidence sensitive to floating-point rounding across toolchains. These are numerical checks of profile levels and endpoints on fixed objectives.

On Linux x86-64, 12,831 → 14,849 sides and 5,302 → 6,900 complete intervals passed the independent checks. All 2,018 recovered sides took the new return. The number of observed MINOS calls fell from 377,382 to 275,036. One additional side was reported valid in both builds. Its reported lower endpoint in fit 6195 misses the analytic target. Including that side would count one extra interval in each build.

## Replay

After building the pinned standalone baseline, run the following command from this repository's root. The optional first argument points to the standalone baseline's scratch directory. [Baseline build instructions](../../../root/validation-1231/README.md)

```sh
bash patches/audit-2026-12-31/parabola/nuisance/run.sh
```

The runner uses the same archives and compile flags to compare a baseline crossing, the unmodified patch and a traced copy of the patch. The trace increments a counter for that side immediately before the added return. The comparison checks that the traced and untraced patch produce identical results and prints the analytic checks and counts. Inputs and outputs are local. Set `MINUIT2_SOURCE` and `MINUIT2_BUILD` to reuse a separate source tree and standalone build at the pinned revision. The second positional argument controls generated files. It defaults to `tasks/profile-tail-1231` under `MINUIT_CHECKS_DATA`, which defaults to `$HOME/data/minuit-checks`.
