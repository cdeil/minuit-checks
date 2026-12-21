# Three ROOT Minuit2 regressions

Each patch targets [ROOT 13fa475](https://github.com/root-project/root/tree/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2) independently. All three tests failed on that revision. They also apply without #24707.

**State of 2026-12-22.** Limits: submitted as [ROOT #24773](https://github.com/root-project/root/pull/24773). Parameter order: merged as [ROOT #24754](https://github.com/root-project/root/pull/24754). Gradient only: submitted as [ROOT #24781](https://github.com/root-project/root/pull/24781).

| Direct C++ operation | Before | With patch |
|---|---|---|
| Set the same limits [0, 4] again at 1.5 | Next evaluation sees 0.01 | 1.5 |
| Move a fixed bounded parameter before an unbounded one | HESSE error changes from 100,000 to 0 | 100,000 in either order |
| Supply a gradient only for F = 4x² at 0 | Direct HESSE error 0, covariance status 0 | 0.5, status 3 |

## [Reapply limits in physical units](replace.patch)

```cpp
MnUserParameterState state;
state.Add("x", 1.5, 0.1, 0., 4.);
state.SetLimits("x", 0., 4.);
double x = state.Int2ext(0, state.IntParameters()[0]);
```

[SetLimits](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnUserParameterState.cxx#L353-L396) reads the old angle −0.253 as a physical x. It sees a value below 0 and substitutes 10% of the step. The reported value remains 1.5. Rebuild the internal coordinate from the physical value under the new limits. Preserve the existing inward adjustment at or outside the bounds.

This happens far from the rounding problem in #24707. [iminuit already removes the old limits and reapplies the value and error](https://github.com/scikit-hep/iminuit/blob/e030ff15a06f50a7f15a3da3422aaa91869c427e/src/iminuit/util.py#L222-L242). Keep its workaround while it supports older Minuit2 snapshots.

## [Look up limits on the right parameter](order.patch)

For F = 10⁶ + 10⁻¹⁰ x², step 0.01, the first differences round to zero. HESSE enlarges the step until the cost changes. [Two lookups](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnHesse.cxx#L218-L281) use the position in the free list to index the full list. With a fixed bounded parameter first, x inherits its cap and HESSE gives up at 0.51. Map the index with `ExtOfInt`, as the mixed derivatives already do.

## [Respect the supplied derivatives](gradient.patch)

[Direct HESSE on a user state](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnHesse.cxx#L45-L100) asks for an analytical Hessian whenever a gradient is available. The overload operating on a function minimum already checks for both. Make the same decision in both paths. A gradient alone falls back to the existing numerical calculation. This can take more objective calls than a future implementation that differences the supplied gradient.

[Build and run all three](../#reproduce)
