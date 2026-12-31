# Covariance and plot scales in Minuit2

Three separate changes to how a result is represented. Each test fails when linked to [ROOT 5a24534344](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2). The tables below use Release libraries on macOS arm64 with Apple Clang and Linux x86-64 with GCC. The success counts agree on both systems.

## Changing the units of a covariance

Start with a covariance with diagonal `(1,1,1)` and a single off-diagonal pair `V₀₂=V₂₀=0.5`. The ordered eigenvalues are `0.5, 1, 1.5`. Multiplying the whole matrix by `1e−200` or `1e200` should multiply each eigenvalue by the same factor.

The reduction in [MnMatrix.cxx](https://github.com/root-project/root/blob/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2/src/MnMatrix.cxx#L326-L398) squares entries and compares their sum to `1e−35`. The small matrix loses the correlation. The large one can produce nonfinite results. The [revised patch](eigen-common-scale.patch) changes the scale in powers of two in `MnEigen` alone. The solver called by `MnPosDef` is untouched.

| Design | Inputs | Original correct | First scaling | Revised scaling |
|---|---:|---:|---:|---:|
| One correlated pair | 5,832 | 3,842 | 5,832 | 5,832 |
| Rank-one change to the identity | 5,832 | 3,225 | 5,832 | 5,832 |
| Permuted tridiagonal matrix | 5,832 | 3,232 | 5,832 | 5,832 |
| Diagonal, different units | 102 | 102 | 102 | 102 |
| Three dimensions, middle eigenvalue only | 61,398 | 36,601 | 46,350 | 41,695 |
| Four dimensions, all eigenvalues | 36,228 | 11,232 | 13,052 | 12,758 |

[First three designs and diagonal controls](spectrum.cxx) use the analytic spectra in 2, 3, 5, 10, 20 and 100 dimensions. Some combinations repeat the same matrix. The criterion is absolute error below `1e−5` after removing the common factor. Across the first four rows the largest error after the revision was below `3.20e−10`. The [three-dimensional test](mixed.cxx) adds a dimension in unrelated units and checks only the median eigenvalue in the units of the pair. That check missed a regression.

**Reject the [first scaling](eigen-units.patch).** In the [four-dimensional check](block.cxx) it loses 460 correct answers. For example, append `2⁶⁰` as a fourth diagonal entry to the example above. Scaling everything by `2⁻⁶⁰` pushes a resolvable independent block below the reduction threshold. The two extremes of the smaller block both become 1. This test checks the relative error of *each* ordered eigenvalue against `1e−5`.

The revised version skips a scale reduction that would take a nonzero component below double precision epsilon in the scaled matrix. No previously correct row was lost in these six designs. It still fails on many highly heterogeneous matrices. It also changes some last digits on well-scaled matrices. A robust general eigensolver is a separate question.

## A finite error definition near the top of the range

`MnUserParameterState` forms `2 Up` before multiplying by the inverse Hessian. With `Up = 1e308` even a diagonal value of `1/8`, whose variance is a representable `2.5e307`, gives an infinite error. A zero off-diagonal can turn into a NaN. [Apply the factor two last](large-error-def.patch) only when doubling `Up` would overflow.

[The replay](up.cxx) fits `k(x² + 2ρxy + y²)` at its true minimum with gradient and Hessian. It varies `k` over 22 powers of two, `ρ` over 25 values and the strategy over 0, 1 and 2. All 1,650 fits were valid and each used one FCN call. Each fit is then queried with nine successive values of `Up`, including the largest finite double and a return to the initial value. There were no additional evaluations.

| Strategy | State queries | All five normalized errors below 1e−12 before | After |
|---|---:|---:|---:|
| 0 | 4,950 | 132 | 198 |
| 1 | 4,950 | 3,300 | 4,950 |
| 2 | 4,950 | 3,300 | 4,950 |

The exact marginal variance is `Up / (k (1−ρ²))`. The test compares both variances, the covariance divided by this variance, and both errors. Strategy zero can retain a diagonal approximation. Only the uncorrelated cases pass the tight check at that strategy. The reported first error, first variance and covariance are finite in 9,900 → 14,850 records. All fields printed at or below half of the largest double are unchanged. This check covers rescaling a stored result. It does not imply that minimizing with a huge initial `Up` will work or that a genuinely unrepresentable variance can be returned.

## Narrow axes far from the origin

For `125 ± 2e−8` and 60 requested bins the absolute bin indices are about `1.25e11`. The original `mnbins` converts each index to an integer before subtraction. On these builds the result is zero bins. [Keep the truncated indices in double precision](plot-bin-range.patch) until subtracting them. The example then uses 42 bins and covers the input range.

[The independent grid](axis.cxx) checks both directions, nine origins, 61 scale exponents, seven requested counts and six asymmetric intervals. Of 46,116 axes, 35,284 → 46,116 cover the interval and have a consistent width, positive count and at most twice the requested count. Every previously correct row matches exactly. The tolerance on either endpoint is twice machine epsilon times the larger endpoint magnitude. The check covers axis calculation only. It does not test terminal labelling or a user-supplied width with an unrepresentable number of bins.

## Repeat

Build `base` with the [standalone instructions](../../root/validation-1231/README.md) first. Run the following in that scratch directory, keeping `scripts` set to the absolute path in those instructions.

```sh
q=$scripts/../../audit-2026-12-31/scale-check
for name in eigen-units eigen-common-scale large-error-def plot-bin-range; do
    cp "$q/$name.patch" "patches/$name.patch"
    bash "$scripts/check.sh" "$name"
done
bash "$q/run.sh"
```

On Linux follow the separate leak-check instructions for the original matrix implementation. Each of the three revised topics passed all 31 gtests in Release and Debug with AddressSanitizer, and 14 standalone CTests per machine. Each also passed the Linux run with the independent matrix storage fix and leak detection enabled. [Source tree catalog](../../root/validation-1231/catalog.tsv) · [Paired scoring](compare.py)
