# Nonlinear one-parameter fits in different units

The [positive-scalar change](../positive-scalar.patch) is on hold. The following cases reproduced with standalone Release libraries on macOS arm64 and Linux x86-64. Both builds passed the same checks of the fitted location and covariance.

ROOT `positive-scalar` (`25a59837f6`) restores calibrated errors in an ordinary Poisson fit after rescaling. It also loses calibrated fits on the tails of two other smooth objectives. The losses reproduce on the first MIGRAD call and on a second call using the same `MnMigrad` instance. Both paths use default tolerance and call budget and strategy 2.

In every example, `u = x/s` is the physical coordinate and the known solution is `u = 1`. A unit change scales the start, step and all limits together. The supplied step is `0.2s` and `Up = 1`. Covariance is measured as the external standard deviation divided by `s`. A passing replay requires first and repeated fit locations within 2% of the reference standard deviation, covariance status 3, a standard deviation within 2% of its reference, and a valid first-fit MINOS interval with each endpoint within 0.02 of the target level above the exact minimum.

| Example | Scale | Baseline `u` | Topic `u` | Baseline / topic valid | Baseline / topic covariance standard deviation |
| --- | ---: | ---: | ---: | --- | --- |
| Log-cosh, free | 1 | 1 | 21 | Yes / no | 0.5 / 1.21 × 10⁸ |
| Log-cosh, free | 10 | 1.000053 | 21 | Yes / no | 0.5 / 1.21 × 10⁸ |
| Log-cosh, lower limit −4 | 10 | 1.000002 | 1.000002 | Yes / yes | 0.5 / 0.5 |
| Log-cosh, limits [−100, 110] | 10 | 1.000000 | 1.000000 | Yes / yes | 0.5 / 0.5 |
| Attenuation, lower limit 0 | 1 | 0.999427 | 0.999427 | Yes / yes | 0.1998 / 0.1998 |
| Attenuation, lower limit 0 | 10⁴ | 0.999995 | 1.693147 | Yes / no | 0.2 / 6.28 × 10³ |
| Poisson, lower limit 0 | 1 | 0.998914 | 0.998914 | Yes / yes | 0.5003 / 0.5003 |
| Poisson, lower limit 0 | 10⁹ | 0.5 | 1.000020 | Yes / yes | 1.41 × 10⁻⁹ / 0.5 |
| Poisson with an offset, lower limit 0 | 10⁹ | 0.990000 | 1.000033 | Yes / no | 1.41 × 10⁻⁹ / unavailable |

## Why the fits change

The robust location objective is `8 log(cosh(u − 1))`. It is strictly convex, with `σ/s = 0.5` and exact MINOS endpoints `1 ± acosh(exp(1/8))`. At the start `u = 21`, its physical gradient is approximately 8 and its physical Hessian is about 1.36 × 10⁻¹⁶. The probe evaluates the analytical Hessian without subtracting nearly equal numbers. Baseline initial HESSE replaces the unbounded scalar Hessian by 1. With the topic, the exact inverse gives a Newton step in `u` of about −5.88 × 10¹⁶. On both tested scales, the line search finds no improvement on two consecutive attempts and MIGRAD returns at the start with an excess cost of 154.45. Covariance status 3 at that point describes the local curvature and accompanies an invalid minimum. Baseline first-fit MINOS endpoints are within 1.4 × 10⁻⁵ in objective level.

The attenuation least-squares objective is `25(expm1(1 − u))²`. It measures the relative residual of an exponential transmission with a 20% measurement error. The reference `σ/s = 0.2`, and the MINOS endpoints are `1 − log(1.2)` and `1 − log(0.8)`. The start is `1 + log(2) − 10⁻⁹` on the positive-curvature side of the inflection. With the lower limit 0, the baseline and topic both find the solution at scale 1. At scale 10⁴ the topic retains the small positive internal Hessian and stays at the start with an excess cost of 6.25. Baseline at that scale reaches the minimum to within 5.1 × 10⁻⁶ in `u` and gives MINOS endpoint level errors below 1.1 × 10⁻⁷.

The Poisson deviance for an observed count of 4 and mean `4 exp(u − 1)` is `8(expm1(u − 1) − (u − 1))`, with reference `σ/s = 0.5`. It uses numerical derivatives and starts at `u = 0.5`. At scale 10⁹, baseline returns the start as valid with covariance status 2. The topic finds the minimum with covariance status 3 and both MINOS levels accurate to 4.1 × 10⁻⁸. A separate numerical case starts at `u = 0.99` and adds a constant 10⁴. Baseline reports a valid minimum with the same incorrect covariance scale. The topic moves closer to the solution, then marks the result invalid when HESSE encounters a zero numerical second difference at the new point. The debug output identifies a finite-difference failure in that case.

An accurate local Hessian can yield an unusable initial Newton step even on the strictly convex log-cosh objective. The initial HESSE path needs coverage for small positive curvature away from a minimum alongside the small-curvature covariance tests at a minimum.

## Reproduce

From the repository root, with the standalone Release build layout used by [the probe helper](../../validation-1231/probe.sh).

```sh
patches/root/scaling/units/run.sh
```

The runner compiles against `bin/base` (ROOT `5a24534344`) and `bin/positive-scalar`, checks each build's observed quality criteria and saves its records under `MINUIT_CHECKS_SCRATCH`. The two builds share the source headers under `base/`. Set `MINUIT_CHECKS_BUILDS` to choose a build directory. This replay was checked on macOS arm64 with Apple Clang 21.0.0.

A single case can be traced with Minuit2 print level 3.

```sh
scratch=${MINUIT_CHECKS_SCRATCH:-"$HOME/data/minuit-checks/tasks/units-1231"}
"$scratch/units-positive-scalar" positive-scalar 3 logcosh-free-1
"$scratch/units-positive-scalar" positive-scalar 3 poisson-offset-1e9
```
