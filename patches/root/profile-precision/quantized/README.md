# Identical rounded values, different MINOS errors

[Move the probe in the browser](https://christophdeil.com/minuit-checks/fit-cases/rounding.html) · [Run the Python example](witness.py) · [Run the native comparison](quantized.cxx)

Two one-parameter costs are smooth and strongly convex, with one minimum each. They give exactly the same float32 output for **every** input. The exact MINOS endpoints coincide. The centers differ enough that no algorithm given just those rounded values can guarantee 3% accuracy for a signed error on both problems.

| Input | Center | Lower error | Upper error |
|---|---:|---:|---:|
| Unrounded left minimum | −0.02110681 | −0.52702425 | +0.56923787 |
| Unrounded right minimum | +0.02110681 | −0.56923787 | +0.52702425 |
| Minuit2 on either rounded cost | ≈ 0 | −0.54790094 | +0.54790094 |

ROOT `5a24534344` and iminuit 2.34.0 returned the same valid sides on macOS arm64 and Linux x86-64. Starting at 0.4 with step 0.2, `Up = 0.30` and precision `1e−7`, MIGRAD and MINOS together took 13 function calls. The largest error in a signed displacement was 3.961%, even though the endpoint level missed by only 0.0841% of `Up`. The covariance was 0.30 with status 3. At the exact minimum the curvature gives 0.00500074.

This is a limit on a guarantee from rounded values alone. It does not explain away the [precision regression](../README.md) on ordinary likelihoods. One can still compare changes on correctly specified models and require that they retain known good answers.

## Why the values coincide

Let `B = 8192.5`, `q = 2⁻¹⁰`, `r = sqrt(q/2)` and `z = x/r`. The two objectives before rounding are

```text
A(z)  = z²
C±(z) = 0.94 ± 0.02 z + 0.001 z²
F±(x) = B + r² [A(z) + h(C±(z) − A(z))]
```

Set `h(d) = 0` for `d ≤ 0` and `h(d) = d − 0.005` for `d ≥ 0.01`. Between them use `h = 0.01 t³ (1 − t/2)` with `t = d/0.01`. Its first derivative rises continuously from zero to one and its second derivative is continuous and nonnegative. The second derivative of the expression in brackets is a convex combination of 2 and 0.002 plus `h″(C′−A′)²`. Thus both functions are twice continuously differentiable and strongly convex.

- For `|z| ≤ 1` the quantity in brackets lies between `A` and `max(A,C±) ≤ 1`. The whole region rounds to `B` because `q` is one float32 spacing there and the tie at `B + q/2` rounds to the even significand.
- For `|z| ≥ 1` both functions equal `B + x²`. They are identical before rounding there.

The left and right minimizers are reflections, with magnitude `c = 0.02110681066`. The reference endpoints are ±`a` with `a = 0.54813106221`. The two possible upper errors have magnitudes `s = a−c` and `l = a+c`. The best common estimate for the worst relative error is the harmonic mean `2sl/(s+l)`, obtained by equating the two relative errors. Its worst miss is `(l−s)/(l+s) = c/a = 3.8506868%`. This bound applies even with unlimited function calls. [Decimal bisection](reference.py) verifies the signed widths independently of the direct [Python minimization](witness.py).

For a second parameter `w = y/r`, replace every `z²` in `A` and `C±` by `z²+w²`. The nuisance minimum is always at zero because the derivative of the bracketed expression with respect to `w²` lies between 0.001 and 1. The same rounding argument applies on the disk. In released iminuit and the bindings built against the pinned ROOT version on both platforms, the two fits return identical signed errors in 32 calls. The complete eight-point 68% contours also agree, with 52 more calls and a maximum level error of 0.161%.

## Can the edges of a rounding bin improve the center?

If the underlying profile is unimodal and rounding is monotone, two higher observations on opposite sides of a low observation bracket a minimizer. For the example above, 18 additional probes around the returned center give an outer bracket of ±0.02219774. Both true centers are inside it. A flat run of values is useful evidence of uncertainty in the center.

The [experiment](quantized.cxx) bisects each observed edge eight times and tries a fresh MIGRAD fit from the midpoint under a 50-call request. It requires a valid result, covariance status 3, a nonincreasing objective and an improved distance to the proposed midpoint. Each family below contains 144 cases. A side passes if valid and within 3% of the exact signed error. Comparisons are paired by case and side. Counts with two entries give macOS then Linux.

| Family | Valid sides, both | Misses before → after | Adopted fits | FCN calls before → after |
|---|---:|---:|---:|---:|
| Quadratic | 288 | 0 → 0 | 112 | 2,272 → 5,255 |
| Binomial logit | 242 | 20 → 11 | 52 / 51 | 4,411 → 7,628 / 7,619 |
| Skewed cost | 230 | 63 → 63 | 0 | 4,542 / 4,514 → 7,961 / 7,933 |
| Translated right minimum | 288 | 242 → 288 | 119 | 2,497 → 5,445 |

The worst quadratic error fell from 2.459% to 0.137%. Nine logit sides crossed into tolerance. On translated examples **46 previously accurate sides failed**, even as the worst error fell from 6.451% to 3.962%. No validity bits changed. All 581 double-precision controls per platform matched field for field. Keep the bracket as a diagnostic under the stated assumptions. The midpoint is unsafe as an automatic replacement.

## What helps on this example

Computing the objective without the offset before rounding let the model distinguish the two centers. With default stopping settings the estimate still stayed near zero. Tightening the tolerance alone to `1e−6` gave an invalid result. Also supplying analytical first and second derivatives gave signed errors within 0.000124% in 52 objective, seven gradient and two second-derivative calls. The covariance matched the curvature at the returned point while missing the curvature at the true minimum by 8.49%. Here the curvature changes quickly over a very short distance.

## Replay

The Python example needs only iminuit and its dependencies. Use the [standalone baseline](../../validation-1231/README.md) for the C++17 comparison. The script writes the executable and CSV in the scratch directory. The native run also compares the two rounded outputs at 100,001 points. The all-input result follows from the construction above.

```sh
src=$PWD/patches/root/profile-precision/quantized
uv run --python 3.14 --with iminuit==2.34.0 python -B "$src/witness.py"
# From the prepared scratch directory after check.sh base
bash "$src/run.sh"
```

The [interactive plots](../../../../docs/fit-cases/rounding.mjs) evaluate the formulas with and without rounding. The displayed fit results are recorded measurements.
