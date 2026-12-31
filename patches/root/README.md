# ROOT Minuit2 review

- **[The queue: eleven pull requests, checked together](queue-0102/)** · order, overlaps, validation of the merged tree.
- **[Six more changes, January 2](jan02/)** · large function values, NaN, the accurate flag, HESSE budget, RooFit status, EDM goal.
- [Two-sided limits and #24707](two-sided/) · compare the draft with its parent, the old guard and [an outer 1% switch](two-sided/band.md).
- [Stopping at the wrong limit](boundary/) · physical direction check, [post-fit tests](boundary/strategy.md) and a separate call counter fix.
- [Failed fits that agree](edm/) · status and search proposals plus a stronger RooFit comparison.
- [MINOS](minos/) · handle a minimum on a limit and very small step units.
- [HESSE spacing](hesse/) · experiment on #24707. Hold pending regressions in full fits. A [diagnostic](hesse/resolution.md) changes only the reported quality.
- [Scaling](scaling/) · test the same fit in different units and preserve small positive curvature.
- [Parameter state and HESSE](state/) · small independent corrections with failing examples.
- [Covariance](covariance/) · start with the round-trip test and constructor. Discuss the matrix layout separately.
- [Profile contours](contours/) · a candidate for the 24 missed points, with cost and accuracy comparisons.
- [Interface additions](interface/) · restore a user state, build a minimum from a user state, compare values. Developed and held back.

The [overview](../../overview.md#minuit2-pull-requests-in-root) lists what is submitted, merged and held back.

## Reproduce

From the minuit-checks root, with Bash, a C++17 compiler, Git, CMake, curl and shasum

```sh
root="$HOME/code/oss/root"
patches/root/test.sh "$root" patches/root/state/*.patch
core=(patches/root/{state,covariance,contours,scaling}/*.patch patches/root/minos/{exact-limit,direction}.patch)
patches/root/test.sh "$root" "${core[@]}"
patches/root/test.sh "$root" "${core[@]}" patches/root/edm/{seed,retry}.patch patches/root/boundary/{calls,inward}.patch
```

[The script](test.sh) extracts the relevant directories from [13fa475](https://github.com/root-project/root/tree/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2). Its Minuit2 subtree matches [b20684f](https://github.com/root-project/root/tree/b20684f4eb9675ce53cd568907f5441e289fed15/math/minuit2). It applies only the patches named, verifies GoogleTest against the digest pinned by ROOT and deletes the temporary build on exit. Set `GTEST_ARCHIVE` to reuse the tarball. The shell glob example uses Bash brace expansion.

The eleven patches in `core` together passed 22 GoogleTests, 14 standalone CTests and four covariance cases on both macOS arm64 (Apple Clang 21, Release) and Linux x86-64 (GCC 16.2, Debug). In a [Linux RooFit replay](two-sided/ci.md) with the combined library, all 100 active gradient tests and 41 statistics tests passed against RooFit built from the draft. Full ROOT CI and Intel macOS remain untested. The #24707 experiments use their own builds. The experimental HESSE changes are excluded from this combination.

The last command checks integration of fifteen proposals. It passed 27 GoogleTests, 14 CTests and four covariance cases on both platforms. [The larger recovery sweep](boundary/strategy.md) still found losses. Keep the search changes separate for review.
