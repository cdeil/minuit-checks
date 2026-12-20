# Measure the angle from the closer limit

**Experiment for review.** Keep the sine curve. Change where the internal coordinate starts at zero. In a wide interval, this lets MIGRAD take small steps in x near the chosen end. When the fit crosses the interval the other end becomes hard to resolve. A restart helps. Two previously good fits still fail.

[Real ROOT C++ fits](coordinates.cpp) · [Coordinate and derivative](Axis.h) · [Direct HESSE measurements](probes.cpp) · [ROOT #24707](../two-sided/)

## Why try it?

Fit F = (x − 1.5)² inside [0, W], starting at 1.5 with step h = 0.1. The uncertainty from the curvature is 1. For W = 10¹⁴, [the public ROOT draft](https://github.com/root-project/root/tree/69784e8243adead44187addc5d2a9c233203d022/math/minuit2) gets the centre right. Both initial HESSE probes land on the same side of it.

| Coordinates | First x | Next two x values | σ from covariance |
|---|---:|---|---:|
| Public draft | 1.500 | 24.699 and 6.352 | 0.547 |
| Local angle, scaled by the step | 1.500 | 1.501 and 1.499 | 1.000 |

The next representable ROOT angle changes x by only 2.7 × 10⁻⁹ here. There is ample precision for a step of 0.001. The main problem at this width is how HESSE **chooses** the step. At W = 10³² the stored angle itself is too coarse. Its next neighbour changes x by 4.38 on macOS arm64.

## What changes?

Let d be the distance to the end closer to the start, measured from that same end throughout a fit. For the lower end d = x − a, for the upper end d = b − x. Let W = b − a.

- **ROOT** uses x = a + W (1 + sin u) / 2. At the lower limit u = −π/2.
- **Angle** uses d = W sin²(v). At the lower limit v = 0 when anchored there. This is the same curve with v = (u + π/2) / 2. Use the reflected curve when anchored at the upper end.
- **Scaled** uses v = t √(h/W). Near the chosen end d ≈ h t². Changing the units of d, h and W together leaves t unchanged.
- **Cubic** is a control with a linear middle. For distance in internal units t from the nearer endpoint use d/h = t²(1 − t/3) until t = 1, then t − 1/3. Reflect at each end. It performed worse on long searches.

All use the same ROOT MIGRAD binary. The three alternatives supply an unconstrained internal parameter and convert inside the cost function, including the gradient. This also bypasses ROOT's displacement of the start and its special step rules for bounded parameters. The comparison cannot assign every gain to the angle alone. We do not expose this wrapper as a general solver. It lacks native limit metadata for MINOS and contour calculations.

## What worked?

Each pair below uses the same model with two starting points. One is near the target end and one is in the opposite half. The 5,000 pairs use an independent seed after developing the checks on 1,500 pairs. Values are passing fits on macOS arm64. The last column counts prior passes lost in the opposite half.

| Method | Near / 5,000 | Opposite / 5,000 | Lost |
|---|---:|---:|---:|
| ROOT draft | 4,028 | 3,946 | 0 |
| ROOT draft with extra checks | 4,027 | 4,029 | 31 |
| Scaled angle | 4,983 | 3,655 | 388 |
| + restart from the closer end | 4,983 | 4,917 | 43 |
| + inward check | 5,000 | 4,918 | 42 |
| + physical search on unreliable results | **5,000** | **4,992** | **2** |
| Plain angle with all checks | 4,999 | 4,989 | 1 |
| Cubic with all checks | 5,000 | 4,783 | 62 |

The **restart** repeats the fit from the returned point after crossing the midpoint when W > 10⁶ h. The **inward check** tries 1, 0.1, 0.01 and 0.001 times the step when within one step of an endpoint. If invalid or missing an accurate covariance, the **physical search** first tries exponentially increasing feasible moves along x with y fixed. A lower cost triggers a retry. The thresholds are experimental. A direction that also requires a change in y can be missed.

| Fresh pairs · scaled with all checks | macOS arm64 | Linux x86_64 |
|---|---:|---:|
| Near · passes before → after | 4,028 → 5,000 | 4,017 → 5,000 |
| Opposite · passes before → after | 3,946 → 4,992 | 3,949 → 4,992 |
| Opposite · missed despite reporting valid | 55 → 0 | 62 → 0 |
| Opposite · good fit and σ within 1% / 3,654 | 1,796 → 3,617 | 1,794 → 3,619 |
| Opposite · total calls | 955,789 → 1,063,526 | 959,794 → 1,064,337 |
| Near · total calls | 507,651 → 230,571 | 506,840 → 230,571 |

**Hold for further work.** Both machines lost the same two prior passes, with widths 2.0483 × 10¹⁵ and 6.1430 × 10¹³. Both are coupled fits with an optimum on a boundary. The eight misses differ in part between platforms. Seven on each platform ran past the nominal call budget. MIGRAD can finish iterations past its limit. The limit of 1,000 is shared across retries. The wrapper counts extra probes, excludes analytic gradient calls and scores the returned parameters separately.

A correct minimum can still have an unusable uncertainty. At the exact limit the derivative is zero. Propagating the covariance with it gives zero even when allowed values extend far into the interval. Use a one-sided profile there. For the σ check above we require an interior target at least one σ from both ends, a passing fit, an accurate covariance flag and the correct local curvature. A quartic term can change the profile interval while leaving local curvature unchanged.

## Reproduce

[Interactive plots](https://christophdeil.com/minuit-checks/scaling/angle.html) use the recorded macOS results. To update the page, save the runner’s standard output to a file and run `node patches/root/coordinates/record.mjs /path/to/output > docs/scaling/angle.json`.


With a ROOT clone containing the public PR commit, CMake, C++17, Bash and awk

```sh
root="$HOME/code/oss/root"
git -C "$root" fetch origin refs/pull/24707/head
patches/root/coordinates/run.sh "$root"
```

An optional second argument saves per-fit rows. The [runner](run.sh) builds in a temporary archive, checks the [inverse, reflections and derivatives](test.cpp), and uses [the same scoring](score.awk) on ten variants. Apple Clang 21 and GCC 16.2, Release. One nonfinite trial on the Mac in each of the two ROOT modes counted as a failure. The [earlier grid](../hesse/) had 1,635 and 1,640 passes out of 1,920 on the two machines. Scaled with all checks passed all 1,920. All ten variants passed the extra 1,000 interior controls on the Mac.

The cost is z² + q z⁴ with z = (s x − target)/σ, optionally adding (y − c z)². The sign s mirrors the interval. q is 0 or 0.1. Widths range from 10² to 10¹⁶ in the random pairs. Analytic and numerical derivatives are both exercised. The constrained answer is s x = max(0, target) and y = c z where present. Passing requires valid status and excess cost in [−10⁻⁸, 0.01]. These are intentionally difficult synthetic samples. They do not predict failure frequencies in astronomy fits.
