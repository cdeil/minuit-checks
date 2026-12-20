# How far should a fit move away from a limit?

[Watch one fit](https://christophdeil.com/minuit-checks/transforms/turn.html) · [Proposal](README.md) · [Driver](run.sh) · [Cases](sweep.cpp)

**Keep the changes separate.** Counting calls and reporting the original EDM are useful independently. An extra search can rescue a bad fit. It can also interrupt a recovery that would have worked. The evidence below favours an independent check before changing the search again.

## During the search

Six seeds (24709–24714), 100,000 coupled quadratics each. macOS arm64 / Linux x86-64. Require a valid fit and excess cost ≤ 0.01 with 10⁻⁷ tolerance below zero. An accepted miss has the success flag but fails the cost check. Gains and losses compare the same inputs to the first row.

| Cumulative changes | Passed | Gained | Lost | Accepted misses |
|---|---:|---:|---:|---:|
| [Draft](https://github.com/root-project/root/commit/69784e8243adead44187addc5d2a9c233203d022) + [count](calls.patch) + [inward](inward.patch) + [status](../edm/seed.patch) | 580,774 / 580,689 | — | — | 1,793 / 1,792 |
| + [retry](../edm/retry.patch) | 583,576 / 583,509 | 2,805 / 2,822 | 3 / 2 | 1,804 / 1,795 |
| + [fallback](fallback.diff) | 583,570 / 583,500 | 2,798 / 2,813 | 2 / 2 | 1,804 / 1,795 |
| + [wider check](wider.diff) | 584,647 / 584,579 | 3,906 / 3,926 | 33 / 36 | 731 / 720 |

- **Retry.** After downhill progress and a negative estimate of the remaining cost reduction (EDM), try one more line search. Every lost pass here used strategy 2. That strategy can still run an initial HESSE after this point. It may repair the original seed on its own.
- **Fallback.** Require the retry to lower the cost and produce a finite nonnegative EDM. Otherwise restore the earlier point, retaining the actual call count. This recovers draw 7127, target type 2, seed 24710 on macOS. It still loses draws 9479 and 24209, target types 1 and 2, seed 24714 on both machines.
- **Wider.** Increase both the proximity threshold and the trial move to 10% of the starting step capped by the interval width. This cuts the accepted misses substantially while losing more previously good fits. Both incremental diffs are experiments.

All four rows had zero infeasible function calls and zero call count discrepancies on this grid. Full counts are printed per seed.

## After the search

**Can we disprove convergence without changing a fit?** Hold the other parameter fixed. For a valid fit within one starting step of a bound, test allowed moves away from the nearer bound in physical units. Flag a case only if an actual cost evaluation improves on the reported minimum by more than 0.01. No derivative, internal coordinate or known optimum is used to choose the move.

[Three checks](probe.h) use the supplied step capped by the box width. They stop at the first qualifying improvement.

1. **One move.** Try 1% of the step.
2. **Four sizes.** Try 1%, 10%, 100%, then 1,000%, staying inside the limits.
3. **Parabola.** Try 1% and 2%. Fit a parabola through those two values and the reported point. If it bends up and its minimum is inward, evaluate there, capped at ten steps or the opposite limit.

Six further seeds (24717–24722) give **600,000 fits per row and machine**. The first model has cost z² + (y − mz)² where z = (x − target)/σ. The curved version replaces mz with m asinh(z). Both have a known constrained optimum since y is free to match its target. The two rows per model use the published draft and the second row of the previous table.

| Fit | Accepted misses | Found by one move | Four sizes | Parabola |
|---|---:|---:|---:|---:|
| Quadratic, draft | 4,580 / 4,598 | 93 / 96 | 512 / 521 | 827 / 838 |
| Quadratic, with retry and other changes | 1,824 / 1,841 | 61 / 64 | 470 / 476 | 780 / 789 |
| Curved, draft | 6,293 / 6,294 | 298 / 299 | 914 / 910 | 1,250 / 1,243 |
| Curved, with retry and other changes | 2,278 / 2,291 | 170 / 173 | 755 / 756 | 1,083 / 1,083 |

On the Mac, the draft quadratic took 437,798 extra evaluations for the single check, 1,750,554 for four sizes and 911,278 for the parabola. These are separate calls after the fit. No passing case was flagged. This follows from the cost threshold on an exact deterministic model. It does not validate the threshold for a noisy function.

**Limits of the check.** Even the parabola misses more than half of the accepted misses. Some solutions need a change in y, a move towards a bound or a step outside the tested range. A lower value proves another feasible point is better. It cannot establish how to get there safely on a nonconvex surface. Before adding overhead to MIGRAD, test a projected gradient in all free coordinates and include noisy models.

## Replay

From minuit-checks with a ROOT clone containing the public PR commit. See [dependencies](README.md#reproduce). The second command prints method numbers 0, 1 and 2 in table order. An optional output directory after the clone keeps per-seed rows.

```sh
root="$HOME/code/oss/root"
RECOVERY=1 patches/root/boundary/run.sh "$root"
PROBES=1 patches/root/boundary/run.sh "$root"
```
