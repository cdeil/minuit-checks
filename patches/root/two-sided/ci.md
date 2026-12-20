# ROOT #24707 · two separate CI failures

**Recommendation.** Compare [the outer 1%](band.md) with the [old guard only](../../../checks/minuit2-limits/narrow.diff). Both avoid the two RooFit failures. The 1% choice gives smaller rounding errors and the old guard gives fewer changes to previous fits. Also apply [a test-only change](sine-test.patch) to compare the same sine overload on Intel. The tolerance stays at 10⁻¹⁴. No RooFit assertion changes. Keep search and uncertainty changes separate.

| Source | Empty data | Gaussian, 12 configurations | Large angles, Linux x87 experiment |
|---|---:|---:|---:|
| [Parent](https://github.com/root-project/root/commit/13fa4754e611b6dafe036acd253b5e841ea5b4d2) | Pass | 12 pass | Test absent |
| [Draft](https://github.com/root-project/root/commit/69784e8243adead44187addc5d2a9c233203d022) | Fail | 11 pass | 3 mismatches |
| Draft with narrow conversion | Pass | 12 pass | 3 mismatches |
| Draft with outer 1% | Pass | 12 pass | 3 mismatches |
| Either smaller band and same-precision test | Unchanged | Unchanged | Pass |

## RooFit · actual fits

[EmptyData](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/roofit/roofitcore/test/testTestStatistics.cxx#L266-L297) expects σ = 2 to survive both the unbinned and binned fits. The draft returns **2.0000000000000004** in both. The narrow conversion keeps the original arithmetic here.

[Gaussian1DAlsoWithLikelihoodJob](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/roofit/roofitcore/test/TestStatistics/testLikelihoodGradientJob.cxx#L513-L591) compares two minimizations. With one worker, seed 3 and offsetting enabled, their μ values differ by **1.51963 × 10⁻⁹** against a tolerance of 2.46826 × 10⁻¹⁰. The same configuration failed 20/20 repeats on the draft and passed 20/20 on each of the parent and narrow builds. The exact failure depends on the platform.

**A passing comparison can hide two failed fits.** [The offset Gaussian case](../edm/) returns −2.47 and zero uncertainty on both sides, even on the parent. The existing test expects a matrix error. Keep any follow-up independent of #24707. A separate proposal recovers 0.007514 ± 0.010000 and checks both fits succeeded, keeping the original tolerances.

### Replay both test files

| Minuit2 library | Statistics | Gradient | Total |
|---|---:|---:|---:|
| Parent | 41/41 | 100/100 | 141/141 |
| Draft | 40/41 | 99/100 | 139/141 |
| Narrow | 41/41 | 100/100 | 141/141 |
| Outer 1% | 41/41 | 100/100 | 141/141 |

[Run on Linux x86-64](roofit.sh) with Bash, uv, Git, GCC, GNU tools and GoogleTest with GoogleMock installed. The ROOT checkout must contain the parent and draft revisions.

```sh
patches/root/two-sided/roofit.sh /path/to/root
```

The script [builds RooFit, RooFitCore and RooFitMultiProcess](roofit-libs.sh) from the draft once. It then builds each full Minuit2 shared library with its ROOT dictionary, checks which libraries are loaded and runs both unchanged test files. The [ROOT 6.42.02 wheel](https://pypi.org/project/root/6.42.2a1/) for Python 3.14 supplies the remaining libraries in a temporary directory. A failing empty-data result for the draft is a required positive control. For a faster check, `ROOFIT_SOURCE=0` uses the wheel's RooFit and selects just the 13 cases in the first table.

**Scope.** These are the active CPU tests in two files. One gradient test is disabled upstream. An earlier run using the wheel's RooFit libraries failed three additional statistics tests even on the parent. All three passed with matching sources. The [eleven independent fixes](../) on the parent also passed 141/141 in a separate build.

Recorded on Linux x86-64 with GCC 16.2.1, C++20 and GoogleTest 1.18.0. The dictionary generator warned that the host standard library was newer than the one used to build the wheel. The 85 parent Minuit2 headers matched the wheel.

## Intel · different sine overloads

The [CI annotation](https://github.com/root-project/root/runs/155178667899) reports the following absolute differences. On Linux, replacing only the long-double sine and cosine in a test executable with the x87 hardware instructions reproduced all three.

| Internal angle | Draft and narrow against double sine | Both against long-double sine |
|---:|---:|---:|
| −2 × 10⁹ | 2.0810 × 10⁻¹² | Within 10⁻¹⁴ |
| 10⁸ | 9.3703 × 10⁻¹⁴ | Within 10⁻¹⁴ |
| 10¹² | 2.0378 × 10⁻⁹ | Within 10⁻¹⁴ |

The original test passes a double to `Int2ext`. Its argument is promoted to long double, so the implementation calls the long-double sine. The reference calls the double sine directly. For huge arguments the two routines can reduce the angle differently. At these three inputs the narrow implementation uses the plain sine formula alone. The discrepancy persists even without cosine.

Use a long-double loop variable for the reference as well. This checks equivalence to the plain formula in the same arithmetic, with the original inputs and tolerance. The separate tests of known small distances and their derivatives remain independent. This experiment makes no claim that x87 is the most accurate way to compute a sine. It reproduces the observed numbers without establishing the exact implementation on the Intel Mac runner.

```sh
patches/root/two-sided/x87.sh /path/to/root
```

[The script](x87.sh) needs Linux x86-64, GCC, CMake and GoogleTest. It links [two x87 instructions](x87.cpp) only into its diagnostic executables. The native tests with the test patch passed 14/14 for all three variants on Linux. On Apple silicon the narrow build with the test change also passed 14/14 and 14 standalone CTests. Intel macOS and full ROOT CI remain unverified.

## Review the changes

For the 1% version, apply [percent.patch](percent.patch) and [sine-test.patch](sine-test.patch) directly to the draft. The alternative below uses the old guard.

The narrow diff is relative to the **parent's transformation file**. The test patch applies to the **draft**. In a disposable checkout of 69784e8, with `checks` pointing to the absolute path of minuit-checks, the candidate can be reconstructed as follows.

```sh
git show 13fa4754e611b6dafe036acd253b5e841ea5b4d2:math/minuit2/src/MnParameterTransformation.cxx > math/minuit2/src/MnParameterTransformation.cxx
git apply "$checks/checks/minuit2-limits/narrow.diff"
git apply "$checks/patches/root/two-sided/sine-test.patch"
git diff --check
```

If the narrow implementation is already present, only the last patch is needed. Neither script writes to the original ROOT checkout.
