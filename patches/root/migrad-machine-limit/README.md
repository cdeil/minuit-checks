# MIGRAD stops below the machine limit and then rejects the minimum

**State of 2026-12-23.** Developed locally and held back, not submitted. [continue.patch](continue.patch) is one commit on ROOT [5a86e93](https://github.com/root-project/root/tree/5a86e93171b/math/minuit2). It came out of the review of [ROOT #24774](https://github.com/root-project/root/pull/24774).

## The contradiction

`VariableMetricBuilder::Minimum` treats an EDM below the machine limit, `Eps2 * |FCN|`, in three places:

1. The iteration returns such a minimum without a failure status: "Edm is limited by Machine accuracy - return current minimum".
2. The loop around the iteration and HESSE stops there: "Reached machine accuracy limit".
3. The check after the loop compares the EDM with ten times the tolerance alone, and flags the minimum as above the maximum EDM: "No convergence; Edm ... is above tolerance".

The smallest case found: `f(x, y) = 100 + x² + 10 (y - x²)²`, start at (-1, -2), precision 1e-7. `master` prints the three warnings and returns an invalid minimum at x = -0.063 ± 0.68 with an EDM of 0.0091. The machine limit is 0.063, the check accepts up to 0.002.

## Two ways out

- **Accept** ([variants/accept.patch](variants/accept.patch)): the check after the loop accepts an EDM below the machine limit, as the first two places do. This is the obvious fix, and it is wrong. The EDM of these minima is mostly right, they are not at the minimum.
- **Continue** ([continue.patch](continue.patch)): if the EDM after HESSE is below the machine limit but above what the check accepts, MIGRAD continues once from the result of HESSE. What counts as a valid minimum does not change.

## MIGRAD alone

Random fits of quadratic, quartic and Rosenbrock-like functions with 2 to 4 parameters and a known minimum, 12000 per row ([machine_limit.cxx](probes/machine_limit.cxx)). The function is computed in single precision, or in double precision with a noise as large as the precision, or exactly with function values up to the number given. "Farthest" is the largest `sqrt(2 (f - fmin) / Up)` at the returned point, which for a parabola is the distance from the true minimum in errors. "Beyond 0.3" counts the newly valid fits that are farther away than that.

| Function, precision | Strategy | Valid on `master` | farthest | Accept: newly valid | beyond 0.3 | farthest | Continue: newly valid | beyond 0.3 | farthest | calls |
|---|---|---|---|---|---|---|---|---|---|---|
| single precision, 1e-7 | 0 | 11973 | 0.14 | 26 | 6 | 6.09 | 0 | 0 | | +0.00% |
| single precision, 1e-7 | 1 | 11978 | 0.08 | 22 | 7 | 0.96 | 21 | 0 | 0.04 | +0.14% |
| single precision, 1e-7 | 2 | 11987 | 0.08 | 13 | 6 | 3.15 | 12 | 0 | 0.14 | +0.07% |
| noise of 1e-7, 1e-7 | 0 | 11965 | 0.14 | 34 | 6 | 6.22 | 0 | 0 | | +0.00% |
| noise of 1e-7, 1e-7 | 1 | 11979 | 0.08 | 21 | 5 | 0.88 | 19 | 0 | 0.07 | +0.11% |
| noise of 1e-7, 1e-7 | 2 | 11990 | 0.08 | 10 | 6 | 3.13 | 9 | 0 | 0.12 | +0.06% |
| single precision, 1e-10 | 0 | 12000 | 0.16 | 0 | 0 | | 0 | 0 | | +0.00% |
| single precision, 1e-10 | 1 | 11994 | 0.06 | 6 | 0 | 0.26 | 6 | 0 | 0.04 | +0.02% |
| single precision, 1e-10 | 2 | 11994 | 0.07 | 6 | 1 | 0.30 | 5 | 0 | 0.01 | +0.03% |
| double, default, up to 1e8 | 0 | 11993 | 0.16 | 3 | 1 | 0.35 | 0 | 0 | | +0.00% |
| double, default, up to 1e8 | 1 | 11997 | 0.13 | 3 | 1 | 0.43 | 3 | 0 | 0.11 | +0.03% |
| double, default, up to 1e8 | 2 | 11996 | 0.05 | 4 | 1 | 0.38 | 4 | 0 | 0.01 | +0.02% |
| double, default, up to 1e10 | 0 | 11904 | 0.16 | 86 | 48 | 13.82 | 0 | 0 | | +0.00% |
| double, default, up to 1e10 | 1 | 11942 | 0.19 | 58 | 50 | 14.09 | 37 | 0 | 0.25 | +0.62% |
| double, default, up to 1e10 | 2 | 11961 | 0.12 | 38 | 32 | 17.72 | 28 | 0 | 0.17 | +0.37% |
| double, default, up to 1e12 | 0 | 10991 | 0.32 | 940 | 460 | 53.12 | 0 | 0 | | +0.00% |
| double, default, up to 1e12 | 1 | 11427 | 0.66 | 571 | 524 | 41.16 | 261 | 3 | 0.45 | +5.80% |
| double, default, up to 1e12 | 2 | 11543 | 1.04 | 457 | 404 | 36.81 | 255 | 5 | 0.46 | +4.12% |

- **Accept** makes 2298 fits valid. 1558 of them are more than 0.3 errors from the true minimum, 1029 more than one error. With function values of 1e10 the machine limit is an EDM of 600, so any fit that gets stuck is accepted.
- **Continue** makes 660 fits valid. None is more than 0.5 errors away. The 8 beyond 0.3 are in the last two rows, where the valid fits of `master` are up to one error away.
- All 213614 fits that are valid on `master` give the same output line with **continue**, including the number of calls. The new pass starts only where the minimum was rejected.
- 1201 fits take the new pass, with a median of 77 further calls and at most 705. The 541 that do not become valid still fail after it.
- Strategy 0 does not change with **continue**, because MIGRAD runs no HESSE there.

The same for a family of 12600 smooth fits of the valley function above, with other coefficients, starts and minimum values ([valley.cxx](probes/valley.cxx)), strategy 1:

| Precision | Function value | Valid on `master` | farthest | Continue: newly valid | farthest | still invalid | calls |
|---|---|---|---|---|---|---|---|
| 1e-7 | 100 | 3117 | 0.07 | 14 | 0.00 | 19 | +0.4% |
| 1e-7 | 1000 | 2787 | 0.18 | 128 | 0.07 | 235 | +4.4% |
| 1e-7 | 1e4 | 2009 | 0.24 | 156 | 0.25 | 985 | +11.7% |
| 1e-7 | 1e5 | 740 | 0.27 | 135 | 0.81 | 2275 | +28.3% |
| default | 1e6 | 3131 | 0.15 | 13 | 0.01 | 6 | +0.2% |
| default | 1e7 | 2884 | 0.15 | 86 | 0.02 | 180 | +2.6% |
| default | 1e8 | 2371 | 0.17 | 193 | 0.24 | 586 | +12.5% |
| default | 1e9 | 1840 | 0.48 | 295 | 0.42 | 1015 | +25.5% |

- The default precision is affected from function values of about 1e6 on.
- One newly valid fit is 0.81 errors off (precision 1e-7, function value 1e5). The new pass does not move there, and a second HESSE at the same point, whose matrix is forced positive definite, gives a small EDM. It is the only one beyond 0.5 in the 50400 fits of this family with both strategies.
- Most fits that fail here still fail: one more pass is not enough for them. It costs them a median of 34 further calls.
- The new pass can use up the calls. 97 of the 50400 fits now end at the call limit and no longer as above the maximum EDM. In the random fits above it is one.

## MINOS and contours

12000 fits at strategy 1, each valid one followed by MINOS for one parameter and a contour with 8 points. The MINOS errors are compared with those of a fit of the exact function at the default precision.

| Function, precision | Minuit2 | Valid fits | MINOS valid | Contour complete | MINOS error off by more than 10% | largest |
|---|---|---|---|---|---|---|
| single precision, 1e-7 | `master` | 11978 | 11933 | 11895 | 0 | 5.4% |
| single precision, 1e-7 | `master`, accept | 12000 | 11948 | 11909 | 5 | 17.5% |
| single precision, 1e-7 | `master`, continue | 11999 | 11954 | 11913 | 0 | 5.4% |
| single precision, 1e-7 | #24774 | 11978 | 11654 | 11395 | 0 | 5.4% |
| single precision, 1e-7 | #24774, accept | 12000 | 11989 | 11922 | 5 | 17.5% |
| single precision, 1e-7 | #24774, continue | 11999 | 11660 | 11399 | 0 | 5.4% |
| single precision, 1e-10 | `master` | 11994 | 11942 | 11885 | 0 | 4.5% |
| single precision, 1e-10 | `master`, accept | 12000 | 11948 | 11891 | 1 | 20.9% |
| single precision, 1e-10 | `master`, continue | 12000 | 11948 | 11891 | 0 | 4.5% |
| single precision, 1e-10 | #24774 | 11994 | 11977 | 11885 | 0 | 4.5% |
| single precision, 1e-10 | #24774, accept | 12000 | 11996 | 11959 | 1 | 20.9% |
| single precision, 1e-10 | #24774, continue | 12000 | 11983 | 11889 | 0 | 4.5% |
| noise, 1e-7 | `master` | 11979 | 11770 | 11363 | 0 | 5.4% |
| noise, 1e-7 | `master`, accept | 12000 | 11786 | 11376 | 5 | 17.6% |
| noise, 1e-7 | `master`, continue | 11998 | 11786 | 11376 | 0 | 8.9% |
| noise, 1e-7 | #24774 | 11979 | 11627 | 11322 | 0 | 5.4% |
| noise, 1e-7 | #24774, accept | 12000 | 11984 | 11897 | 5 | 17.5% |
| noise, 1e-7 | #24774, continue | 11998 | 11636 | 11327 | 0 | 5.4% |
| noise, 1e-10 | `master` | 11999 | 11995 | 11983 | 0 | 4.4% |
| noise, 1e-10 | `master`, accept | 12000 | 11996 | 11984 | 0 | 8.8% |
| noise, 1e-10 | `master`, continue | 12000 | 11996 | 11984 | 0 | 4.4% |
| noise, 1e-10 | #24774 | 11999 | 11991 | 11905 | 0 | 4.4% |
| noise, 1e-10 | #24774, accept | 12000 | 12000 | 11962 | 0 | 8.8% |
| noise, 1e-10 | #24774, continue | 12000 | 11992 | 11905 | 0 | 4.4% |

**Continue does not bring back what #24774 loses in MINOS and contours with a coarse precision.** The minimizations inside MINOS run one strategy lower, at strategy 0 by default, so without HESSE. They end in the iteration with "no improvement in line search" and an EDM above the tolerance, and nothing continues from there. **Accept** brings them back, with MINOS errors as good as before for the fits that were valid, but it is the rule that accepts the wrong minima in MIGRAD.

## Variants that were measured and not chosen

Each patch applies to the same commit of ROOT as `continue.patch`, on its own.

| Variant | What it does | Result |
|---|---|---|
| [continue-hesse](variants/continue-hesse.patch) | Also runs HESSE once if MIGRAD ends above the tolerance and the strategy did not ask for it | Strategy 0 gains 13 and 23 valid fits in the two rows with 1e-7, all within 0.08 errors. MINOS with #24774 goes from 11654 to 11682. It makes strategy 0 call HESSE, which is a larger change |
| [continue-hesse-accept](variants/continue-hesse-accept.patch) | The same, and then accepts what is still below the machine limit | Fine with a precision of 1e-7 and function values up to 1e4: every fit is valid, the farthest is 0.14 errors away, and MINOS with #24774 is valid in 11997 fits. With function values up to 1e10 and 1e12 at the default precision it accepts minima that are 7 and 31 errors away |
| [continue-minos](variants/continue-minos.patch) | **Continue**, and `MnFunctionCross` uses a minimum that is only above the maximum EDM if its EDM is below the machine limit | MINOS with #24774 is valid in 11995 fits, and no MINOS error is more than 5.4% off, as on `master`. Contours are complete in 11680. Not tested with large function values |
| [continue-always](variants/continue-always.patch) | Continues after every HESSE with an EDM above what the check accepts | Some fits go on until the calls run out: 447 calls in place of 63 for a fit that cannot converge |
| [continue-halving](variants/continue-halving.patch) | Continues as long as HESSE at least halves the EDM | The same in all rows but the last two, where 51 and 381 fits become valid at strategy 1 in place of 37 and 261. It needs a constant |

## Checks of continue

| Check | Result |
|---|---|
| Unit tests, release build | 22 pass. The new test fails on `master` |
| Unit tests with assertions and the address sanitizer | pass |
| CTests of standalone Minuit2 | 14 of 14. With the address sanitizer 13, and `ExampleCMakeBuild` does not link, as on `master` |
| Merged with #24707, #24773, #24774, #24775 and #24791 | no conflicts, 31 unit tests and 14 CTests pass, the unit tests also with the address sanitizer |
| Mutations of the new condition that the new test catches | 7 of 8 ([mutations.py](mutations.py)) |

The mutation that survives continues after the first pass whenever the EDM is above the tolerance, also where `master` accepts the minimum. No unit test sees that, because both give a valid minimum. The probe does: it changes 597 of the 11978 fits that are valid on `master` in the first row with strategy 1, where **continue** changes none.

Not run: a ROOT build with RooFit.

## Reproduce

```bash
./run.sh
```

builds `master`, the two variants and the three on top of the local branch `keep-precision-after-fit`, runs the probes and prints the tables. It expects a ROOT checkout in `~/code/oss/root`, writes to `~/data/root/tasks/machine-limit` and takes about two minutes. [standalone.sh](standalone.sh) and [mutate.py](mutate.py) are the scripts of the [revisions](../revisions/), with a build directory that can be chosen and patches that can be applied to the sources.

```bash
python3 mutate.py ~/data/root/tasks/machine-limit/continue-Release 'Minuit2.MigradContinuesBelowMachineLimit' mutations.py
```

runs the mutations on the build that `run.sh` leaves.
