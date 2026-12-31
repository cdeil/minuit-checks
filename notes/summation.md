# How precise is the sum in the cost functions?

Background: [#1175](https://github.com/scikit-hep/iminuit/pull/1175) removes the sort before the sum in `UnbinnedNLL`.
The open question in its review is whether a more precise sum is worth its cost. Measured on 2026-12-18 with
NumPy 2.5.5, numba 0.68.1 and Python 3.14 on the two machines of the [benchmarks](benchmarks.md).
Scripts: [checks/summation/](../checks/summation).

## In short

- **`np.sum` is already at the last bit.** For a million log-likelihood terms it differs from the exactly rounded
  result by at most 1 ulp (unit in the last place), and it agrees with it in about 70 % of the cases.
  With 100 million terms it is still within 1 ulp.
- **The sort never helped.** It costs 40 to 250 times the sum and is not more precise. For terms of both signs it is worse.
- **An exactly rounded sum costs little, but changes nothing in a fit.** Block sums plus `math.fsum` cost 20 to 30 % more
  than `np.sum`. Fit results differ by 10⁻⁹ of an error.
- **The imprecise path is numba.** Inside a jitted function `np.sum` is a plain loop: hundreds to thousands of ulp off
  for a million terms. This is known at numba and not fixed: [numba#10412](https://github.com/numba/numba/issues/10412).
- **The other jitted cost functions pay off only for small arrays.** Below 1000 points they are 1.4 to 14 times faster
  than NumPy, from 10 000 points on they are slower and less precise.
- **NumPy could offer a precise sum at twice the time of `np.sum`**, for every axis. A prototype and the comparison with
  other languages and libraries are in [numpy-sum-accuracy](https://github.com/cdeil/numpy-sum-accuracy) (December 22, 2026).
- **What limits the precision is the size of the total.** A sum of 1.8 million cannot be known better than 2·10⁻¹⁰,
  whatever the algorithm. RooFit and zfit subtract an offset for this reason.

## Sum of one million terms

Error against `math.fsum` in ulp of the total, mean and maximum over 40 random data sets.
"Realistic" are log densities of a normal distribution and of a peak on an exponential background, which gave the same
numbers. "Wide" are normal numbers of both signs with a width of 20, which is harder than any likelihood.
Taking the logarithm of the same array takes 1.5 ms (Mac) and 2.1 ms (Linux).

| Method | Mac | Linux | Realistic: mean, max | Wide: mean, max |
|---|---|---|---|---|
| `np.sum` (pairwise) | 0.10 ms | 0.13 ms | 0.3, 1 | 5, 54 |
| `np.sum(np.sort(x))`, the current code | 24 ms | 5.8 ms | 0.3–0.5, 1 | 948, 12970 |
| Block sums of 1024 with `np.sum`, then `math.fsum` | 0.12 ms | 0.16 ms | 0.0, 1 | 6, 122 |
| TwoSum in a pairwise tree, pure NumPy | 1.5 ms | 3.5 ms | 0, 0 | 0, 0 |
| Neumaier in 4096 lanes, pure NumPy | 2.0 ms | 2.9 ms | 0, 0 | 0, 0 |
| `math.fsum` | 18 ms | 23 ms | exact | exact |
| `sum(x.tolist())`, Neumaier since Python 3.12 | 10 ms | 13 ms | 0, 0 | 0, 0 |
| `np.sum(x, dtype=np.longdouble)` | 0.10 ms | 2.3 ms | 0.3, 1 on the Mac; 0, 0 on Linux | 5, 54; 0, 0 |
| numba: `np.sum`, which is a plain loop there | 0.47 ms | 0.38 ms | 150–177, 445 | 684, 18156 |
| numba: Kahan loop | 1.8 ms | 1.5 ms | 0, 0 | 1, 6 |
| numba: Neumaier loop | 0.62 ms | 0.92 ms | 0, 0 | 0, 0 |
| numba: pairwise with eight accumulators, as in NumPy | 0.30 ms | 0.45 ms | 0.3, 1 | 5, 54 |

With 100 million terms (Linux, 3 data sets) `np.sum` stays within 1 ulp for realistic terms, block sums plus `fsum`
are exact at 1.1 times the cost, and the plain loop is 300 to 1800 ulp off on average.

`longdouble` has 80 bits only on x86 with Linux or macOS. On Apple Silicon and on Windows it is the same as `float64`.

## Effect on a fit

`UnbinnedNLL` with one million events, a peak on an exponential background and four parameters, three data sets.
The reference is the same fit with `math.fsum`.

| Sum | Function calls | Largest shift of a value | Largest change of an error | Noise of the function value |
|---|---|---|---|---|
| `np.sum` | same | 1.5·10⁻⁹ of its error | 2·10⁻⁷ | 1·10⁻¹⁰, at most 1 ulp |
| sorted, as today | same | 7·10⁻¹⁰ | 5·10⁻⁷ | 1.5·10⁻¹⁰ |
| plain loop, as in numba | 2 more in two of three fits | 4·10⁻⁷ | 1·10⁻⁴ | 5·10⁻⁸ |

One ulp of the total of 1.8 million is 2.3·10⁻¹⁰. Even an exact sum is rounded to that. If the logarithms at the start
values are subtracted term by term, the total near the minimum is of order one and one ulp is 10⁻¹⁶.

## The jitted cost functions

After [#1175](https://github.com/scikit-hep/iminuit/pull/1175) four functions still have a numba version:
`chi2`, `poisson_chi2`, `multinomial_chi2` and the soft L1 loss of `LeastSquares`.
Measured with iminuit `develop` on the Mac and 2.33.0 on Linux, numba 0.68.1.
Scripts: [jit_sizes.py](../checks/summation/jit_sizes.py), [jit_fit.py](../checks/summation/jit_fit.py).

### One call

Time of the numba version divided by the time of the NumPy version, Mac / Linux. Below 1 numba is faster.
The error is that of the numba version against `math.fsum` in ulp, over 20 data sets (8 for a million points).

| Points | `chi2` | `poisson_chi2` | `multinomial_chi2` | Soft L1 | Error: mean, max |
|---|---|---|---|---|---|
| 10 | 0.15 / 0.14 | 0.09 / 0.07 | 0.09 / 0.07 | 0.09 / 0.09 | 0–1, 6 |
| 100 | 0.22 / 0.19 | 0.21 / 0.17 | 0.23 / 0.18 | 0.17 / 0.14 | 0–3, 8 |
| 1000 | 0.71 / 0.61 | 0.67 / 0.68 | 0.71 / 0.71 | 0.57 / 0.50 | 4–5, 14 |
| 10 000 | 1.44 / 1.27 | 1.02 / 1.15 | 1.05 / 1.22 | 0.97 / 1.01 | 11–15, 42 |
| 100 000 | 1.84 / 1.45 | 1.06 / 1.08 | 1.11 / 1.20 | 1.04 / 1.08 | 30–62, 188 |
| 1 000 000 | 1.79 / 1.20 | 1.07 / 1.14 | 1.12 / 1.21 | 1.03 / 0.91 | 80–163, 561 |

The NumPy versions are within 1 ulp from 10 000 points on, and within 7 ulp below.
A call with 100 points takes 0.25 to 1.2 µs with numba and 1.1 to 7.2 µs with NumPy.

### A whole fit

`migrad` and `hesse` with a cheap model (a straight line, a normal distribution), time per fit in ms, Mac / Linux.

| Fit | Points or bins | With numba | NumPy only |
|---|---|---|---|
| `LeastSquares` | 100 | 0.15 / 0.17 | 0.20 / 0.21 |
| `LeastSquares`, soft L1 | 100 | 0.22 / 0.25 | 0.41 / 0.42 |
| `BinnedNLL` | 100 | 0.34 / 0.42 | 0.52 / 0.65 |
| `ExtendedBinnedNLL` | 100 | 0.45 / 0.58 | 0.76 / 0.97 |
| `LeastSquares` | 1000 | 0.21 / 0.26 | 0.23 / 0.28 |
| `BinnedNLL` | 1000 | 0.83 / 1.08 | 1.01 / 1.22 |
| `LeastSquares` | 100 000 | 8.0 / 31 | 4.7 / 21 |
| `LeastSquares`, soft L1 | 100 000 | 22 / 54 | 22 / 54 |
| `BinnedNLL` | 100 000 | 72 / 92 | 66 / 86 |
| `ExtendedBinnedNLL` | 100 000 | 112 / 146 | 102 / 141 |

The number of function calls is the same in all fits but one: `LeastSquares` with 100 000 points needs 50 calls
with numba and 46 with NumPy, on both machines.

### Start of the process

| Step | With numba | NumPy only |
|---|---|---|
| `import iminuit.cost` | 349 ms / 85 ms | 23 ms / 7 ms |
| First call of the four functions, compiled code already in numba's cache | 302 ms / 119 ms | 0.1 ms |
| First call on the very first run, which compiles (Mac) | 1.7 s | |

numba costs 0.2 to 0.65 s per process and saves 0.04 to 0.4 ms per small fit.
A process recovers the start after roughly 500 to 13 000 small fits.

### Why the jitted versions are less precise

The terms are identical in both versions, and a plain loop over the NumPy terms gives the same result as numba.
In a first test every bin of `poisson_chi2` had the same expectation, and the numba result was 21 630 ulp off for a
million bins: a few term values repeat, and the rounding of a plain loop then adds up instead of averaging out.
An absolute error of 3·10⁻⁶ on a chi-square of a million still does no harm.
The jitted `_unbinned_nll`, which #1175 removes, took 57 to 66 ms for a million events against 8 to 27 ms for the
NumPy version, and was 265 ulp off.

## What other projects do

| Project | Sum of the likelihood terms |
|---|---|
| NumPy | Pairwise since 1.9 (2014), which closed [numpy#2448](https://github.com/numpy/numpy/issues/2448). No compensated sum: [numpy#8786](https://github.com/numpy/numpy/issues/8786) is open since 2017. Pairwise only along the fast axis; `cumsum`, `einsum` and reductions that cast in chunks are not |
| Python | [`math.fsum`](https://docs.python.org/3/library/math.html#math.fsum) is exact. The builtin `sum` uses Neumaier since 3.12, for `float` objects only, so not for `sum(array)` |
| SciPy | Nothing public |
| ROOT, RooFit | [`ROOT::Math::KahanSum`](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/mathcore/inc/Math/Util.h#L95-L141) with several accumulators. The likelihood keeps sum and carry and [subtracts an offset](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/roofit/roofitcore/src/RooFit/EvalContext.cxx#L101-L113) from both |
| Minuit2 | Plain loops in its own Fumili cost functions |
| zfit | [Kahan sum above 200 000 events](https://github.com/zfit/zfit/blob/c567d3103ddff7848a3f595f7c032ee1821877d4/src/zfit/core/loss.py#L131-L141), and a constant subtracted per event by default |
| pyhf, Gammapy (most statistics) | `np.sum` |
| Sherpa | [Kahan sum](https://github.com/sherpa/sherpa/blob/b98a9e3e637d9ce9d1859b7d0dd8d6c4e2de3ef2/sherpa/include/sherpa/utils.hh#L214-L230) in C++ |
| Stan, numba | Plain loop |
| Julia, Arrow, PyTorch | Pairwise or blocked sums |
| pandas, Polars | Kahan in group and rolling sums. pandas 3.1 uses a pairwise sum for sorted groups ([pandas#65103](https://github.com/pandas-dev/pandas/pull/65103)) |
| DuckDB | Plain `sum`, and a separate function `fsum` (Neumaier). Kahan was the default for two days in 2021 and was too slow ([duckdb#2517](https://github.com/duckdb/duckdb/pull/2517)) |
| Boost.Histogram | Neumaier accumulator, [documented as 3 to 5 times slower](https://github.com/boostorg/histogram/blob/dd8498eee7ec2196e2ba8239e269d88fd4534972/include/boost/histogram/accumulators/sum.hpp#L20-L28) |

Compensated sums (Kahan, Neumaier) cost 4 to 7 operations per element and need a loop, so they are only available
with a compiler. With numba they work only without `fastmath`, which iminuit does not set.

## Where this is tracked in numba and NumPy

| Where | What | State |
|---|---|---|
| [numba#2855](https://github.com/numba/numba/issues/2855) | First report that numba sums in a plain loop and is less precise than NumPy | Open since 2018 |
| [numba#10412](https://github.com/numba/numba/issues/10412) | Request to follow NumPy (pairwise) and Python (Neumaier) in `sum` and `np.sum` | Open since January 2026, no comments |
| [numba#10898](https://github.com/numba/numba/issues/10898) | A float `np.sum` is 4 to 5 times slower in numba than in NumPy | Open since October 2026. Two open pull requests cover parts of the speed; neither changes the order of the additions |
| [numba#2869](https://github.com/numba/numba/pull/2869), [numba#3046](https://github.com/numba/numba/pull/3046) | Pairwise summation for numba | Not merged. The second was closed in 2023 as abandoned |
| [numba#8485](https://github.com/numba/numba/issues/8485) | `math.fsum` inside jitted code | Open since 2022 |
| [numpy#8786](https://github.com/numpy/numpy/issues/8786) | A compensated or exact sum for arrays (Kahan, Neumaier, `fsum`) | Open since 2017. In 2025 a maintainer called it a reasonable request and a new function the simplest way. A prototype, test cases and benchmarks are in [numpy-sum-accuracy](https://github.com/cdeil/numpy-sum-accuracy). [Asked on December 22, 2026](https://github.com/numpy/numpy/issues/8786#issuecomment-7952376325) if NumPy wants it, no answer yet |
| [numpy#14909](https://github.com/numpy/numpy/issues/14909) | Stable summation for `cumsum` | Open since 2019 |

## Suggestions

1. **Merge [#1175](https://github.com/scikit-hep/iminuit/pull/1175) with the plain `np.sum`.** It is 40 to 250 times
   faster than the sort and as precise.
2. **Optional: block sums plus `math.fsum`** (five lines) if an exactly rounded result is wanted. It needs terms of
   one sign to be reliable, which a sum of logarithms usually has. No fit result changes.
3. **The four remaining numba versions are fine as they are.** They pay off for small arrays. For large arrays they
   are slower and less precise than NumPy, but the error does no harm in a fit. A size limit in their wrappers
   (numba below about 10 000 points, NumPy above) would be a possible improvement. It is not urgent, and the precision
   improves by itself once numba sums pairwise.
4. **Separate idea: an offset option** as in RooFit and zfit. It is the only measure that makes the function value
   more precise than the last bit of a large total.
