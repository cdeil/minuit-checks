# Keep Rust MINOS trials within the physical range

[PR #59](https://github.com/machine-made/minuit2-rs/pull/59) includes the [bracket fix](https://github.com/machine-made/minuit2-rs/pull/59/commits/6d79f76c2e96530a58908b72f9d82cd1e83cb162). The replay applies [bracket.patch](bracket.patch) to its parent fc394c6. The separate [bounded.patch](bounded.patch) is an alternative for [minuit2-rs 0.7.1](https://github.com/machine-made/minuit2-rs/tree/bf6f3680fa36c62ff5e6a6198c731d9e69324828).

## Follow-up to #59

[PR #59 at fc394c6](https://github.com/machine-made/minuit2-rs/commit/fc394c618d2e201dad4547264b4224572d74e340) keeps all 1,296 analytic profiles in bounds. Twelve intervals still come back invalid. They all have the same shape, tested at six scales and two nuisance slopes.

For **[2(exp(−x/2) − 1)]² + y²** on [−2, 0.25], the lower crossing is **−2 log(1.5) ≈ −0.81093**. The first two trials at −1.8435 and −0.92175 both have cost above 1. The minimum at zero already gives us a point below 1. Search between it and the second trial. The [small patch and test](bracket.patch) reuse the existing search for steep unbounded profiles and the PR's limit checks.

| macOS arm64 | Interior correct | Clipped correct | Outside | Calls |
|---|---:|---:|---:|---:|
| #59 at fc394c6 | 384/384 | 900/912 | 0 | 85,392 |
| #59 at 6d79f76 | 384/384 | 912/912 | 0 | 84,384 |

No previous pass was lost. Twelve previously passing intervals shifted by about 0.00032 in rescaled units, within the 0.01 criterion. Linux x86-64 also passed all 1,296 cases with the patch. The new regression failed before the change. On macOS, 351 tests passed with all features and 345 without default features, with one ignored in each run. All 15 ROOT 6.42.00 comparisons passed and the raw Rust results were byte-identical across the change. The separate [exact snapshot discrepancy](../baseline/) remains. The photon comparison below covers the 0.7.1 proposal.

```sh
rs="$HOME/code/oss/minuit2-rs"
git -C "$rs" fetch origin refs/pull/59/head
patches/minuit2-rs/minos/run.sh "$rs" --pr59
```

## Alternative for 0.7.1

### Small example

Minimize **[2(exp(x/2) − 1)]² + (y − 1.5x)²** on −0.25 ≤ x ≤ 2. At every x the best y is 1.5x. The minimum is zero. At x = −0.25 the profiled cost is only 0.055. We hit the bound before the left crossing. The right crossing is 2 log(1.5).

| MINOS | Low | High | Marked valid | Calls outside limits |
|---|---:|---:|---|---:|
| Expected | −0.25 | 0.81093 | Yes, lower side clipped | 0 |
| Rust 0.7.1, macOS | −2.27981 | 0.81093 | Yes, neither side clipped | 16 |
| Proposal | −0.25 | 0.81082 | Yes, lower side clipped | 0 |

[The initial midpoint](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/minos/mod.rs#L265-L308) moves just inside the bound. The original error still sets the direction and the [reported distance](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/minos/minos_error.rs#L52-L76). Both [the second trial and the linear prediction](https://github.com/machine-made/minuit2-rs/blob/bf6f3680fa36c62ff5e6a6198c731d9e69324828/src/minos/function_cross.rs#L120-L247) can run beyond the physical limit. A user cost might be undefined there. Changing units alone cannot repair this example.

### What changes

1. **Bounded parameters only.** Start at the minimum and try one step, stopping at the bound. If the level is still too low, double the distance until reaching the level or a physical limit. Honor the remaining call budget at each refit.
2. **Verify the cost.** Between two trials on opposite sides of the target, interpolate in √Δcost. This is linear along each side of a parabola. Bisect when the prediction lies within the outer 5% of the bracket. Require an evaluated point within the existing 1% cost tolerance.
3. **Report clipping.** Keep the fitted state, return the actual distance to the bound and set the limit flag. An outward scan from the exact bound takes zero calls. A clipped side counts as valid, as in [ROOT C++](https://github.com/root-project/root/blob/13fa4754e611b6dafe036acd253b5e841ea5b4d2/math/minuit2/inc/Minuit2/MnCross.h#L49-L58). This changes the meaning for callers who currently expect failure. They should inspect the limit flag.
4. **Protect contours.** A clipped endpoint may sit below the requested level. Keep the existing empty-contour outcome for incomplete crossings. Constructing the boundary of a clipped two-dimensional region needs a separate design.

The method assumes a locally increasing profile as we move away from the fitted point. A large step can skip a narrow crossing on a nonmonotone profile. New-minimum, failed-fit and call-limit states remain separate. The call budget is checked between MIGRAD runs. A single refit can still exceed it.

### Results

[The Rust grid](profile.rs) matches the [ROOT grid](../../root/minos/units.py). We start at a known minimum and count actual calls after MIGRAD. A pass requires valid status and both endpoints within 0.01 in physical units after rescaling. “Outside” counts fits with at least one out-of-range evaluation.

| Analytic profiles | Cases | Correct before → after | Outside | MINOS calls on macOS |
|---|---:|---:|---:|---:|
| Both crossings inside | 384 | 384 → 384 | 0 → 0 | 33,984 → 32,544 |
| At least one clipped | 912 | 0 → 912 | 882 → 0 | 162,364 → 46,368 |

Of the 912 original clipped cases, 908 were marked invalid. Four were marked valid with wrong endpoints. All 1,296 new intervals also have the expected limit flags. Linux x86-64 gives the same pass and outside counts. The clipped group used 162,229 → 46,368 calls there.

[The Rust photon test](photons.rs) reads only the inputs and independently calculated reference endpoints from the [on/off experiment](../../root/minos/#a-source-with-uncertain-background). It runs Rust MIGRAD and MINOS directly and implements the three linear scale choices in Rust. It skips MINOS when MIGRAD misses. This test does not call Gammapy at runtime.

| Scale | Fits | Good minima | Correct intervals before → after | Outside before → after |
|---|---:|---:|---:|---:|
| 1 | 810 | 786 | 342 → 786 | 432 → 0 |
| Power of ten | 810 | 798 | 351 → 798 | 447 → 0 |
| Initial step | 810 | 810 | 360 → 810 | 450 → 0 |

Both platforms gave the same counts. No previously good interval was lost. All 36 missed minima remain. Scaling by the step helped on this grid with synthetic data. This does not establish a safe default for every model.

### Reproduce

From minuit-checks, use a clone with commit bf6f368. The first script runs the analytic cases and focused tests. The last two scripts optionally generate and reuse the photon grid.

```sh
rs="$HOME/code/oss/minuit2-rs"
patches/minuit2-rs/minos/run.sh "$rs"
checks/parity/run.sh patches/minuit2-rs/minos/bounded.patch
rows="${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/onoff"
patches/root/minos/run.sh "$rows"
patches/minuit2-rs/minos/run.sh "$rs" "$rows/base.rows"
```

With Rust 1.100.1, the macOS arm64 all-feature suite passed 344 tests. The no-default-feature suite passed 338 on each platform. One optional multistart test was ignored in each run. Formatting, all-target all-feature Clippy and rustdoc with warnings denied passed on macOS. The original and patched Rust runners produced byte-identical raw results for the 15 existing workloads against ROOT 6.42.00. The patched runner also passed all 15 against ROOT 6.40.02. Those workloads leave the problem above uncovered. The separate [exact snapshot issue](../baseline/) remains independent.
