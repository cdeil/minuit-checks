# HESSE can repeat a curvature measurement and call it accurate

**Keep the changes experimental.** The one-dimensional example needs no data. At zero, the cost `x² + x⁴` with `Up=1` has curvature 2 and a local standard error of 1. The error returned by explicit HESSE can be 0.707107, with covariance status 3. Either a large initial step or a harmless constant in the objective is enough. An ordinary three-bin Poisson likelihood also shows this effect in two dimensions.

## Reproduce in Python

```python
from iminuit import Minuit

m = Minuit(lambda x: 1e7 + x*x*(1 + x*x), x=0)
m.errordef = 1
m.errors[0] = 1
m.strategy = 1
m.hesse()
print(m.errors[0], m.fmin.has_accurate_covar, m.nfcn)
```

[Run all examples](examples.py) with iminuit 2.34.0. These measurements agree on macOS arm64 and Linux x86-64. The reference C++ [scalar grid](scalar/probe.cxx) reproduces the effect on ROOT `5a24534344`.

| Constant | Input step | Returned error | Accurate flag | FCN |
|---:|---:|---:|---|---:|
| 0 | 1 | 0.9999995 | true | 10 |
| 0 | 1,000 | 0.7071068 | true | 10 |
| 10⁷ | 1 | 0.7071068 | true | 8 |
| 10⁷ | 1,000 | 0.0099995 | true | 10 |

With the constant and a unit step, the evaluated coordinates are `0, +1, −1, 0, +1, −1, +0.2, −0.2`. The first pair comes from `Numerical2PGradientCalculator`. In [MnHesse.cxx](https://github.com/root-project/root/blob/5a24534344/math/minuit2/src/MnHesse.cxx#L185-L306), the first curvature comparison uses the same step. Agreement with the starting curvature then supplies no independent information. The last two calls refine the gradient. The stored second derivative stays at 4, yielding `sqrt(2/4)`. For this function, the central second difference at step h is exactly `2 + 2h²`.

The [scalar panel](scalar/score.py) has 189,000 settings of seven objectives, with changes of units, translations, limits, initial steps, additive constants and strategies. The initial gradient and first HESSE pair repeat the same two distinct coordinates in 188,047 cases. Repetition alone does not imply inaccurate curvature. A pass requires a valid result, covariance status 3 and local standard error within 2% of the analytic value. The reference passes 101,991 cases.

| Experimental rule in [make.py](scalar/make.py) | Scalar gains / losses | Extra FCN on macOS | Valid MIGRAD gains / losses on macOS | Valid MIGRAD gains / losses on Linux |
|---|---:|---:|---:|---:|
| `shrinklarge` | 2,548 / 80 | 124,176 | 0 / 0 | 1 / 0 |
| `adapt` | 6,916 / 4 | 191,416 | 41 / 35 | 60 / 42 |
| `mild` | 20,634 / 0 | 374,150 | 236 / 607 | 289 / 641 |

The scalar gains and losses agree on both systems. `mild` quarters the step when the average rise is above 0.01 `Up` and 128 times the precision times `|f₀|+Up`, with room above the minimum step. It was the best of these rules on the scalar validation sample. Applying it inside minimization changed 97,280 previously valid MIGRAD records on macOS and 97,250 on Linux. The last two columns come from an independent [252,000-fit panel](../../root/validation-1231/results.md) per platform. Even `shrinklarge` changes 690 and 684 previously valid MIGRAD records and loses correct explicit HESSE results.

## The off-diagonal problem

[The two-dimensional C++ examples](witness.cxx) use the public API on the reference alone. Strategy 1 supports `SetHessianCentralFDMixedDerivatives(true)`. The objective's own counter agrees with `NFcn()`.

- For `B + [x(1+y)]² + y² + 0.6 x(1+y)y` the unique minimum is zero in both coordinates. The exact covariance has diagonal 1.0989011 and off-diagonal −0.3296703. Both axial sections are exactly quadratic. Starting at the minimum with unit input steps, the forward mixed difference gives `0.6 + 2h + 0.6k + hk` at steps h and k. For B = 10⁷ the actual steps are both about 1.54408. The central formula cancels these extra terms.
- For three independent Poisson counts of one, use means `exp(x)`, `exp(y)` and `exp(x+y)`. Sum `2(expm1(t) − t)` over the three log means and add a constant B. The exact covariance has diagonal 2/3 and off-diagonal −1/3. Use steps of `1/√2` at the origin.

| Cost | B | Mixed differences | Covariance status | C₀₀ | C₀₁ | FCN |
|---|---:|---|---:|---:|---:|---:|
| Polynomial | 0 | Forward | 3 | 1.099846 | −0.331384 | 19 |
| Polynomial | 10⁷ | Forward | 2 | 111.197370 | −111.054581 | 19 |
| Polynomial | 10⁷ | Central | 3 | 1.098901 | −0.329670 | 22 |
| Poisson | 0 | Forward | 3 | 0.666981 | −0.333727 | 23 |
| Poisson | 10⁵ | Forward | 3 | 0.724980 | −0.404310 | 19 |
| Poisson | 10⁵ | Central | 3 | 0.667334 | −0.334662 | 22 |

Status 2 indicates a positive-definite repair. Status 3 on the offset Poisson example conceals an error of 10.65% of the exact marginal variance in the off-diagonal. Central differences reduce that error to 0.20%. The constant changes the finite-difference scale. A sufficiently large offset can also erase significant bits in the returned function value.

## Comparing multidimensional alternatives

[The C++ grid](probe.cxx) uses two and four parameters, seven smooth models, four strategies, translated and rescaled coordinates, bounds and offsets up to 10¹¹. The held-out panel varies the settings and includes correlations much closer to singularity. Both panels include objectives rounded to a grid or subject to seeded jitter. The target is the covariance of the underlying smooth model. [A pass](score.py) needs a valid result, status 3 and every covariance entry within 2% of the geometric mean of the corresponding exact marginal variances.

Of 174,720 grid cases, 47,115 pass on the reference. Of 28,000 held-out cases, 6,863 pass. The following counts agree on both architectures. The same row can have gains and losses. The mean extra calls are per grid case.

| Rule | Grid gains | Grid losses | Mean extra FCN | Held-out gains | Held-out losses |
|---|---:|---:|---:|---:|---:|
| Reuse the first smaller gradient pair | 12,581 | 24 | 0 | 1,064 | 121 |
| Also require a 2% curvature change | 8,861 | 0 | 0 | 688 | 38 |
| Probe at a tenth of the step | 13,348 | 15 | 2.692 | 1,137 | 155 |
| Choose a smaller step by target rise | 25,566 | 42 | 2.692 | 2,078 | 423 |
| Central mixed differences | 15,452 | 214 | 7.465 | 2,677 | 23 |
| Regroup mixed subtractions | 12 | 0 | 0 | 2 | 2 |
| Average opposite corners | 3,399 | 102 | 1.165 | 485 | 13 |
| Follow disagreement with all four corners | 6,464 | 142 | 2.016 | 1,161 | 12 |

[The variant generator](make.py) retains the matching positive axis sample whenever it changes a diagonal probe. The extra pair variants reserve room for mixed differences in a dense matrix. That does not fix existing overruns. On the mixed polynomial the original algorithm uses 19 calls even with an explicit limit of 14–18. Reuse adds no calls. The target-rise rule uses 19 calls with a budget of 19–20, 21 at 21–22, and 23 with room for both axes.

Two counterexamples explain the hold.

- At zero with unit steps, `10⁷ + x² + y² + 1.99998xy` gives exact C₀₀ ≈ 50,000.25. The reference gives 49,996.34 in 19 calls. The target-rise rule gives status 2 and 250.25 in 23 calls. Smaller steps can amplify rounding in a nearly singular direction.
- Round `x² + y² + 0.6xy` to 10⁻⁷ increments and use steps of 1,000 with default precision. The reference gives C₀₀ ≈ 1.09890. Reusing the smaller pairs gives 1.58946 in the same 19 calls, even with the curvature-change check. Declaring the function precision corrects this particular case.

## Replay

From the repository root, first [prepare the reference standalone build](../../root/validation-1231/README.md). Python needs NumPy. Set `PYTHON` to the interpreter and `CXX` if required. The optional follow-up compiles the three named scalar variants into separate static libraries in the scratch directory. All experiments use serial callbacks.

```sh
scratch="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/minuit2-validation"
p=patches/audit-2026-12-31/hesse-pairs
python3 -B "$p/examples.py"  # requires iminuit
FOLLOWUP=1 bash "$p/replay.sh" "$scratch"
cd "$scratch/hesse-pairs"
cat witness.tsv summary.tsv held-summary.tsv scalar-results.txt followups.txt
./scalar/base 22696
./base one 2 3 1 0.3 1e7 0 0 1 0 1 0 0 0 0 1
```

The last two commands print the scalar quartic and the mixed polynomial with their measured coordinates. The generated grid summaries include disjoint error and call-count checks as well as overlapping model subsets. Do not sum those subsets.
