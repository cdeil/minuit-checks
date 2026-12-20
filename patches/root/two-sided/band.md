# ROOT #24707 · how close is close?

**Review [the outer 1%](percent.patch) with [the Intel test change](sine-test.patch).** This keeps the draft's precision on tiny distances, retains the original calculation in the middle 98% of an interval and passes the two [RooFit files](ci.md) unchanged. The narrower alternative is still the best match to earlier fit trajectories. This choice affects rounding only. It never moves the start by 1%.

## Why change the switch?

Set the limits to [0, 1]. A point one millionth from zero is well outside the old guard. In ordinary double precision the calculation of 1 + sin(u) there subtracts nearly equal numbers. It loses about six decimal digits. The [draft](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/MnParameterTransformation.cxx#L38-L78) uses a half-angle identity on the way in and a cosine identity on the way out.

| Use the stable formulas … | At each end | Middle with unchanged arithmetic | Linux RooFit |
|---|---:|---:|---:|
| [Draft](https://github.com/root-project/root/pull/24707) | 25% | 50% | 139/141 |
| [Old guard only](../../../checks/minuit2-limits/narrow.diff) | ≈ 0.0000015% | ≈ 99.999997% | 141/141 |
| [Proposed switch](percent.patch) | 1% | 98% | 141/141 |

At 1% the small difference is 0.02, so cancellation in the plain formula outside this band costs about two decimal digits at most, for a unit interval starting at zero. The same switch |sin(u)| ≥ 0.98 works in both directions. This is a practical choice. There is no unique best threshold. The guard-only change has the advantage that it preserves old results outside the original band.

### Check the arithmetic alone

[Convert to the stored double angle and back](distances.cpp) for up to 2,048 distances per decade, from both ends of [0, 1] and [−1, 0] respectively. Worst relative errors in distance when the transforms also use doubles. The rounded results below agree on Apple silicon, Linux x86-64 and WebAssembly.

| Fraction of interval | Old guard only | Outer 1% | Draft |
|---|---:|---:|---:|
| 10⁻² to 10⁻¹ | 5.1 × 10⁻¹⁵ | 5.1 × 10⁻¹⁵ | 1.8 × 10⁻¹⁵ |
| 10⁻⁶ to 10⁻⁵ | 5.0 × 10⁻¹¹ | 1.6 × 10⁻¹³ | 1.6 × 10⁻¹³ |
| 10⁻⁸ to 10⁻⁷ | 3.6 × 10⁻⁹ | 1.7 × 10⁻¹² | 1.7 × 10⁻¹² |
| 10⁻¹² to 10⁻¹¹ | 1.5 × 10⁻¹⁰ | 1.5 × 10⁻¹⁰ | 1.5 × 10⁻¹⁰ |

The last row is inside even the smallest band. Rounding the stored angle now dominates. [Try the formulas](https://christophdeil.com/minuit-checks/transforms/precision.html).

### Check the fits

Each cell shows macOS / Linux with the platform's native long double. Require solver success and an excess cost of at most 0.01. The grids deliberately stress limits. Counts do not estimate failure rates in applications.

| Build | [Two parameters](../../../checks/maps/native.cpp) / 1,344 | [Wide intervals](../hesse/fitgrid.cpp) / 1,920 | [Random fits](../boundary/sweep.cpp) / 400,000 | Random passes gained and lost vs parent |
|---|---:|---:|---:|---:|
| Parent | 1,041 / 1,216 | 1,270 / 1,510 | 386,927 / 386,907 | — |
| Draft | 1,222 / 1,231 | 1,635 / 1,640 | 386,973 / 386,905 | +254 −208 / +105 −107 |
| Old guard only | 1,219 / 1,231 | 1,644 / 1,635 | 386,927 / 386,907 | +0 −0 / +0 −0 |
| Outer 1% | 1,223 / 1,231 | 1,635 / 1,640 | 386,923 / 386,911 | +45 −49 / +25 −21 |

- **Where the 1% choice helps.** It retained all draft passes across both targeted grids on both machines. In the first grid the old guard had 9 / 8 accepted misses. The 1% choice and draft each had 4 / 4. In Wasm the 1% choice passed 1,231 with either precision. With forced double the draft passed 1,232.
- **Where it costs something.** Compared with the parent the 1% change lost 15 / 20 passes on wide intervals. The old guard lost 4 / 5. In 400,000 random fits the 1% change affected 94 / 46 pass decisions, about a fifth as many as the draft. The last 200,000 used fresh seeds. Small arithmetic changes can still change a search.
- **What remains.** The 1% switch leaves the displacement of starts, flat slopes and HESSE steps unchanged. The [offset Gaussian](../edm/) still compares two failed fits. Test that separately.

## Replay

From minuit-checks with the [public revisions](README.md), CMake and C++17. The optional Wasm command requires an active Emscripten environment and Node. It runs the first grid and arithmetic study. [The driver](../../../checks/maps/native.sh) uses temporary archives. [The extra runs](band.sh) use seeds 24709, 24710, 24715 and 24716. Append an output directory to keep the rows.

```sh
root="$HOME/code/oss/root"
BANDS=1 checks/maps/native.sh "$root"
BANDS=1 WASM=1 checks/maps/native.sh "$root"
# Linux x86-64 only, with the dependencies in ci.md
patches/root/two-sided/x87.sh "$root"
patches/root/two-sided/roofit.sh "$root"
```

Apply both patches to a disposable copy of [69784e8](https://github.com/root-project/root/commit/69784e8243adead44187addc5d2a9c233203d022). Choose either this variant or the old guard. Both test changes together passed 14 GoogleTests on both native platforms plus 14 macOS CTests. The new distance test fails on the guard-only conversion on Apple silicon. The same-precision sine comparison passes in the Linux x87 experiment. Full ROOT CI and native Intel Mac remain unverified.
