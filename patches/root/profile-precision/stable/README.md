# Stable likelihoods with unmodified Minuit2

On the original Poisson sample, evaluating the deviance per bin restores all 400 intervals and all 100 contours on both platforms at declared precision `1e-7`. Evaluating the original likelihood in float32 and then subtracting the same constant regains most of the results and still loses usable sides. A Gaussian cost centered on its sample moments also restores all results. The exponential residual sum of squares already works. A large offset introduced by centering at the supplied starting point makes that model fail.

## Objectives

All fits use the random draws, starts, bounds and `Up` values of the original experiment. Every variant evaluates the model and accumulates the FCN in float32. `raw` uses the original cost. `shifted` subtracts a constant from the already rounded result in double. `stable` computes the difference algebraically. `initial` uses the supplied starting point as the anchor. [Original likelihoods](../likelihoods.py)

- **Poisson.** For a positive observed count `n` and a predicted count `λ`, set `u = (λ − n)/n`. Half the deviance contributes `n [u − log(1 + u)]`, with a Taylor expansion of the bracket for small `|u|`. A zero count contributes `λ`. The reference is the saturated model, which uses the observed counts directly. The initial-anchor experiment translates this already stable deviance by its value at the start. [Per-bin implementation](../basins/poisson.py)
- **Gaussian.** With sample mean `m` and maximum-likelihood sample deviation `s`, the stable NLL above its minimum is `N [u − log(1 + u) + (μ − m)²/σ²]/2`, with `u = (s/σ)² − 1`. The moments come from the supplied data. The initial-anchor expansion uses moments about the starting mean and width.
- **Exponential decay.** The original sum of squared residuals is already relative to the saturated model. The two relative costs use `(r − d)² − r² = d(d − 2r)`, where `r` is the data minus the anchor prediction and `d` is the change in prediction. `stable` solves for amplitude and intercept at the supplied starting decay time to choose an anchor. `initial` uses the supplied amplitude and intercept directly. The change in the exponential uses `expm1`.

The anchors use observations and starting values available before MIGRAD. On macOS over 2,000 draws the median absolute fitted objective for exponential decay moves from 35.9 for `raw`, through 108.5 for `stable`, to 3,697.8 for `initial`. For Poisson the same sequence is 3,480.5, 12.8 and 34.8. The size of the value supplied to Minuit influences the finite-difference steps. At a Poisson objective magnitude near 3,480 the float32 spacing is about `0.00024`. Subtracting a constant after rounding preserves that spacing. The deviance calculated per bin has a float32 spacing near `0.000001` at magnitude 13. [Objective definitions](objectives.py)

## Verification

The scorer checks every returned valid MINOS side, including those from incomplete intervals, and each contour vertex. A complete contour has eight distinct vertices and closure at 68% for the first two parameters. The targets are `Up` and `-2 Up log(0.32)`. The scorer evaluates the profile rise above the independently fitted double minimum and flags an error exceeding 3% of the target or a side on the wrong side of that minimum. Gaussian profiles are analytic. For exponential decay and Poisson the scorer starts at the independent joint minimum and uses double least squares with analytic derivatives and a stationarity check. It eliminates the exponential intercept analytically when profiling both plotted coordinates. For Poisson the conditional solution comes from signed deviance residuals and the scoring value comes from summing the original mathematical NLL in double with `math.fsum`. The two Poisson evaluations agree to `8e-12` in FCN units at each solution. [Independent scorer](score.py) · [Profile implementations](oracle.py)

The trials use unmodified ROOT `5a24534344` through iminuit `27c13b6c2b`, which reports version 2.34.0. The comparison wheel is iminuit 2.34.0 from PyPI. The Python versions are 3.14.10 on macOS arm64 and 3.14.8 on Linux x86-64, both with NumPy 2.5.5 and SciPy 1.18.1. On each machine the 6,000 raw records reproduce the existing replay, including all parent parameters, valid-side offsets, contour coordinates and call counts.

## Seeds 0–99

Each pair is macOS / Linux. Callback totals include all MINOS and contour attempts after a valid parent fit. Every reported valid MINOS side in these runs passes the independent check. The release wheel has two out-of-tolerance Poisson contour vertices on each machine.

| Model and objective | Valid parents | Complete intervals | Complete contours | Fit + MINOS calls | Contour calls |
|---|---:|---:|---:|---:|---:|
| Gaussian raw | 100 / 100 | 100 / 100 | 3 / 3 | 11,264 / 11,279 | 4,707 / 4,532 |
| Gaussian stable | 100 / 100 | 200 / 200 | 100 / 100 | 8,404 / 8,404 | 9,568 / 9,575 |
| Exponential raw | 100 / 100 | 300 / 300 | 100 / 100 | 19,465 / 19,410 | 28,917 / 28,923 |
| Exponential stable | 100 / 100 | 300 / 300 | 100 / 100 | 20,429 / 20,463 | 29,587 / 29,599 |
| Exponential initial | 100 / 100 | 101 / 100 | 38 / 39 | 22,478 / 22,431 | 17,027 / 17,411 |
| Poisson raw | 99 / 100 | 98 / 95 | 0 / 0 | 42,053 / 42,037 | 5,772 / 5,955 |
| Poisson release wheel, raw | 99 / 100 | 379 / 388 | 97 / 95 | 57,375 / 57,358 | 65,539 / 65,791 |
| Poisson shifted | 97 / 99 | 383 / 390 | 97 / 99 | 34,890 / 35,668 | 47,591 / 48,103 |
| Poisson stable | 100 / 100 | 400 / 400 | 100 / 100 | 34,929 / 34,718 | 46,126 / 46,191 |
| Poisson initial | 100 / 100 | 400 / 400 | 100 / 100 | 34,330 / 34,411 | 48,499 / 48,526 |

For Poisson on macOS and Linux respectively, `stable` adds 567 and 564 valid sides, with zero losses compared with `raw`. `shifted` adds 545 and 555 valid sides and loses seven and five. On macOS seed 42 loses the parent fit after 605 calls with `shifted`. It had three valid sides with `raw`. With `stable` the parent fit takes 114 calls and all eight sides pass the check. On Linux seed 2 loses the parent fit and five valid sides with `shifted` and recovers all eight sides with `stable`.

The release wheel returns a complete Poisson contour for macOS seed 10 with vertex `(19.665117, 75.237783)` at `0.822411` times its target level. The independent contour crosses the ray through that vertex at approximately `(19.534948, 74.899636)`. On Linux the worst release vertex is seed 26 at `(22.155981, 74.982939)`, with level ratio `0.963196`. The largest level errors from `stable` are 0.027% of the endpoint target and 0.206% of the contour target on both platforms.

## Seeds 0–1,999

Each pair is macOS / Linux. `stable` for Gaussian and Poisson plus `raw` for exponential decay give all 18,000 intervals and 6,000 contours on each machine. The largest errors across those three runs are 0.087% / 0.077% of the MINOS target and 0.210% / 0.208% of the contour target. The successful fits require 1,255,048 / 1,253,962 fit and MINOS callbacks and 1,691,865 / 1,692,472 contour callbacks.

| Model and objective | Valid parents | Complete intervals | Complete contours | Fit + MINOS calls | Contour calls |
|---|---:|---:|---:|---:|---:|
| Gaussian raw | 2,000 / 2,000 | 2,000 / 2,000 | 72 / 73 | 228,264 / 228,219 | 90,122 / 90,644 |
| Gaussian shifted | 2,000 / 2,000 | 4,000 / 3,999 | 2,000 / 1,998 | 172,289 / 172,446 | 187,929 / 188,134 |
| Gaussian stable | 2,000 / 2,000 | 4,000 / 4,000 | 2,000 / 2,000 | 169,005 / 168,997 | 190,759 / 190,779 |
| Gaussian initial | 2,000 / 2,000 | 4,000 / 4,000 | 1,990 / 1,992 | 197,936 / 198,018 | 210,334 / 210,565 |
| Exponential raw | 2,000 / 2,000 | 6,000 / 6,000 | 2,000 / 2,000 | 389,511 / 389,244 | 579,754 / 579,811 |
| Exponential shifted | 2,000 / 2,000 | 6,000 / 6,000 | 2,000 / 2,000 | 407,636 / 407,542 | 592,259 / 592,358 |
| Exponential stable | 2,000 / 2,000 | 6,000 / 6,000 | 2,000 / 2,000 | 407,661 / 407,502 | 592,023 / 592,029 |
| Exponential initial | 2,000 / 1,999 | 2,021 / 2,017 | 946 / 955 | 451,926 / 451,024 | 387,730 / 389,790 |
| Poisson raw | 1,998 / 1,999 | 1,905 / 1,915 | 0 / 0 | 840,142 / 838,514 | 119,269 / 119,442 |
| Poisson shifted | 1,976 / 1,986 | 7,783 / 7,812 | 1,976 / 1,986 | 701,583 / 707,978 | 967,397 / 971,569 |
| Poisson stable | 2,000 / 2,000 | 8,000 / 8,000 | 2,000 / 2,000 | 696,532 / 695,721 | 921,352 / 921,882 |
| Poisson initial | 2,000 / 2,000 | 8,000 / 8,000 | 2,000 / 2,000 | 687,285 / 688,172 | 970,408 / 970,253 |

Failed Poisson parent fits account for a further 1,151 / 623 callbacks with `raw` and 14,741 / 8,489 with `shifted`. The failed Linux exponential parent with `initial` uses 411 callbacks.

- **Gaussian.** `stable` gains 3,132 / 3,128 sides and 1,928 / 1,927 contours with zero losses compared with `raw`. After-rounding translation loses one raw side on Linux. Centering at the initial point yields every interval and falls short of the full contour count by 10 / 8.
- **Exponential decay.** The original residual cost already returns every interval and contour on both machines. The initial-anchor algebra loses 6,862 / 6,880 raw sides and 1,054 / 1,045 complete contours, and on Linux one parent fit. All sides and contour vertices that it returns meet the 3% accuracy criterion.
- **Poisson.** `stable` gains 11,388 / 11,415 sides with zero losses compared with `raw`. The maximum endpoint and vertex errors are 0.039% / 0.040% and 0.210% / 0.208% respectively. The post-rounded `shifted` objective gains 11,169 / 11,256 sides and loses 94 / 85, with 24 / 14 invalid parents. The initial anchor applied to the already stable deviance returns all results and uses more contour calls than the saturated anchor. The raw Poisson cost returns one / two partial contours, all returned vertices within 3%.

On macOS seed 243, raw Poisson MINOS marks both width endpoints valid at `2.846495936` and `3.223423579`. The independent profile rises are `1.038260840 Up` and `1.038277506 Up`. The accurately solved crossings are `2.849800878` and `3.219681340`, and `stable` returns `2.849799522` and `3.219687607`. These are the only two valid sides in the extended benchmark outside 3%, including the anchor experiments.

## A competing conditional minimum

The exact profile in the two-well example is `min(x², 0.1 + x²/8)`. The upper endpoint for `Up = 1` is `sqrt(7.2)`. With float32 and the constant offset of 1024, the unmodified solver rejects its upper side. With zero offset it reports a valid upper side at `1.0000000014`, at `0.2250000004 Up`. The double runs return the same wrong branch with either offset. The nuisance search follows the parent well. Removing the offset resolves the numerical rejection and leaves the competing conditional minimum undetected. [Two-well example](../alternative/remote-well.cxx) · [Exact-profile reproduction](test_stable.py)

## Reproduce

Build variants `base` and `release642`. Point `BUILD` to the build output and `OUT` to a scratch directory. Run from the repository root. [Pinned build script](../build.sh)

```sh
p=$PWD/patches/root/profile-precision/stable
py=$BUILD/env/bin/python
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1
mkdir -p "$OUT"
PYTHONPATH="$BUILD/base" "$py" -B "$p/check.py" "$OUT/base-100.jsonl"
PYTHONPATH="$BUILD/base" "$py" -B "$p/check.py" "$OUT/base-1900.jsonl" --first 100 --count 1900
PYTHONPATH="$BUILD/release642" "$py" -B "$p/check.py" "$OUT/release-100.jsonl" --variants raw
"$py" -B "$p/score.py" "$OUT/base-100.jsonl"
"$py" -B "$p/score.py" "$OUT/base-100.jsonl" "$OUT/base-1900.jsonl"
"$py" -B "$p/score.py" "$OUT/release-100.jsonl"
(cd "$p" && PYTHONPATH="$BUILD/base" "$py" -B -m unittest -q test_stable)
PYTHONPATH="$BUILD/base" "$py" -B "$p/test_stable.py"
```

To compare the collected raw results with the earlier saved replay, pass `--recorded-raw "$BUILD/traces-float-2000-base.jsonl"` to `score.py`.
