# Stable formulas in the browser

[Live experiment](https://christophdeil.com/minuit-checks/transforms/precision.html) · [C++](precision.cpp) · [Verification](verify.mjs)

How many times can you halve a step starting at 1 while adding it to 1 still changes the result? These are significant bits, including the leading bit. Decimal precision is roughly bits × log₁₀(2). The sign and exponent take additional space. A tiny isolated number can be quite precise even when adding it to 1 has no effect.

| Measured C++ build | float | double | long double |
|---|---:|---:|---:|
| Apple Clang 21, macOS arm64 | 24 | 53 | 53 |
| GCC 16.2, Linux x86-64 | 24 | 53 | 64 |
| Emscripten 6.0.0, wasm32 | 24 | 53 | 113 |

[WebAssembly](https://webassembly.github.io/spec/core/bikeshed/#number-types) provides f32 and f64. Clang can lower wider operations to software routines. This measurement is for this toolchain. JavaScript supplies a double and receives a double, so the page caps the displayed agreement at 15 digits. The probe tests the arithmetic inside the module separately.

[Full MIGRAD fits in WebAssembly and native C++](../../maps/) confirm that stable formulas help even when the transformation is restricted to double.

## What survives a round trip?

Take x = 10⁻¹⁸ in [0, 1]. Each entry below is the returned x divided by the input. One would be perfect. The first three rows isolate **formulas**. No displacement of the start. The last row uses [the draft source](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/MnParameterTransformation.cxx#L38-L78) with [ROOT’s storage precision](https://github.com/root-project/root/blob/69784e8243adead44187addc5d2a9c233203d022/math/minuit2/src/MnUserTransformation.cxx#L205-L218). No MIGRAD or HESSE.

| Operation | macOS | Linux | Wasm |
|---|---:|---:|---:|
| Plain double sine formula | 0 | 0 | 0 |
| Plain long-double sine formula | 0 | 1.002887 | 1.000000 |
| Local angle, float | 0.99999994 | 0.99999994 | 0.99999994 |
| ROOT #24707, stored double angle | 1.000000005 | 1.000000005 | 1.000000005 |

The double formula rounds 2x − 1 to −1. A better inverse starts from v = asin(√x). Taking sin²v puts the small angle directly into a small result. For a lower limit a and width W, use (x − a)/W in place of x. Mirror at the upper end. A solver also needs a rule for crossing the interval. See the [limitations of choosing one end at the start](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/coordinates).

The draft keeps the usual angle u = 2v − π/2 and uses a stable expression for the small distance. Its approximation to π/2 uses double arithmetic. Then the angle is stored in a double. Near π/2 the distance between adjacent doubles is about 2.22 × 10⁻¹⁶ radians. For x = 10⁻³² the **entire** angular distance to the limit is about 2 × 10⁻¹⁶. Expect order-one relative error in x. More accurate trigonometry cannot recreate the missing input. The [Intel test of huge angles](https://github.com/cdeil/minuit-checks/blob/8275e11/patches/root/two-sided/ci.md) concerns a different effect.

## The same problem at a HEALPix pole

The [north polar projection in CDS HEALPix 0.10.3](https://github.com/cds-astro/cds-healpix-rust/blob/bf52607387fe4687c055cae090f78a00e584f359/src/lib.rs#L1323-L1338) also avoids 1 − sin φ through a half-angle identity. [Its inverse](https://github.com/cds-astro/cds-healpix-rust/blob/bf52607387fe4687c055cae090f78a00e584f359/src/lib.rs#L1506-L1526) takes acos well away from 1. Neither method restores detail already lost by rounding the original position.

Try a point one billionth of a radian below the north pole. These are the two equivalent formulas evaluated in Python using double precision.

```python
from math import cos, pi, sin, sqrt

phi = pi / 2 - 1e-9
print(sqrt(3 * (1 - sin(phi))))         # 0.0
print(sqrt(6) * cos(phi / 2 + pi / 4))  # about 1.224745e-9
```

The latitude still differs from the pole, but its sine already rounds to one. The second expression keeps the distance visible. In MINUIT we can likewise keep a tiny distance visible. We still have to decide [which way the fit should move](https://christophdeil.com/minuit-checks/transforms/precision.html#slope).

## Build and repeat

With a ROOT clone containing 69784e8, C++17 and Bash, run from minuit-checks

```sh
checks/wasm/precision/build.sh "$HOME/code/oss/root" --native
```

Omit `--native` with Emscripten 6.0.0 and Node installed to also rebuild, test and replace the 30 kB WebAssembly module. The standalone command `node checks/wasm/precision/verify.mjs` tests the committed module. Native output columns after the first line are type (0, 1, 2), e for x = 10⁻ᵉ, plain sine, stable sine, local angle, plain root, stable root and the real two- and one-sided ROOT conversions.

The [build script](build.sh) compiles the original transformation and machine precision sources at the pinned revision in a temporary directory. Rebuild with a different revision to relink. Copyright © 2005 LCG ROOT Math team, CERN/PH-SFT. [ROOT licence](../../../docs/wasm/licenses/goofit/LICENSE) · [LGPL 2.1 or later](../../../docs/wasm/licenses/goofit/LGPL2_1.txt).
