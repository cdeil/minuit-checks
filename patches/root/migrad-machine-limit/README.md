# MIGRAD and MINOS at the machine limit of the EDM

**Independent replay, 2026-12-31. Hold both original changes.** A retry can report success on a one-dimensional shoulder nearly 50 `Up` above the unique minimum. Restricting the retry to the outer fit avoids changing the inner search, but still accepts this result. The original MINOS rule also accepts incorrect intervals. [Counterexample, controls and Linux replay](outer/README.md) · [Precision experiments and model-level remedies](../profile-precision/README.md)

## Earlier experiment

**State of 2026-12-24.** Developed locally and held back, not submitted. Two commits on ROOT [11a9e1b](https://github.com/root-project/root/tree/11a9e1b9e53/math/minuit2), which has [#24707](https://github.com/root-project/root/pull/24707), [#24773](https://github.com/root-project/root/pull/24773), [#24774](https://github.com/root-project/root/pull/24774), [#24775](https://github.com/root-project/root/pull/24775) and [#24791](https://github.com/root-project/root/pull/24791): [continue.patch](continue.patch) for MIGRAD and, on top of it, [minos.patch](minos.patch) for MINOS. Both came out of the review of #24774.

With a coarse precision, or with large function values at the default precision, MIGRAD cannot bring the EDM below the machine limit, `Eps2 * |FCN|`. That is 6.3e-4 of the function value with a precision of 1e-7 and 6e-8 of it by default.

## The contradiction in MIGRAD

`VariableMetricBuilder::Minimum` treats an EDM below the machine limit in three places:

1. The iteration returns such a minimum without a failure status: "Edm is limited by Machine accuracy - return current minimum".
2. The loop around the iteration and HESSE stops there: "Reached machine accuracy limit".
3. The check after the loop compares the EDM with ten times the tolerance alone, and flags the minimum as above the maximum EDM: "No convergence; Edm ... is above tolerance".

The smallest case found: `f(x, y) = 100 + x² + 10 (y - x²)²`, start at (-1, -2), precision 1e-7. `master` prints the three warnings and returns an invalid minimum at x = -0.063 ± 0.68 with an EDM of 0.0091. The machine limit is 0.063, the check accepts up to 0.002.

Two ways out:

- **Accept** ([variants/accept.patch](variants/accept.patch)): the check after the loop accepts an EDM below the machine limit, as the first two places do. This is the obvious fix, and it is wrong. The EDM of these minima is mostly right, they are not at the minimum.
- **Continue** ([continue.patch](continue.patch)): if the EDM after HESSE is below the machine limit but above what the check accepts, MIGRAD continues once from the result of HESSE. What counts as a valid minimum does not change.

## MIGRAD alone

Random fits of quadratic, quartic and Rosenbrock-like functions with 2 to 4 parameters and a known minimum, 12000 per row ([machine_limit.cxx](probes/machine_limit.cxx)). The function is computed in single precision, or in double precision with a noise as large as the precision, or exactly with function values up to the number given. "Farthest" is the largest `sqrt(2 (f - fmin) / Up)` at the returned point, which for a parabola is the distance from the true minimum in errors. "Beyond 0.3" counts the newly valid fits that are farther away than that.

| Function, precision | Strategy | Valid on `master` | farthest | Accept: newly valid | beyond 0.3 | farthest | Continue: newly valid | beyond 0.3 | farthest | calls |
|---|---|---|---|---|---|---|---|---|---|---|
| single precision, 1e-7 | 0 | 11973 | 0.14 | 26 | 6 | 6.09 | 0 | 0 | 0.00 | +0.00% |
| single precision, 1e-7 | 1 | 11978 | 0.08 | 22 | 7 | 0.96 | 21 | 0 | 0.04 | +0.14% |
| single precision, 1e-7 | 2 | 11987 | 0.08 | 13 | 6 | 3.15 | 12 | 0 | 0.14 | +0.07% |
| noise of 1e-7, 1e-7 | 0 | 11965 | 0.14 | 34 | 6 | 6.22 | 0 | 0 | 0.00 | +0.00% |
| noise of 1e-7, 1e-7 | 1 | 11979 | 0.08 | 21 | 5 | 0.88 | 19 | 0 | 0.07 | +0.11% |
| noise of 1e-7, 1e-7 | 2 | 11990 | 0.08 | 10 | 6 | 3.13 | 9 | 0 | 0.12 | +0.06% |
| single precision, 1e-10 | 0 | 12000 | 0.16 | 0 | 0 | 0.00 | 0 | 0 | 0.00 | +0.00% |
| single precision, 1e-10 | 1 | 11994 | 0.06 | 6 | 0 | 0.26 | 6 | 0 | 0.04 | +0.02% |
| single precision, 1e-10 | 2 | 11994 | 0.07 | 6 | 1 | 0.30 | 5 | 0 | 0.01 | +0.03% |
| double, default, up to 1e8 | 0 | 11993 | 0.16 | 3 | 1 | 0.35 | 0 | 0 | 0.00 | +0.00% |
| double, default, up to 1e8 | 1 | 11997 | 0.13 | 3 | 1 | 0.43 | 3 | 0 | 0.11 | +0.03% |
| double, default, up to 1e8 | 2 | 11996 | 0.05 | 4 | 1 | 0.38 | 4 | 0 | 0.01 | +0.02% |
| double, default, up to 1e10 | 0 | 11904 | 0.16 | 86 | 48 | 13.82 | 0 | 0 | 0.00 | +0.00% |
| double, default, up to 1e10 | 1 | 11942 | 0.19 | 58 | 50 | 14.09 | 37 | 0 | 0.25 | +0.62% |
| double, default, up to 1e10 | 2 | 11961 | 0.12 | 38 | 32 | 17.72 | 28 | 0 | 0.17 | +0.37% |
| double, default, up to 1e12 | 0 | 10991 | 0.32 | 940 | 460 | 53.12 | 0 | 0 | 0.00 | +0.00% |
| double, default, up to 1e12 | 1 | 11427 | 0.66 | 571 | 524 | 41.16 | 261 | 3 | 0.45 | +5.80% |
| double, default, up to 1e12 | 2 | 11543 | 1.04 | 457 | 404 | 36.81 | 255 | 5 | 0.46 | +4.12% |

- **Accept** makes 2298 fits valid. 1558 of them are more than 0.3 errors from the true minimum, 1029 more than one error. With function values of 1e10 the machine limit is an EDM of 600, so any fit that gets stuck is accepted.
- **Continue** makes 660 fits valid. None is more than 0.5 errors away. The 8 beyond 0.3 are in the last two rows, where the valid fits of `master` are up to one error away.
- All 213614 fits that are valid on `master` give the same output line with **continue**, including the number of calls. The new pass starts only where the minimum was rejected.
- 1201 fits take the new pass, with a median of 77 further calls and at most 705. The 541 that do not become valid still fail after it.
- Strategy 0 does not change with **continue**, because MIGRAD runs no HESSE there.
- The five pull requests that `master` has gained since the first measurement change none of these 532800 fits, here and in the next table.

The same for a family of 12600 smooth fits of the valley function `offset + a x² + c (y - x²)²`, with other coefficients, starts and minimum values ([valley.cxx](probes/valley.cxx)):

| Precision | Function value | Strategy | Valid on `master` | farthest | Continue: newly valid | beyond 0.3 | farthest | still invalid | calls |
|---|---|---|---|---|---|---|---|---|---|
| 1e-7 | 100 | 1 | 3117 | 0.07 | 14 | 0 | 0.00 | 19 | +0.4% |
| 1e-7 | 1000 | 1 | 2787 | 0.18 | 128 | 0 | 0.07 | 235 | +4.4% |
| 1e-7 | 10000 | 1 | 2009 | 0.24 | 156 | 0 | 0.25 | 985 | +11.7% |
| 1e-7 | 100000 | 1 | 740 | 0.27 | 135 | 1 | 0.81 | 2275 | +28.3% |
| 1e-7 | 100 | 2 | 3130 | 0.07 | 14 | 0 | 0.04 | 6 | +0.2% |
| 1e-7 | 1000 | 2 | 2976 | 0.07 | 58 | 0 | 0.07 | 116 | +1.7% |
| 1e-7 | 10000 | 2 | 2240 | 0.37 | 159 | 0 | 0.18 | 751 | +10.6% |
| 1e-7 | 100000 | 2 | 841 | 0.20 | 201 | 0 | 0.25 | 2108 | +33.0% |
| default | 1e+06 | 1 | 3131 | 0.15 | 13 | 0 | 0.01 | 6 | +0.2% |
| default | 1e+07 | 1 | 2884 | 0.15 | 86 | 0 | 0.02 | 180 | +2.6% |
| default | 1e+08 | 1 | 2371 | 0.17 | 193 | 0 | 0.24 | 586 | +12.5% |
| default | 1e+09 | 1 | 1840 | 0.48 | 295 | 1 | 0.42 | 1015 | +25.5% |
| default | 1e+06 | 2 | 3137 | 0.10 | 9 | 0 | 0.00 | 4 | +0.2% |
| default | 1e+07 | 2 | 2976 | 0.12 | 54 | 0 | 0.02 | 120 | +1.4% |
| default | 1e+08 | 2 | 2606 | 0.45 | 184 | 0 | 0.10 | 360 | +8.9% |
| default | 1e+09 | 2 | 2043 | 0.67 | 422 | 3 | 0.41 | 685 | +22.6% |

- The default precision is affected from function values of about 1e6 on.
- One newly valid fit is 0.81 errors off (precision 1e-7, function value 1e5, strategy 1). The new pass does not move there, and a second HESSE at the same point, whose matrix is forced positive definite, gives a small EDM.
- Most fits that fail here still fail: one more pass is not enough for them. It costs them a median of 34 further calls.
- The new pass can use up the calls. 97 of the 50400 fits now end at the call limit and no longer as above the maximum EDM. In the random fits above it is one.

## MINOS and contours

MINOS and `MnContours` find a crossing with a series of minimizations in the other parameters and give up if one of them is not valid. These run one strategy lower than MINOS, at strategy 0 by default, so without HESSE. At the machine limit they end in the iteration with "no improvement in line search" and an EDM a little above their tolerance, which is 0.001 Up, and nothing continues from there.

Before #24774 a fit lost the precision that the user had set, so MINOS ran with the default precision and did not meet this. Now the precision is kept, and with 1e-7 MINOS fails more often than before. **Continue** does not change that, since it acts after HESSE.

12000 fits per row, the main fit at strategy 1, each valid one followed by MINOS for the first parameter and a contour with 8 points. The reference is the fit of the same function without the offset, at the default precision. "End of the interval" compares `value + error`, which does not depend on where in the flat bottom the fit stopped. For a contour of a function with 2 parameters the function value of each point is compared.

| Function, precision | Minuit2 | Valid fits | MINOS valid | Contour complete | MINOS error off by more than 10% | largest | End of the interval off by more than 10% | largest | Contours with a point off by more than 10% |
|---|---|---|---|---|---|---|---|---|---|
| single precision, 1e-7 | before #24774 | 11978 | 11933 | 11895 | 0 | 5.8% | 0 | 0.2% | 0 of 3958 |
| single precision, 1e-7 | `master` | 11978 | 11654 | 11395 | 0 | 5.8% | 0 | 0.2% | 0 of 3898 |
| single precision, 1e-7 | continue | 11999 | 11660 | 11399 | 0 | 5.8% | 0 | 0.2% | 0 of 3898 |
| single precision, 1e-7 | continue, minos | 11999 | 11860 | 11603 | 0 | 5.8% | 0 | 0.2% | 0 of 3942 |
| noise of 1e-7, 1e-7 | before #24774 | 11979 | 11770 | 11363 | 0 | 5.8% | 0 | 1.3% | 2 of 3624 |
| noise of 1e-7, 1e-7 | `master` | 11979 | 11627 | 11322 | 0 | 5.8% | 0 | 0.2% | 0 of 3862 |
| noise of 1e-7, 1e-7 | continue | 11998 | 11636 | 11327 | 0 | 5.8% | 0 | 0.2% | 0 of 3862 |
| noise of 1e-7, 1e-7 | continue, minos | 11998 | 11857 | 11559 | 0 | 7.2% | 0 | 1.0% | 0 of 3913 |
| single precision, 1e-10 | before #24774 | 11994 | 11942 | 11885 | 0 | 4.5% | 0 | 0.1% | 2 of 3954 |
| single precision, 1e-10 | `master` | 11994 | 11977 | 11885 | 0 | 4.5% | 0 | 0.1% | 2 of 3972 |
| single precision, 1e-10 | continue | 12000 | 11983 | 11889 | 0 | 4.5% | 0 | 0.1% | 2 of 3972 |
| single precision, 1e-10 | continue, minos | 12000 | 11994 | 11928 | 0 | 4.5% | 0 | 0.1% | 3 of 3984 |
| noise of 1e-10, 1e-10 | before #24774 | 11999 | 11995 | 11983 | 0 | 4.4% | 0 | 0.1% | 0 of 3988 |
| noise of 1e-10, 1e-10 | `master` | 11999 | 11991 | 11905 | 0 | 4.4% | 0 | 0.1% | 0 of 3977 |
| noise of 1e-10, 1e-10 | continue | 12000 | 11992 | 11905 | 0 | 4.4% | 0 | 0.1% | 0 of 3977 |
| noise of 1e-10, 1e-10 | continue, minos | 12000 | 11997 | 11931 | 0 | 4.4% | 0 | 0.1% | 0 of 3985 |
| double, default, up to 1e8 | before #24774 | 11997 | 11839 | 11701 | 0 | 4.2% | 0 | 0.2% | 0 of 3944 |
| double, default, up to 1e8 | `master` | 11997 | 11839 | 11701 | 0 | 4.2% | 0 | 0.2% | 0 of 3944 |
| double, default, up to 1e8 | continue | 12000 | 11840 | 11702 | 0 | 4.2% | 0 | 0.2% | 0 of 3944 |
| double, default, up to 1e8 | continue, minos | 12000 | 11923 | 11778 | 0 | 4.2% | 0 | 0.3% | 0 of 3955 |
| double, default, up to 1e10 | before #24774 | 11942 | 11284 | 10890 | 2 | 13.1% | 0 | 0.7% | 0 of 3833 |
| double, default, up to 1e10 | `master` | 11942 | 11284 | 10890 | 2 | 13.1% | 0 | 0.7% | 0 of 3833 |
| double, default, up to 1e10 | continue | 11979 | 11301 | 10897 | 2 | 13.1% | 0 | 0.7% | 0 of 3838 |
| double, default, up to 1e10 | continue, minos | 11979 | 11536 | 11070 | 2 | 13.1% | 0 | 1.3% | 0 of 3862 |
| double, default, up to 1e12 | before #24774 | 11427 | 10648 | 10264 | 4 | 13.5% | 0 | 2.6% | 0 of 3757 |
| double, default, up to 1e12 | `master` | 11427 | 10648 | 10264 | 4 | 13.5% | 0 | 2.6% | 0 of 3757 |
| double, default, up to 1e12 | continue | 11688 | 10797 | 10368 | 6 | 13.5% | 0 | 2.6% | 0 of 3805 |
| double, default, up to 1e12 | continue, minos | 11688 | 11085 | 10522 | 7 | 13.5% | 0 | 2.6% | 0 of 3835 |

### The rule

[minos.patch](minos.patch): `MnFunctionCross` uses a minimum that MIGRAD returns as above the maximum EDM if

1. its EDM is below the machine limit,
2. its EDM is below 0.01 Up, the tolerance of the crossing search on the function value, and
3. MINOS starts from a fit with an accurate covariance (covariance status 3: after HESSE, or where MIGRAD itself rates its matrix as accurate).

With the default precision, 1 and 2 can only hold together for function values above 1.7e4 Up. Below that nothing can change.

- With a precision of 1e-7 it brings back about three quarters of the MINOS results that were lost (11654 to 11860 of 11933) and more than was lost with noise (11627 to 11857, 11770 before). Contours come back in part (11395 to 11603 of 11895).
- With the default precision and large function values MINOS gains too (11284 to 11536 for values up to 1e10).
- In these random fits no end of a MINOS interval is more than 2.6% of the error away from the exact one, in any row and with the main fit at strategy 0, 1 or 2. The few MINOS errors that are off by more than 10% belong to fits that stopped away from the minimum: the interval is right, its split into lower and upper error is not. Their number goes from 6 to 8 with **continue** and to 9 with the rule at strategy 1 (5, 8 and 11 at strategy 2).
- All 350767 MINOS results and all 238086 complete contours that are valid with **continue** are the same with the rule. It only acts where MINOS gave up.

All seven rows together, 84000 fits per strategy of the main fit, with the variants below:

| Strategy of the main fit | Minuit2 | MINOS valid | Contour complete | MINOS error off by more than 10% | largest | End of the interval off by more than 10% | largest | Contours with a point off by more than 10% |
|---|---|---|---|---|---|---|---|---|
| 0 | before #24774 | 80992 | 79676 | 7 | 14.9% | 0 | 4.4% | 6 of 26844 |
| 0 | `master` | 80568 | 79119 | 7 | 14.9% | 0 | 2.4% | 8 of 27029 |
| 0 | continue | 80568 | 79119 | 7 | 14.9% | 0 | 2.4% | 8 of 27029 |
| 0 | continue, minos | 80608 | 79149 | 7 | 14.9% | 0 | 2.4% | 8 of 27029 |
| 0 | continue, minos-any-covariance | 81628 | 80014 | 8 | 14.9% | 0 | 2.5% | 10 of 27218 |
| 0 | continue, minos-unbounded | 82707 | 80435 | 10 | 14.9% | 1 | 12.2% | 11 of 27292 |
| 0 | continue, minos-contours | 80608 | 79167 | 7 | 14.9% | 0 | 2.4% | 8 of 27029 |
| 1 | before #24774 | 81411 | 79981 | 6 | 13.5% | 0 | 2.6% | 4 of 27058 |
| 1 | `master` | 81020 | 79362 | 6 | 13.5% | 0 | 2.6% | 2 of 27243 |
| 1 | continue | 81209 | 79487 | 8 | 13.5% | 0 | 2.6% | 2 of 27296 |
| 1 | continue, minos | 82252 | 80391 | 9 | 13.5% | 0 | 2.6% | 3 of 27476 |
| 1 | continue, minos-any-covariance | 82252 | 80391 | 9 | 13.5% | 0 | 2.6% | 3 of 27476 |
| 1 | continue, minos-unbounded | 83500 | 80822 | 17 | 14.8% | 1 | 10.5% | 3 of 27586 |
| 1 | continue, minos-contours | 82252 | 80876 | 9 | 13.5% | 0 | 2.6% | 3 of 27565 |
| 2 | before #24774 | 81514 | 80067 | 5 | 16.0% | 0 | 1.4% | 8 of 27077 |
| 2 | `master` | 81089 | 79393 | 5 | 16.0% | 0 | 1.4% | 7 of 27258 |
| 2 | continue | 81235 | 79480 | 8 | 16.0% | 0 | 1.4% | 7 of 27280 |
| 2 | continue, minos | 82280 | 80387 | 11 | 16.0% | 0 | 2.0% | 7 of 27441 |
| 2 | continue, minos-any-covariance | 82280 | 80387 | 11 | 16.0% | 0 | 2.0% | 7 of 27441 |
| 2 | continue, minos-unbounded | 83593 | 80840 | 20 | 16.0% | 0 | 9.5% | 7 of 27542 |
| 2 | continue, minos-contours | 82280 | 80874 | 11 | 16.0% | 0 | 2.0% | 7 of 27533 |

### Why each condition is there

- **The bound by the tolerance** ([variants/minos-unbounded.patch](variants/minos-unbounded.patch), condition 1 alone, the first idea). It brings almost every MINOS back (11995 of 12000 with 1e-7) and is not safe. A minimum below the machine limit can be far above the minimum in the other parameters. In the valley family below, 54 and 26 MINOS intervals for y are then wrong by up to 76%, and 118 and 232 complete contours have a point that is off, by up to 26 Up. With function values up to 1e12 an end of an interval is 10.5% off.
- **The accurate covariance** ([variants/minos-any-covariance.patch](variants/minos-any-covariance.patch), conditions 1 and 2). After a fit at strategy 0, without HESSE, MINOS starts from the approximate covariance of MIGRAD. In the valley family the minimization for the upper end of y then starts on the ridge between the two arms and stays there, with an EDM that is small and wrong. `master` already returns 442 and 509 such intervals as valid, the upper end up to 90% too small. Conditions 1 and 2 alone add 261 and 195. With condition 3 it is 0 and 2. No bound on the EDM separates them: with 0.002, 0.003, 0.005 and 0.01 Up in place of condition 2, the wrong intervals are 92 of 218, 136 of 359, 193 of 556 and 261 of 936 newly valid ones (precision 1e-7). With HESSE after the same fits there are none, with or without the rule ("0, then HESSE" below).
- **The machine limit.** It decides nothing in these measurements: every minimum with an EDM between 0.001 and 0.01 Up that MIGRAD returned here was below it. It is kept because it makes sure that nothing changes at the default precision with ordinary function values.

One example of the ridge: `1000 + x² + (y - x²)²`, start at (-2, 1), precision 1e-7, strategy 0. The minimization at y = 0.997 ends at x = -0.018 with an EDM of 0.0045, where the function is 0.993 above the minimum. Its minimum over x at that y is 0.747, at x = ±0.70. The numerical derivatives use a step of 1.9 there and do not see the ridge.

### The valley family

12600 fits per set of rows, each valid one followed by MINOS for x and y and a contour. The exact interval of x is ±1/sqrt(a), the one of y is [-1/sqrt(c), 1/a + a/(4c)]. The upper end of y is in the two arms of the valley, so the minimum over x at fixed y has two wells. "With the saddle point" is explained in the next section.

| Precision, function values | Strategy | Minuit2 | Valid fits | MINOS of x valid | end off by more than 10% | largest | MINOS of y valid | end off by more than 10% | largest | Contour complete | with the saddle point | with another point off by more than 10% |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| default, no offset | 1 | `master` | 12600 | 12600 | 0 | 0.0% | 12540 | 0 | 2.7% | 12540 | 4232 | 0 |
| 1e-7, 100 to 1e5 | 1 | before #24774 | 8653 | 8652 | 0 | 1.4% | 8621 | 0 | 3.7% | 8620 | 2368 | 0 |
| 1e-7, 100 to 1e5 | 1 | `master` | 8653 | 8525 | 0 | 1.4% | 3222 | 0 | 0.4% | 3147 | 0 | 0 |
| 1e-7, 100 to 1e5 | 1 | continue | 9086 | 8906 | 0 | 1.6% | 3227 | 0 | 0.4% | 3152 | 0 | 0 |
| 1e-7, 100 to 1e5 | 1 | continue, minos | 9086 | 9071 | 0 | 1.6% | 4403 | 0 | 3.3% | 4098 | 94 | 0 |
| 1e-7, 100 to 1e5 | 1 | continue, minos-any-covariance | 9086 | 9084 | 0 | 1.6% | 4404 | 0 | 3.3% | 4098 | 94 | 0 |
| 1e-7, 100 to 1e5 | 1 | continue, minos-unbounded | 9086 | 9084 | 0 | 1.6% | 7261 | 54 | 75.6% | 6318 | 847 | 118 |
| default, 1e6 to 1e9 | 1 | before #24774 | 10226 | 10224 | 0 | 0.9% | 4237 | 0 | 8.2% | 4213 | 0 | 0 |
| default, 1e6 to 1e9 | 1 | `master` | 10226 | 10224 | 0 | 0.9% | 4237 | 0 | 8.2% | 4213 | 0 | 0 |
| default, 1e6 to 1e9 | 1 | continue | 10813 | 10808 | 0 | 0.9% | 4251 | 0 | 8.2% | 4227 | 0 | 0 |
| default, 1e6 to 1e9 | 1 | continue, minos | 10813 | 10808 | 0 | 0.9% | 5180 | 0 | 8.2% | 5053 | 43 | 0 |
| default, 1e6 to 1e9 | 1 | continue, minos-any-covariance | 10813 | 10808 | 0 | 0.9% | 5183 | 0 | 8.2% | 5053 | 43 | 0 |
| default, 1e6 to 1e9 | 1 | continue, minos-unbounded | 10813 | 10808 | 0 | 0.9% | 7494 | 26 | 74.5% | 6707 | 747 | 232 |
| default, no offset | 2 | `master` | 12600 | 12600 | 0 | 0.0% | 12524 | 8 | 14.8% | 12524 | 4070 | 0 |
| 1e-7, 100 to 1e5 | 2 | before #24774 | 9187 | 9186 | 0 | 0.9% | 9164 | 0 | 7.0% | 9152 | 2738 | 0 |
| 1e-7, 100 to 1e5 | 2 | `master` | 9187 | 9026 | 0 | 0.9% | 3269 | 0 | 1.0% | 3209 | 2 | 0 |
| 1e-7, 100 to 1e5 | 2 | continue | 9619 | 9391 | 0 | 1.4% | 3286 | 0 | 1.0% | 3219 | 2 | 0 |
| 1e-7, 100 to 1e5 | 2 | continue, minos | 9619 | 9605 | 0 | 1.5% | 4400 | 0 | 2.8% | 4130 | 115 | 1 |
| 1e-7, 100 to 1e5 | 2 | continue, minos-any-covariance | 9619 | 9618 | 0 | 1.5% | 4401 | 0 | 2.8% | 4130 | 115 | 1 |
| 1e-7, 100 to 1e5 | 2 | continue, minos-unbounded | 9619 | 9618 | 0 | 1.5% | 7463 | 46 | 79.9% | 6480 | 911 | 176 |
| default, 1e6 to 1e9 | 2 | before #24774 | 10762 | 10758 | 0 | 1.9% | 4226 | 0 | 0.2% | 4215 | 0 | 0 |
| default, 1e6 to 1e9 | 2 | `master` | 10762 | 10758 | 0 | 1.9% | 4226 | 0 | 0.2% | 4215 | 0 | 0 |
| default, 1e6 to 1e9 | 2 | continue | 11431 | 11422 | 0 | 1.9% | 4261 | 0 | 0.2% | 4246 | 0 | 0 |
| default, 1e6 to 1e9 | 2 | continue, minos | 11431 | 11422 | 0 | 1.9% | 5146 | 0 | 4.2% | 5019 | 26 | 0 |
| default, 1e6 to 1e9 | 2 | continue, minos-any-covariance | 11431 | 11422 | 0 | 1.9% | 5149 | 0 | 4.2% | 5022 | 29 | 0 |
| default, 1e6 to 1e9 | 2 | continue, minos-unbounded | 11431 | 11422 | 0 | 1.9% | 7538 | 7 | 32.7% | 6709 | 612 | 340 |
| default, no offset | 0 | `master` | 12600 | 12600 | 0 | 0.1% | 12552 | 0 | 0.1% | 12552 | 4235 | 0 |
| 1e-7, 100 to 1e5 | 0 | before #24774 | 7784 | 7782 | 0 | 3.1% | 7703 | 6 | 72.3% | 7703 | 2144 | 2 |
| 1e-7, 100 to 1e5 | 0 | `master` | 7784 | 7386 | 0 | 3.1% | 4846 | 442 | 90.0% | 4487 | 2 | 0 |
| 1e-7, 100 to 1e5 | 0 | continue | 7784 | 7386 | 0 | 3.1% | 4846 | 442 | 90.0% | 4487 | 2 | 0 |
| 1e-7, 100 to 1e5 | 0 | continue, minos | 7784 | 7388 | 0 | 3.1% | 4848 | 442 | 90.0% | 4491 | 2 | 0 |
| 1e-7, 100 to 1e5 | 0 | continue, minos-any-covariance | 7784 | 7780 | 0 | 3.1% | 5782 | 703 | 90.0% | 5603 | 98 | 0 |
| 1e-7, 100 to 1e5 | 0 | continue, minos-unbounded | 7784 | 7782 | 0 | 3.1% | 7139 | 877 | 90.0% | 6809 | 573 | 45 |
| default, 1e6 to 1e9 | 0 | before #24774 | 9442 | 9429 | 0 | 1.1% | 5927 | 509 | 90.0% | 5895 | 0 | 0 |
| default, 1e6 to 1e9 | 0 | `master` | 9442 | 9429 | 0 | 1.1% | 5927 | 509 | 90.0% | 5895 | 0 | 0 |
| default, 1e6 to 1e9 | 0 | continue | 9442 | 9429 | 0 | 1.1% | 5927 | 509 | 90.0% | 5895 | 0 | 0 |
| default, 1e6 to 1e9 | 0 | continue, minos | 9442 | 9429 | 0 | 1.1% | 5929 | 511 | 90.0% | 5897 | 0 | 0 |
| default, 1e6 to 1e9 | 0 | continue, minos-any-covariance | 9442 | 9429 | 0 | 1.1% | 6649 | 704 | 90.0% | 6507 | 71 | 0 |
| default, 1e6 to 1e9 | 0 | continue, minos-unbounded | 9442 | 9429 | 0 | 1.1% | 8040 | 852 | 90.0% | 7669 | 480 | 71 |
| 1e-7, 100 to 1e5 | 0, then HESSE | before #24774 | 7784 | 7782 | 0 | 3.1% | 7775 | 0 | 3.1% | 7775 | 2210 | 0 |
| 1e-7, 100 to 1e5 | 0, then HESSE | `master` | 7784 | 7764 | 0 | 3.1% | 3206 | 0 | 0.5% | 3143 | 1 | 0 |
| 1e-7, 100 to 1e5 | 0, then HESSE | continue | 7784 | 7764 | 0 | 3.1% | 3206 | 0 | 0.5% | 3143 | 1 | 0 |
| 1e-7, 100 to 1e5 | 0, then HESSE | continue, minos | 7784 | 7782 | 0 | 3.1% | 4255 | 0 | 0.9% | 4028 | 121 | 0 |
| 1e-7, 100 to 1e5 | 0, then HESSE | continue, minos-any-covariance | 7784 | 7782 | 0 | 3.1% | 4256 | 0 | 0.9% | 4028 | 121 | 0 |
| default, 1e6 to 1e9 | 0, then HESSE | before #24774 | 9442 | 9438 | 0 | 1.1% | 4207 | 0 | 1.0% | 4193 | 0 | 0 |
| default, 1e6 to 1e9 | 0, then HESSE | `master` | 9442 | 9438 | 0 | 1.1% | 4207 | 0 | 1.0% | 4193 | 0 | 0 |
| default, 1e6 to 1e9 | 0, then HESSE | continue | 9442 | 9438 | 0 | 1.1% | 4207 | 0 | 1.0% | 4193 | 0 | 0 |
| default, 1e6 to 1e9 | 0, then HESSE | continue, minos | 9442 | 9438 | 0 | 1.1% | 5080 | 0 | 6.3% | 4972 | 22 | 0 |
| default, 1e6 to 1e9 | 0, then HESSE | continue, minos-any-covariance | 9442 | 9438 | 0 | 1.1% | 5083 | 0 | 6.3% | 4973 | 23 | 0 |

### What is left

- 2 wrong MINOS intervals that are new, of about 400000 MINOS runs: both after a fit at strategy 0 with the default precision and function values of 1e6 and more, where MIGRAD rates its own matrix as accurate without HESSE.
- 1 complete contour with a point that is 0.62 Up off (precision 1e-7, strategy 2).
- Contours come back only in part, because `MnContours` runs four more minimizations of its own with the same check. [variants/minos-contours.patch](variants/minos-contours.patch) puts the rule there too: 11603 becomes 11682 of 11895 in the first row, with the same accuracy in these measurements. It is left out to keep the change in one place.
- With a precision of 1e-7 MINOS is still valid less often than before #24774 for the y of the valley (4403 of 8621). Most of the rest are minimizations that end with an EDM above 0.01 Up.

## Two findings on `master` that this does not touch

Both are visible in the table above and are independent of the two patches.

1. **MINOS after a fit without HESSE can return an interval that ends on a ridge.** This is the 442 and 509 above, at strategy 0, also before #24774 at the default precision. The upper end is where the function crosses for x = 0, not the minimum over x.
2. **`MnContours` can return a saddle point as a contour point.** At the upper end of y it minimizes in x from the saddle at x = 0 and can stay there. The function there is `c (1/a + a/(4c))²` above the minimum, not 1. At the default precision without an offset 4232 of 12540 complete contours have this point, so it does not need a coarse precision. The contours that the rule brings back have it at about the rate of before #24774.

## Variants that were measured and not chosen

Each patch applies to the same commit of ROOT, the first five on their own and the last three on top of `continue.patch`.

| Variant | What it does | Result |
|---|---|---|
| [accept](variants/accept.patch) | The check after the loop accepts an EDM below the machine limit | 2298 fits become valid, 1029 of them more than one error from the minimum |
| [continue-hesse](variants/continue-hesse.patch) | Also runs HESSE once if MIGRAD ends above the tolerance and the strategy did not ask for it | Strategy 0 gains 13 and 23 valid fits in the two rows with 1e-7, all within 0.08 errors. MINOS at 1e-7 goes from 11654 to 11682. It makes strategy 0 call HESSE, which is a larger change |
| [continue-hesse-accept](variants/continue-hesse-accept.patch) | The same, and then accepts what is still below the machine limit | With function values up to 1e10 and 1e12 at the default precision it accepts minima that are 7 and 31 errors away |
| [continue-always](variants/continue-always.patch) | Continues after every HESSE with an EDM above what the check accepts | Some fits go on until the calls run out: 447 calls in place of 63 for a fit that cannot converge |
| [continue-halving](variants/continue-halving.patch) | Continues as long as HESSE at least halves the EDM | The same in all rows but the last two, where 51 and 381 fits become valid at strategy 1 in place of 37 and 261. It needs a constant |
| [minos-unbounded](variants/minos-unbounded.patch) | The rule with condition 1 alone | Wrong MINOS intervals and contour points, see above |
| [minos-any-covariance](variants/minos-any-covariance.patch) | The rule with conditions 1 and 2 | The same as the rule after HESSE. After a fit at strategy 0 it gains more (80568 to 81628 valid MINOS in the random fits, 80608 with the rule) and adds 456 wrong intervals in the valley family |
| [minos-contours](variants/minos-contours.patch) | The rule also in the four minimizations of `MnContours` | About 500 more complete contours per 84000 fits, no change in accuracy here |

The four variants of continue were measured on the older `master` only. They still apply.

## Checks

Standalone Minuit2 on macOS arm64, every build in a fresh directory.

| Check | continue | continue and minos |
|---|---|---|
| Unit tests, release build | 31 pass | 32 pass |
| The new test without the change in the sources | fails | fails |
| Unit tests with assertions and the address sanitizer | 31 pass | 32 pass |
| CTests | 14 of 14 | 14 of 14 |
| CTests with the address sanitizer | 13, `ExampleCMakeBuild` does not link, as on `master` | the same |
| Unit tests without fused multiply-add, with and without optimization | | 32 pass |
| The four cases of the MINOS test with starts and offsets moved by up to 1e-3 | | same outcome in 200 of 200 for three cases, 199 of 200 for one |
| Mutations of the new lines that the new test catches | 7 of 8 ([mutations.py](mutations.py)) | 13 of 17 ([mutations-minos.py](mutations-minos.py)) |

The mutations that survive:

- **continue:** continuing after the first pass whenever the EDM is above the tolerance, also where `master` accepts the minimum. No unit test sees that, because both give a valid minimum. The probe does: it changes 597 of the 11978 fits that are valid on `master` in the first row with strategy 1, where **continue** changes none.
- **minos, no bound by the machine limit:** it decides nothing in the measurements either, see above.
- **minos, no check that the state is valid.**
- **minos, also from a covariance that was made positive definite (status 2):** the same in all random fits, and 34 more valid MINOS results in the valley family at strategy 1 and 2, none of them wrong. Status 3 is the stricter choice.
- **minos, one of the five places in `MnFunctionCross` as before** (the minimizations while the slope is negative): no fit of the valley family gets there. The other four places are covered.

The MINOS test needs `continue.patch`: one of its fits is only valid with it.

Checked afterwards, apart from the measurements above: in a ROOT build with RooFit on macOS arm64, each of the two states gives 718 of 719 tests like `master` (`testHistFactory` fails on all three), and no test changes its result. `run.sh` in a fresh folder gives the same rows for every table here, and all 350767 MINOS results that are valid with **continue** are identical with the rule, fit by fit.

Not checked: Linux and x86. Fits with limits, and MINOS in fits with more than 4 parameters. The accuracy of contours in fits with more than 2 parameters, where only their number is counted.

## Reproduce

```bash
./run.sh
```

builds `master` before and after the five pull requests and the variants, runs the probes and prints the tables. It expects a ROOT checkout in `~/code/oss/root`, writes to `~/data/root/tasks/machine-limit` and takes about four minutes. [standalone.sh](standalone.sh) and [mutate.py](mutate.py) are the scripts of the [revisions](../revisions/), with a build directory that can be chosen, patches that can be applied to the sources and further compiler flags. `standalone.sh` gives every source file the current date: `git archive` dates files by their commit, and a build directory that is used again for another commit would otherwise keep the old objects.

```bash
python3 mutate.py ~/data/root/tasks/machine-limit/continue-Release 'Minuit2.MigradContinuesBelowMachineLimit' mutations.py
python3 mutate.py ~/data/root/tasks/machine-limit/minos-Release 'Minuit2.MinosBelowMachineLimit' mutations-minos.py
```

run the mutations on the builds that `run.sh` leaves.
