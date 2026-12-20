# The same fit in different units

**Start with [the scalar test](scalar.patch).** A well-determined minimum can look flat just because the user chose different units. [The seed change](seed.patch) is a separate proposal. Neither changes the public API.

## A fit that succeeds without moving

Use a free parameter X, a step of 0.1s and F = ((X/s − 1.5)/0.1)². Starting at X/s = 0.3 gives F = 144. The answer is 1.5 ± 0.1. On [ROOT 13fa475](https://github.com/root-project/root/tree/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2) with default MIGRAD

| s | X/s returned | σ/s | Valid | Accurate covariance |
|---:|---:|---:|:---:|:---:|
| 1 | 1.5 | 0.1 | yes | yes |
| 10¹² | 0.3 | 1.414 × 10⁻¹² | yes | no |
| 10¹², both changes | 1.5 | 0.1 | yes | yes |

Changing units divides curvature by s². At s = 10¹² it is 2 × 10⁻²², small but perfectly usable. Across the specified step the cost changes by one at the minimum. The problem also appears with a lower limit. It does not need the sine transformation or #24707.

1. [MnPosDef](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnPosDef.cxx#L86-L98) replaces a positive 1 × 1 entry below machine precision by 1. That spoils HESSE and the estimated distance to the minimum. The patch keeps positive normal scalars. A positive scalar has condition number one, independent of units. Retain the fallback for zero, negative and subnormal entries.
2. [MnSeedGenerator](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/MnSeedGenerator.cxx#L75-L95) separately substitutes 1 for the inverse of small curvature, also with analytical derivatives. When the measured curvature is tiny and positive, compare it with the expected curvature over the supplied step in internal coordinates. Reuse ROOT's [initial step estimate](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/src/InitialGradientCalculator.cxx#L25-L77). This matters especially for strategy 0, which can finish before a HESSE pass detects the wrong minimum.

## Results

[Quadratic probe](strategy.cpp) · 1 or 2 parameters × 3 strategies × numerical or analytical derivatives × 5 units. Valid fits within 0.01 of the minimum cost rose from 44/60 to 52/60 with the scalar fix, 56/60 with the seed change and 60/60 with both.

[Wider probe](models.cpp) · quartic, curved valley, correlated quadratic and three Poisson counts from a power law plus background. Each has a known optimum. Vary strategy, limits, units, start, step and an additive cost offset. A pass requires a valid minimum and excess cost below 0.01, allowing 10⁻⁸ for negative roundoff. “Valid misses” are reported valid but fail that cost check. This criterion does not test uncertainty calibration.

| Choice | Pass / 2160 macOS | Pass / 2160 Linux | Valid misses on each | Lost prior passes on each |
|---|---:|---:|---:|---:|
| Baseline | 1940 | 1949 | 176 | — |
| Scalar fix | 1982 | 1991 | 128 | 0 |
| Seed change | 2063 | 2063 | 59 | 0 |
| Both | 2084 | 2084 | 35 | 0 |
| Baseline, rescale by power of ten | 2150 | 2150 | 0 | 4 |
| Baseline, rescale by supplied step | 2155 | 2155 | 0 | 2 |

The last two rows simulate changing x units before calling ROOT, including the limits and step. They use plain C++, with the same linear rule as [Gammapy’s default](../../../checks/scaling/) in the first case. These synthetic cases deliberately repeat each problem in five units. Rescaling makes many identical. The totals describe this grid, not success rates for scientific fits. On macOS the two patches together increased total calls from 104,688 to 106,008.

**Recommendation.** Keep the model’s scale in Gammapy. Test an explicit step-based normalization in a wrapper before considering an iminuit default. A good step helps at zero where a power of ten from the start cannot. A poor step can also hurt. In ROOT, first remove unit-dependent absolute decisions where the problem is clear. Review the seed change against noisy objectives and supplied covariance matrices. It still has a fallback when curvature is unresolved. The separate negative-curvature search and the two-sided starting rule are unchanged.

## Reproduce

From minuit-checks with a ROOT clone containing the public base commit, Bash, CMake, Git, awk and a C++17 compiler

```sh
root="$HOME/code/oss/root"
patches/root/scaling/run.sh "$root"
patches/root/test.sh "$root" patches/root/scaling/*.patch
```

The [comparison](run.sh) uses temporary archives. An optional second argument saves per-case text tables under the supplied directory. ROOT can print diagnostic messages on difficult cases. Both new unit tests fail on the base. The [full standalone replay](../#reproduce) includes both patches. Tested on macOS arm64 with Apple Clang 21 and Linux x86-64 with GCC 16.2.
