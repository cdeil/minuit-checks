# Two-parameter contour anchor retry

Tested standalone release libraries for ROOT `5a24534344` and `axis-retry-two.patch` on macOS arm64. The retry improves level accuracy in the held-out sample. It can reduce a complete contour to an incomplete contour even when the baseline's worst point is just over the 1% retry threshold.

## Compact witness

With two free parameters, define

```text
c = cos(-1.39)
s = sin(-1.39)
u = c*x + s*y
v = -s*x + c*y + bend*u²
F(x,y) = u² + v²
```

The exact minimum is zero at the origin. The exact level is one, with `u = cos(t)`, `v = sin(t)` and the inverse map `x = c*u - s*(v - bend*u²)`, `y = s*u + c*(v - bend*u²)`. Limit only `x` to `[-1.08, 1]`. Start both parameters at zero with steps of 0.1. Use strategy 1, initial MIGRAD tolerance 0.01 and request 12 contour points.

| Bend | Build | Points | Worst signed level error | Actual / reported contour calls |
| ---: | --- | ---: | ---: | ---: |
| 3.5 | Base | 12 | +1.01608% | 298 / 289 |
| 3.5 | Retry | 11 | −0.00755% | 310 / 301 |
| 3.83 | Base | 12 | +2.62250% | 315 / 306 |
| 3.83 | Retry | 10 | +0.00897% | 322 / 313 |

Both MINOS results report valid in all four runs. For bend 3.5, the upper-y anchor stays at `y ≈ 0.510192`, while the retry moves its `x` coordinate from −1.07769 to −0.862603. The other four starting points agree. Every baseline vertex apart from this anchor is within 0.00755% of the requested level. The new anchor changes the later interpolation, and the crossing for vertex 12 fails at all three placements. The lower x limit intersects the exact level four times, at approximately `y = −0.947868, −0.414862, −0.042094, 0.508978`. In this bounded example, requesting 12 points is a count criterion. Both builds sample some of the exact arcs more densely than others.

A local grid of 123,525 draws changes a complete baseline to 11 points in 2,969 cases and to 10 points in 2,928 cases. At angle −1.402, bend 4.17 and lower bound −1.07, the baseline has 12 points and worst error +1.00364%. The retry returns 11 points within 0.00696%. This grid is concentrated around the witness.

## Held-out sample

Each of the 16,384 deterministic cases uses two free parameters. There are five shear laws, rotations, clipping bounds, different coordinate scales, and tests with an offset, coarser precision or float-rounded objective values. The probe maps the exact curve to the unit circle independently of the optimizer. Within the sample, 13,167 initial fits are valid, have covariance and have objective excess at most `10⁻⁴ Up`. Contour level errors use the returned fitted minimum and a separate evaluation of the same objective. The angular check uses only the 7,771 unbounded qualified cases and requires a complete contour, normalized radial error below 0.05, winding +1 with below 1% reverse angular travel, and a largest angular gap below 35% of a turn.

| Measure | Base | Retry | Gains | Losses |
| --- | ---: | ---: | ---: | ---: |
| Complete | 9,733 | 10,084 | 376 | 25 |
| Complete, max level error 1% | 8,126 | 8,857 | 731 | 0 |
| Complete, max level error 2% | 8,356 | 9,104 | 748 | 0 |
| Complete, max level error 3% | 8,464 | 9,214 | 750 | 0 |
| Complete, max level error 5% | 8,607 | 9,342 | 736 | 1 |
| Complete with angular and radial checks | 4,533 | 4,985 | 452 | 0 |
| Actual contour calls | 3,657,904 | 3,681,545 | | |
| Cases with reported count different from callbacks | 3,891 | 3,891 | | |

In deterministic fits where the axis fit's coordinates are the emitted anchor, the trigger itself requires a baseline anchor above the target by more than 1% plus roundoff before any retry. The absence of losses at the 1% threshold provides limited information about interpolation and point-count stability. The lowest baseline error among incomplete replacements on the broad grid was +3.061% (ID 12730). Both focused examples have the same nine-call shortcount before and after the patch.

## Reproduce

From this directory, pass the build directory containing `base/` and `bin/{base,axis-retry-two}/`. The latter directories hold standalone Minuit2 library archives and include files.

```sh
bash run.sh "$builds" 16384
./witness-base
./witness-axis-retry-two
./witness-axis-retry-two 3.83
./witness-axis-retry-two 3.5 3
./heldout-axis-retry-two 12731 12730 3
```

The second witness argument selects Minuit2 print level. The held-out probe arguments are sample size, optional selected ID, and optional print level. The optional local search source is `narrow.cxx`. It links with the same arguments as `witness.cxx`.
