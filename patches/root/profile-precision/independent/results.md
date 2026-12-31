# Independent MINOS and contour checks

Runs used ROOT `5a24534344` on macOS arm64 with Apple Clang 21.0.0. The combined profile candidate had SHA-256 `79760151d0222c6e542a5f30fa9c19cb6b6e10497d293ebbac77b249384ea1bd`. This was the first design. The [archived diff](../experiments/early.patch) has normalized headers and blank context lines. Applying each to the same baseline produces identical sources. The standalone contour-only patch was tested separately. The selected minima and starting parameter uncertainties were identical between baseline and candidate in the synthetic tests. The result below concerns the combined patch at that revision.

**The candidate recovers many accurate intervals on the seed-based likelihoods, but can give a wrong limit the valid flag.** A two-parameter example with known global and conditional minima returns 0.999882 for an exact limit of 2.121320. A different two-parameter example has a unique conditional minimum and a strictly increasing upper profile. Its recovered endpoint is 1.108748 instead of 1.000000. The recovery also accepts a result after the new release check reaches its call limit. These failures have distinct causes.

## Small examples

[The standalone driver](counterexamples.cxx) runs the following cases. Precision for column “float” is `1e-7`. All starts use strategy 1. The endpoint is the fitted coordinate plus the MINOS error. Invalid outputs are omitted.

| Case | Baseline double | Baseline float | Combined float | Exact endpoint |
| --- | ---: | ---: | ---: | ---: |
| Monotone shoulder | 1.000868 | invalid | 1.108748 | 1 |
| Two nuisance wells | 2.121320338 | invalid | 0.999882093 | 2.121320344 |
| Gaussian, upper call limit 8 | 1.141597876 | invalid | 1.141600690 | 1.141598317 |

The shoulder has nuisance residual `d = y - 0.5x - 0.5x²` and nuisance cost `d²(0.2 + 2d + 21d²)`. This is positive for nonzero `d`, so the nuisance minimum occurs at `d = 0`. The profile in units of `Up` is a mixture of `x²` and `6x² - 8x³ + 3x⁴` with weights 0.01 and 0.99. Its derivative for positive `x` is `0.02x + 11.88x(x - 1)²`, strictly positive even at the shoulder. The returned coordinate is 10.77% larger than the double-precision result. Recalculating the target from the actual float fit in double precision gives a conditional oracle of 1.012121, still 9.55% below the returned coordinate. Verification measures a function value within 1% of `Up`, which allows a large coordinate error on a shoulder.

For the two wells, let `X = x²`, `Y = y - 0.4x/(1 + X)`, `s = 0.5 + 0.75Y - 0.25Y³`, and `q = 2Y`. The cost above the minimum is
`(1 - s)X + s(0.1 + 0.2X) + 0.1(Y² - 1)²(1 + q + q²)`.
With `y` in [-1.5, 1.5], `Y` is in [-1.7, 1.7] and both wells `Y = ±1` are feasible at every `x`. The cubic `s` is in [0, 1] throughout [-2, 2], with `s(-1) = 0` and `s(1) = 1`. The penalty is nonnegative because `1 + q + q² = (q + 0.5)² + 0.75`. The cost is at least the smaller branch cost, attained at its well. Thus the exact profile is `min(x², 0.1 + 0.2x²)`. The driver independently sampled the allowed `y` range at grid spacing 0.001 for 1,601 `x` values between -4 and 4. The smallest sampled value fell at most 2.3e-16 below the envelope, and evaluating the two analytic well coordinates agreed within 8.9e-16. The candidate's valid endpoint is 52.865% low. At that endpoint, the checked local well reaches 1.000000 `Up` and the true conditional profile reaches only 0.299953 `Up`. The trace shows that releasing `x` returns the true global minimum from the wrong conditional branch. A bracket of local evaluations can also hold on the wrong branch. The two-well grid gives a complete false-valid interval in case 6136 with offset 64, penalty factor 0.02 and `Y = y`. Both sides in baseline float are invalid. Baseline double gives both correct ends (±2.121320344). The combined patch marks both sides valid and returns [−1.002967214, 2.121316449], with the lower side 52.72% short.

With the Gaussian and a call limit of 8, the baseline upper scan fails after 4 calls. The candidate marks the upper scan valid after 20 counted and reported calls. Its trace shows the final unrestricted minimization reporting a call limit, followed by a valid crossing with `AtMaxFcn() == false`. Minuit2 already applies the same limit to successive inner minimizations on the baseline, and a single minimization may exceed a tiny budget in batches. The ignored failure of the added unrestricted check is specific to the candidate.

## Independent grids

### Correlated nuisance and contours

[The correlated grid](correlated-grid.cxx) uses 7,200 deterministic cases, each run in single and double precision. It varies three parameter scales, error definitions from roughly `1e-4` to `1e4`, offsets from zero to 16,384 times `Up`, all three strategies, and bounded or unbounded coordinates. For the normalized function
`x² + (y - h(x))² + k(z - g(x) - beta*y)²`, the conditional two-dimensional profile is obtained by clamping the unconstrained optimum of `z`. For the one-dimensional profile over `x`, let `z0 = g(x) + beta*h(x)`. The profile is `x² + k/(1 + k*beta²)*(z0 - clamp(z0))²`, obtained by minimizing the remaining quadratic over `y`. The scanner compares absolute endpoints and exact conditional contour levels to the double evaluation of the fitted minimum.

| Run | Valid global fits | Valid MINOS sides (baseline → combined) | Complete 8-point contours (baseline → combined) | Complete contours with a point >3% of Up off target (baseline → combined) |
| --- | ---: | ---: | ---: | ---: |
| Float | 3,882 | 7,222 → 7,322 | 1,891 → 2,322 | 224 → 162 |
| Double | 7,199 | 14,359 → 14,359 | 6,698 → 6,814 | 685 → 223 |

The float run gains 100 MINOS sides with zero losses or new ends more than 3% off the conditional oracle. It gains 433 complete contours and loses two. Both lost contours already had a point over 3% off. Of the gains, 45 have at least one such point. No previously complete contour within 3% became a complete contour over 3%. The worst newly completed example, case 5393, has unbounded parameters and two contour points at 0.18855 and 0.08915 `Up`. These points are its two inaccurate baseline MINOS ends, exposed when recovery completes the contour. The other six points are within 0.003% of `Up`. The contour-only patch gains 19 complete float contours and loses two, with no newly complete contours over the 3% threshold.

All double results from the combined and contour-only patches are identical in the grid, including call counts. In double precision, the contour-only patch gains 126 complete contours and loses ten. Three lost contours previously satisfied the 3% level check. Case 4638 uses strategy 0 with a two-sided nuisance limit. Its baseline gets eight points within 0.1072% of `Up`. The candidate gets six at that accuracy. Case 5921 stays complete but worsens from 1.0046% to 3.1626% of `Up`. The replacement starting point fixes one extremum and changes the next contour chords. An inserted point then sits at 0.96838 `Up`.

The combined candidate raises the total observed MINOS evaluations from 492,545 to 519,098 and contour evaluations from 1,829,289 to 2,210,988 on the valid float fits. Five MINOS count mismatches also occur on baseline. There are 795 contour count mismatches on baseline, mostly at borders. The combined candidate has 922; some newly complete contours exercise the inherited border accounting problem. Case 1053, for example, reports 922 calls and makes 1,000.

### Endpoint-only grids

[The shoulder grid](shoulder-grid.cxx) varies curvature near the endpoint, nuisance asymmetry and bounds, cost scales, strategies, and starting point. In 93,312 configurations, 73,101 valid global fits produce 36,716 newly valid sides with zero losses or changed previously valid endpoints. Among the gains, 1,310 deviate by more than 3% from the analytic profile at the fitted minimum. Of those scored against the exact global minimum, 2,690 deviate by more than 3%, including 2,572 cases where double-precision MINOS is within 3% of the analytic endpoint.

[The two-well grid](wells-grid.cxx) varies the slope and bend of the well positions, asymmetry of the penalty, cost and ordering of the wells, strategies, and starting points. Over all sweep settings the shift magnitude is at most 0.5, so both wells remain feasible and the cubic remains in [0, 1]. In 48,600 configurations, 43,680 valid global fits produce 38,618 newly valid sides, with no losses or changed previously valid ends. Of the gains, 20,328 deviate by more than 3% from the exact profile at either the true or fitted minimum. This includes 869 cases where double-precision MINOS is within 3% of the exact endpoint. The counts describe the behavior of these stress grids, which include many nearby configurations.

A scratch experiment tightened the recovered crossing FCN tolerance to `max(0.0003*Up, 2*eps*(abs(Fmin)+Up))`, including interpolation and final verification. It fixed the compact monotone shoulder (1.007995) but still returned 2,437 new endpoints more than 3% off the exact endpoint where double agrees within 3%. Adding a relative coordinate-change tolerance of 0.001 reduced this to 2,291. Tightening again to 0.0001 for both upper limits in the tolerance formulas gave 2,261 such endpoints. Among the correlated float fits the strictest variant recovered 92 sides instead of 100, and still had 42 newly complete contours with a point off the 3% target. The two-well example tests a different property, the choice of conditional basin.

## Rerun the likelihood benchmark

[The existing independent likelihood profiler](../likelihoods.py) was also rerun on seeds 0–99 with Python 3.14, NumPy 2.5.5 and SciPy 1.18.1, using the matching iminuit build for each ROOT revision.

| Model | Baseline valid intervals | Earlier precision behavior | Combined | Complete contours, same order |
| --- | ---: | ---: | ---: | ---: |
| Gaussian | 100/200 | 199/200 | 200/200 | 3, 83, 100 |
| Exponential decay | 300/300 | 295/300 | 300/300 | 100, 96, 100 |
| Poisson | 98/396 | 378/396 | 380/396 | 0, 97, 99 |

Under the combined patch the maximum absolute-endpoint differences, normalized by the corresponding double MINOS error magnitude, were 0.122%, 0.007%, and 0.605% respectively. The corresponding maximum differences in the raw errors were 4.571%, 1.011%, and 11.427%. The absolute endpoint differences include the fitted center shifts between precisions. The maximum independent contour-level errors with the patch were 0.188%, 0.127%, and 0.608% of the target level. The combined patch used 87,732 Poisson fit and MINOS calls and 90,206 Poisson contour calls, compared with 57,440 and 65,872 with the earlier precision behavior.

## Reproduce

Build the four standalone probes separately against a baseline and candidate library. Set `ROOT_SRC` and `MINUIT_BUILD` to the matching ROOT source and standalone Minuit2 build for each compilation. Set `PROBES` to this directory and `variant` to the build label, for example `base` or `combined`. Use a disposable working directory for the executables and output.

```sh
for probe in counterexamples correlated-grid shoulder-grid wells-grid; do
    c++ -std=c++17 -O2 -DMATHCORE_STANDALONE -DROOT_Math_VecTypes \
        -I"$ROOT_SRC/math/minuit2/inc" -I"$ROOT_SRC/math/mathcore/inc" \
        -I"$ROOT_SRC/core/foundation/inc" "$PROBES/$probe.cxx" \
        "$MINUIT_BUILD/lib/libMinuit2.a" "$MINUIT_BUILD/lib/libMinuit2Math.a" \
        -o "$probe-$variant"
done
```

With executables named for their respective builds:

```sh
./counterexamples-base shoulder 0
./counterexamples-base shoulder 1
./counterexamples-combined shoulder 1
./counterexamples-base wells 0
./counterexamples-base wells 1
./counterexamples-combined wells 1
./counterexamples-combined budget 1 8 3
./correlated-grid-combined 1 5400 5393
./correlated-grid-base 0 4640 4638
./correlated-grid-contour-only 0 4640 4638
./wells-grid-combined 1 6136
```

For the grids, a first argument of `0` runs the FCN in double precision and a first argument of `1` uses single precision and sets the fit precision to `1e-7`.

```sh
./correlated-grid-base 0 7200 > correlated-double.txt
./correlated-grid-base 1 7200 > correlated-base.txt
./correlated-grid-combined 1 7200 > correlated-combined.txt
python "$PROBES/score-grid.py" correlated-base.txt correlated-combined.txt correlated-double.txt

for probe in shoulder-grid wells-grid; do
    "./$probe-base" 0 > "$probe-double.txt"
    "./$probe-base" 1 > "$probe-base.txt"
    "./$probe-combined" 1 > "$probe-combined.txt"
    PYTHONDONTWRITEBYTECODE=1 python "$PROBES/score-shoulder.py" \
        "$probe-base.txt" "$probe-combined.txt" "$probe-double.txt"
done
```

Linux and RooFit are outside these independent measurements.
