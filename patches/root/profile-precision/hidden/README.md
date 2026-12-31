# A change to the profile outside the sampled nuisance region

The single-precision Gaussian in the existing [compact regression](../independent/counterexamples.cxx) has an upper MINOS endpoint of 1.141598317. Adding a lower conditional branch supported at nuisance `sigma` between 4 and 5 moves the exact upper endpoint to 1.490510959. With the quartic retry, both objectives produce the same ordered transcript of callback coordinates and values, bit for bit. Both calls report a valid upper endpoint of 1.141600690. The exact modified profile reaches just 0.312502 of `Up` at that coordinate.

| Build and precision | Valid upper sides for both objectives | Parent + upper calls per objective | Largest sampled nuisance value |
|---|---|---:|---:|
| Baseline, float | No | 20 + 4 | 2.115256 |
| Quartic retry, float | Yes | 20 + 47 | 3.772157 |
| Both builds, double | Yes | 18 + 6 | 2.006066 |

The parent minimum is identical for the two objectives in exact arithmetic. The baseline double result is also wrong on the modified objective. Agreement with the double baseline therefore gives no information about the extra branch in this example. The example controls the entire sequence of function values observed by the recovery check. A finite set of samples can exclude a deeper nuisance well only under additional assumptions about the objective away from the sampled points.

## Exact profile

Let `d = mu - 1` and `Up = 0.5`. For the ordinary Gaussian,

```text
G(mu, sigma) = 200 (log(sigma) + (4 + d²)/(2 sigma²))
G0 = 200 (log(2) + 1/2)
w = 2 sqrt(expm1(Up/100))
```

The minimizing nuisance coordinate is `sqrt(4 + d²)`, and the conditional increase over `G0` is `100 log1p(d²/4)`. Its upper endpoint is `1 + w`.

Define a second surface `B = G0 + Up (1/4 + (d/w)²/16) + (sigma − 4.5)²`. A smooth weight `h(sigma)` lies in `[0, 1]`, is zero outside `(4, 5)`, and is one at `4.5`. The modified objective is `(1 − h) G + h B`. For `|d| ≤ 0.5` the Gaussian optimum stays below 4. Each conditional minimum can be attained at its branch's optimum, so the exact profile increase is the smaller of the two analytic increases. Both reach `Up` at or before `d = sqrt(12) w`. The upper endpoint for their minimum is `1 + sqrt(12) w`.

## Reproduce

Use the [standalone build instructions](../../validation-1231/README.md) to build the baseline archive at ROOT `5a24534344` and a second archive with [the quartic patch](../curvature/quartic.patch). The runner expects the archives as `bin/base` and `bin/profile-quartic` under the standalone build directory. It checks analytic endpoint residuals, the relative coordinate errors, callback counts and transcript identity. The Release runs on macOS arm64 with Apple Clang 21 and Linux x86-64 with GCC 16.2 printed identical results.

```sh
bash patches/root/profile-precision/hidden/run.sh "$STANDALONE_BUILD" "$NEW_OUTPUT"
```
