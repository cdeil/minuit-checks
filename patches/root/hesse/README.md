# Does HESSE sample the right physical distances?

**Experiment only. Hold this patch.** [The change](spacing.patch) gives much better errors at known interior minima. Inside MIGRAD it also changes the path of the search. On the [published #24707 draft](https://github.com/root-project/root/commit/69784e8243adead44187addc5d2a9c233203d022) it loses 20 previously passing fits on macOS and 15 on Linux. All losses occur at width 10¹⁶. Keep it separate from the conversion fix.

**Separate decision.** [Flag an unresolved covariance](resolution.md) without changing the numbers. This catches 918 incorrect errors labelled accurate on the direct grid. It would also change eight downstream test expectations.

## A physical ruler for HESSE

For F = (x − 1.5)² inside [0, 10¹⁴], the answer is 1.5 ± 1. The draft gets the centre right, but the left probe crosses the sine turn. Both samples land to the right. HESSE returns σ = 0.54737 with covariance status 3. The experiment gives σ = 1 for both the original and reflected examples. It uses 12 calls instead of 10.

1. Near a sine turn, check that a full supplied step fits on both sides. Limit the angular probes using the distance to the turn. Confirm that the two physical values straddle the centre.
2. An equal step in the angle can move x different distances left and right. Fit a local quadratic using the **actual distances**. Use these distances in the mixed derivatives as well.
3. Convert the slopes and curvature back with the chain rule. Keep the term proportional to the physical slope when sampling away from a stationary point. Preserve this local derivative through the later gradient refinement.

<details>
<summary>Equations and choices to review</summary>

With J = dx/du, measured forward spacing p = (x(u+h) − x(u))/J and backward spacing m = (x(u) − x(u−h))/J, define a = (F₊ − F₀)/p and b = (F₀ − F₋)/m. The fitted slope in u is g = (ma + pb)/(p+m). The curvature is 2(a−b)/(p+m) + g x″(u)/J. For mixed derivatives use p for forward differences and the full measured span p+m for central differences.

The trial uses cos²(u) &lt; 4 Eps2, a probe cap of |cos(u)|/8, and a minimum of 32 machine epsilons times (1+|u|). These are experimental cutoffs. The starting step is only a scale estimate. Neither it nor a return code proves that the true optimum is interior. Initial gradient estimation and the optional gradient refinement can still make other calls outside this small neighbourhood. The prototype retains the local derivative for these axes. It overlaps the [parameter-order correction](../state/order.patch) in two lines. Apply the experiment on its own.

</details>

## Measurements on the published draft

| Test | Draft | Experiment | Gained | Lost |
|---|---:|---:|---:|---:|
| Direct HESSE · macOS and Linux | 720 / 2268 | 2232 / 2268 | 1512 | 0 |
| Full MIGRAD · macOS | 1635 / 1920 | 1680 / 1920 | 65 | 20 |
| Full MIGRAD · Linux | 1640 / 1920 | 1695 / 1920 | 70 | 15 |

- [Direct HESSE](curvature.cpp) checks covariance status 3 and σ within 1% at the true minimum. Six objectives, three strategies, seven widths, both ends, three units and three uncertainties. All 36 remaining misses came from a deliberately rounded cost at width 10⁶, outside the new rule. A staircase has no smooth curvature. This compares to the underlying smooth model. Calls rose from 23,604 to 27,282.
- [Full MIGRAD](fitgrid.cpp) checks validity and excess cost ≤ 0.01 against the exact constrained optimum. It includes starts at zero, outside optima, two orientations, a nuisance parameter and analytical gradients. Among passing fits targeting 1.5 with a covariance labelled accurate, errors off by over 5% fell from 55 on macOS and 60 on Linux to zero. Ten fits on each system still returned valid at the wrong cost, all targeting 0.05 at width 10¹⁴.
- A separate run with [narrow arithmetic](../../../checks/minuit2-limits/narrow.diff) on macOS lost 13 prior passes. The rounding path affects the result. Calling the new code only from the direct state overload would miss [iminuit’s actual HESSE path](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/hesse.cpp#L10-L24).
- **Next decision** · Keep the two failing regression tests and evaluate the search start separately. A genuine constrained minimum needs a feasible-direction test and a profile on the allowed side. For very noisy objectives, compare curvature across scales before trusting it.

## Reproduce

From minuit-checks with a ROOT clone containing the public PR commit

```sh
root="$HOME/code/oss/root"
git -C "$root" fetch origin refs/pull/24707/head
patches/root/hesse/run.sh "$root"
git -C "$root" archive 69784e8243adead44187addc5d2a9c233203d022 \
  math/minuit2 math/mathcore/{inc,src} core/foundation/inc LICENSE LGPL2_1.txt |
  patches/root/test.sh - patches/root/hesse/spacing.patch
```

[The comparison](run.sh) accepts an optional second argument for per-case text tables. Both new GoogleTests fail with the original HESSE implementation. With the proposal, 16 GoogleTests, 14 standalone CTests and four covariance cases passed on macOS arm64 (Clang 21) and Linux x86-64 (GCC 16.2). Passing these tests alone misses the search regressions above.
