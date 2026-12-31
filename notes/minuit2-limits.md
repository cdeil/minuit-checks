# The Minuit2 limits fix and the failing ROOT tests

The fix for values next to a two-sided limit is [root-project/root#24707](https://github.com/root-project/root/pull/24707).
Its first run of the full ROOT test suite on 2026-12-18 failed. This page looks at why and at the ways to go on.
Nothing here is decided, and nothing was posted on the pull request.
Background: [the moved start value](../contributions/README.md).

## Update after testing the fits

Both [smaller bands](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/band.md) passed 141/141 Linux RooFit tests. I would now review the outer 1% first. The original narrow prototype preserved the most earlier results. It also left a rounding problem just outside its threshold and more fits claiming success at the wrong point on the small two-parameter grid. The [Intel follow-up](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/ci.md) is independent.

## Initial assessment

- **Why the tests fail:** the submitted formulas are used for half of the parameter range, not only next to a limit,
  and there they round the last bit differently from the old ones.
- **The tests ask for more than Minuit2 promises.** One expects a value to come back bit for bit after a conversion to
  internal coordinates and back. The old formulas do that for only 55 to 72 % of all values; the test passes because
  of the two numbers it uses. So adapting the tests would be defensible.
- **Original proposal.** Use the new formulas only inside the band next to a limit, where the old
  code moved the value, and leave everything else untouched. A prototype gives results that are bit for bit those of
  the old code outside the band, on 7.7 million values, and it fixes the reported problem just as well.
- **What the narrow fix gives up:** better precision for distances just outside the band, between 1.5·10⁻⁸ and about
  10⁻³ of the range.

## What failed

| Test | Platforms | What it checks | What it got |
|---|---|---|---|
| RooFit `TestStatisticTest.EmptyData` | all 19 | After a fit on empty data, `sigma` is exactly 2 (`EXPECT_EQ` on a `double`) | 2.0000000000000004 |
| RooFit `LikelihoodGradientJobTest.Gaussian1DAlsoWithLikelihoodJob`, one of its cases | 14 of 17 | Two ways of minimizing agree to a relative 10⁻¹⁰ | `mu` differs by 1.5·10⁻⁹ |
| Minuit2 `TwoSidedTransformationNearLimit`, new in the pull request | Intel macOS only | The new formula agrees with the plain one to 10⁻¹⁴ for internal values up to 10¹² | Differences up to 2·10⁻⁹ |

Four more failures on one macOS runner are graphics tests and unrelated.

Both RooFit tests depend on the same property: a value that is converted to internal coordinates and back comes out
unchanged. The Intel macOS failure is separate. The reference uses the double sine and the implementation
uses the long-double sine. An [x87 experiment](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/ci.md#intel--different-sine-overloads)
reproduces all three differences even with the narrow formula, which uses no cosine for these inputs.

## Why results change away from the limits

The old formulas lose small distances to a limit to rounding. The submitted version replaces them by exact ones
wherever the internal sine is at least 0.5 in size, which is every value closer than a quarter of the range to either
limit. That is half of all values. The pull request text says that results change "near a two-sided limit". That is wrong.

## How often does a value survive the round trip?

Two million random values per range in six ranges, by distance to the nearer limit as a fraction of the range.
"Narrow" is the prototype described below. Script: [checks/minuit2-limits/rt.cxx](../checks/minuit2-limits/rt.cxx).

| Distance to the nearer limit | Old | Submitted | Narrow |
|---|---|---|---|
| 0.067 to 0.5 | 71.6 % | 65.8 % | 71.6 % |
| 10⁻³ to 0.067 | 56.8 % | 66.9 % | 56.8 % |
| 10⁻⁶ to 10⁻³ | 55.3 % | 68.6 % | 55.3 % |
| 1.5·10⁻⁸ to 10⁻⁶ | 55.2 % | 74.5 % | 55.2 % |
| Below 1.5·10⁻⁸ (the band) | 0 %, the value is moved | 75.0 % | 75.0 % |
| `sigma` = 2 with limits (0.01, 10), as in the RooFit test | 2 | 2.0000000000000004 | 2 |

- The old code is exact for a bit more than half of all values. The RooFit test passes because 2 is one of them.
- The submitted version is exact more often overall, but not for 2.
- Outside the band the narrow version is the old code: the checksums of all internal and external values are identical.
- Just outside the band, the old formulas are off by up to 3·10⁻⁹ of the distance, the submitted ones by 3·10⁻¹².

## Options

| Option | What it means | For | Against |
|---|---|---|---|
| 1. Narrow fix | New formulas only inside the band (closer than 1.5·10⁻⁸ of the range to a limit) | No result changes anywhere else, no RooFit test is touched, easy to review: "identical outside the band" | Distances just outside the band keep today's precision |
| 2. Keep the submitted formulas, adapt the tests | Loosen two RooFit tests, repair the new test for Intel macOS | Slightly better precision in a wider region | Changes the last bit of half of all parameter values in every fit with two-sided limits. Other projects with tight reference values would see the same. Changing RooFit tests in a Minuit2 fix needs their owners |
| 3. Only stop moving the value, keep the old formulas | Smallest code change | | Not enough: with limits (10⁻¹⁵, 10¹²) the value 1.5 comes back as 1.50002. Seen by accident with a half-applied patch |
| 4. Leave Minuit2 alone | Warn in iminuit instead ([#1260](https://github.com/scikit-hep/iminuit/pull/1260)) | No risk in ROOT | `hesse()` keeps moving values |

Bit-for-bit agreement is not a goal in itself, and the tests could be changed. The reason for option 1 is that a fix
for a narrow band should not change results outside it, and here this can be shown instead of argued.

## The narrow prototype

In `Int2ext` and `Ext2int` the old lines stay as they are. Only inside the branch that used to move the value, the
exact formulas are used for values strictly inside the limits. The minimizers still move their start, as in the
submitted version.

Checked on macOS so far:

| Check | Result |
|---|---|
| Unit tests of Minuit2, with one added check that the two RooFit values come back unchanged | 14 of 14 pass. The submitted version fails the added check, the old code fails the two tests of the fix |
| 14 standalone CTests, compiler warnings | Pass, none |
| 3000 random fits per start band | Output file identical to the old code |
| `MnHesse` next to a limit | As with the submitted version inside the band |
| iminuit `develop` built against it | 877 tests pass. The example of [#1106](https://github.com/scikit-hep/iminuit/issues/1106) keeps 1.5 after `hesse()` for upper limits of 10⁹ and 10¹² |

### Follow-up on Linux and macOS

The [interactive comparison](https://christophdeil.com/minuit-checks/limits/) and
[compiled replay](../checks/minuit2-limits/replay.sh) cover the transform alone.
The standalone Minuit2 build also includes the minimizer changes from
[the original patch](https://github.com/root-project/root/commit/69784e8243adead44187addc5d2a9c233203d022).
The narrower version passed all 14 GoogleTest cases and 14 CTests on Apple silicon
(Apple Clang 21, C++17) and Linux x86-64 (GCC 16.2.1, C++20).
The extended round-trip test failed against both stock and the original patch on Linux.

On Linux, [rt.cxx](../checks/minuit2-limits/rt.cxx) produced matching stock and narrow checksums
for 7,719,419 sampled values outside the band. Within the band, 75.00% of 4,280,581
samples came back exactly, up from 0.00%. Exact fractions differ by platform.
The random fit sweep showed a small difference on Linux. For each of four starting
bands between 10⁻¹⁶ and 10⁻⁸·⁹ of the interval, the number of fits flagged valid
with cost greater than 0.01 above the true minimum stayed at 85 out of 3000.
Invalid fits went from one to zero, and mean calls from 76.2 to 76.3.

A [Linux RooFit replay](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/ci.md) reproduced both failures on the submitted version
and passed all 141 active cases in both test files with the narrow patch. A [separate test change](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/sine-test.patch)
addresses the large-angle mismatch at the original tolerance. Full ROOT CI and Intel macOS remain unverified.

### A separate HESSE problem

The [recorded probe pairs](https://christophdeil.com/minuit-checks/limits/#hesse)
separate two questions. Does the conversion keep the requested minimum?
Do the finite differences still measure its local curvature?

For `F = (x − 1.5)²`, `Up = 1`, the exact error is 1. With an upper bound
of 10¹⁴ the narrow conversion keeps the center near 1.5. HESSE then steps to
6.35 and 24.70. The negative angular step crosses the turning point, so both
evaluations land to the right of the minimum. The reported error is 0.54737
and the state is valid.

The [isolated step experiment](../checks/minuit2-limits/hesse) limits both
the initial step and its floor. This gives 0.99999 here. In the [extended comparison](https://christophdeil.com/minuit-checks/limits/#steps)
at 10¹⁴ the result for a correlated pair is 1.02061. Enabling symmetric mixed
derivatives as well gives 0.99994. A cost rounded to 0.001 gives 0.94868.
The [50 native runs](../docs/limits/stress.tsv) show why a fixed percentage
needs more testing with noise, both endpoints and custom precision.
Keep this investigation separate from the conversion patch.

## Open points

- Just outside the band nothing improves. With the minimum at 1.6·10⁻⁸ of the range, the first call of Hesse is at
  0.999999999 times the value, as today.
- `Int2ext` has no precision argument, so its band is the one for the default precision. A user-defined precision
  changes the band only in `Ext2int`.
- Exactly at the edge of the band, the old and the new check for "next to a limit" can disagree about moving the start
  of a minimizer. This is in the pull request description already.
- The merged fix for one-sided limits ([root-project/root#24613](https://github.com/root-project/root/pull/24613))
  changed its formulas for all values and passed the tests. No ROOT test seems to compare one-sided parameters that tightly.
