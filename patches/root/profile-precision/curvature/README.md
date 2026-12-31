# How far can a check of the conditional curvature take MINOS?

**Keep this as an experiment.** On 6,000 Gaussian, exponential and Poisson datasets the retry restores more complete intervals and contours than the pre-regression build on each machine. It costs over three times the current call count. Two parameters suffice to make it certify an interval half as wide as the exact one. A [strictly convex example](../smooth/README.md) shows that the checks can also reject a good answer.

[Patch for study](quartic.patch) · [Two-parameter fit](two-wells.cxx) · [Unseen wells](holdout.py) · [Paired likelihood analysis](compare.py) · [Earlier designs](../README.md)

## A short counterexample

For `u = y − (x + x²)/(4(1 + x²))`, take

`F(x,y) = 4096 + x² + 1024 (u² − 1)² + (1/4 − 13x²/16) (1/2 + u/(1 + u²))`.

The weight in the last term is between zero and one. At `u = −1` it is zero, at `u = +1` it is one, and at both points the penalty vanishes. Thus the exact profile above the global minimum is `min(x², 1/4 + 3x²/16)`. The branches exchange order at `x² = 4/13`. For `Up = 1` the two endpoints are **−2 and +2**. The first branch alone gives ±1. The derivatives and the curvature in its neighbourhood contain little information about the depth of the other well.

Use strategy 2, starting point `(0.01, −1)` and errors `(0.125, 0.125)`. These are absolute endpoints. The objective counts its own calls. Both platforms agree to the digits shown.

| Arithmetic and code | Lower | Upper | MIGRAD calls | MINOS calls |
|---|---:|---:|---:|---:|
| float32, ROOT `5a24534344` | invalid | invalid | 52 | 41 |
| float32, retry | −1.000045 | 0.999968 | 52 | 438 macOS, 443 Linux |
| double, either | −1.000004 | 2.000025 | 59 | 167 |

The missing lower branch in double precision is why a comparison with another local fit needs an independent reference. The upper endpoint also fails the requested comparison with double. Both valid retry endpoints have the wrong global profile level.

[A second experiment](../hidden/README.md) makes the ambiguity exact. Two objectives produce the same ordered calls, coordinates and returned values, with different exact upper endpoints of 1.141598 and 1.490511. Neither another local stopping rule nor more accurate arithmetic on just those samples can distinguish the objectives.

## What was tried

The [earlier guarded retry](../experiments/guarded.patch) reduces the derivative sampling range when a conditional minimum fails the EDM test with a coarse declared precision. Here the original fit still runs first. An accurate parent covariance, adequate remaining budget and estimated resolution better than `0.001 Up` are required. The user precision stays in the state. The retry changes the inner tolerance to `max(tol, min(0.25, 200 ε (|Fmin|/Up + 1)))`. This relaxes the inner EDM goal when the offset is large. It also checks for nonfinite parameter errors and uses a supplied gradient consistently when numerical diagonal second derivatives are needed. The latter matters in a [two-bin example](../convex/README.md).

The retry checks the endpoint profile and its neighbours. It probes nuisance directions along scaled covariance columns, their pairwise sums and differences, and individual axes. It accounts for the difference between the error definition at the parent fit and the requested confidence level. It shortens probes near bounds. Resolvable rises must agree with the quadratic prediction within a factor of four, with a tighter ratio check between samples. These cutoffs were explored on the development cases.

Four samples at signed distances of one and two steps allow an estimate of the cubic term. If the inferred barrier is close enough, additional samples and sometimes another conditional minimization look for a lower solution. For a contour the trial checks the actual proposed coordinates, including interpolated points. Multiple local tests can agree even if the global profile is much lower. Probe cost grows at least quadratically with the number of nuisance parameters. The large patch and its cutoffs are evidence of the difficulty of this approach.

## Likelihood results

The [model definitions](../likelihoods.py) and [full traces](../traces.py) use 2,000 datasets of each kind with float32 costs and `precision = 1e-7`. A valid parent is required. Each interval needs both valid sides. A full contour needs eight vertices and closure. FCN counts here include the unsuccessful parent attempts, MINOS and contour work and exclude scoring and the double reference. Each platform has 18,000 possible intervals before parent failures. The Apple arm64 run has 5,998 valid parents on master and the trial, with 17,992 eligible intervals. The Linux x86-64 run has 5,999 and 17,996.

| Platform | Code | Intervals | Valid sides | Full contours | FCN calls |
|---|---|---:|---:|---:|---:|
| macOS | ROOT `5a24534344` | 9,905 | 21,480 | 2,072 | 2,248,213 |
| macOS | Before #24774 | 17,637 | 35,625 | 5,640 | 4,430,676 |
| macOS | iminuit 2.34.0 wheel | 17,636 | 35,624 | 5,636 | 4,429,968 |
| macOS | Retry | 17,956 | 35,942 | 5,983 | 7,189,886 |
| Linux | ROOT `5a24534344` | 9,915 | 21,457 | 2,073 | 2,246,497 |
| Linux | Before #24774 | 17,585 | 35,576 | 5,615 | 4,437,049 |
| Linux | iminuit 2.34.0 wheel | 17,585 | 35,576 | 5,615 | 4,437,055 |
| Linux | Retry | 17,951 | 35,943 | 5,983 | 7,190,522 |

For the first 100 seeds of each model the trial gives 200, 300 and 392 valid intervals on macOS and 200, 300 and 399 on Linux. Corresponding contour counts are 100, 100, 99 and 100, 100, 100. The larger sample includes these seeds.

- Against master every parent, previously valid side and previously complete contour is unchanged. Each double-precision trace is identical to master, including the number of calls. On float inputs the trial gains 14,462 sides on macOS and 14,486 on Linux. Compared with the wheel, it misses 42 and 48 individual sides respectively. A higher total can hide a regression.
- Check every accepted side, including those in incomplete intervals. For each of the new ones, the absolute endpoint differs from the matched double result by at most 0.18% of the double half-width. The independently profiled level is within 0.35% of the target. Brackets extending 3% of the double half-width to either side straddle the target. In the shared macOS results both endpoints for Poisson `sig` at seed 243 miss the level by roughly 3.83%. Their positions still pass the 3% test.
- For complete contours the largest relative level deviations of the trial are 0.81% and 1.09% on macOS and Linux. The pre-change and wheel builds reach 17.76% and 49.44%, with 33 and 35 vertices beyond 3% respectively.
- On the independent [252,000 fit grid](../../validation-1231/README.md), 2,663 and 2,660 records change. Outer fits and HESSE stay unchanged. There are 1,584 and 1,617 new MINOS sides and 1,281 and 1,265 new complete contours. Newly recovered sides miss the target by at most 0.35% of `Up` and the 10,248 and 10,120 new vertices by at most 0.82%. No previously valid side or complete contour moved or disappeared.

## Checking for a different nuisance minimum

The [development sample](../wells.sh) gave no wrong new endpoints. Freezing the patch and changing only the random seeds already refutes that result as a general guarantee. Each table entry gives **wrong new sides / all new sides**. A side is wrong if its absolute position differs by more than 3% of the exact displacement. The objective is constructed so that its true profile is known even if the conditional minimizer stays in one well.

| Family | Parent fits per platform | macOS | Linux |
|---|---:|---:|---:|
| Development wells | 210,000 | 0 / 104 | 0 / 105 |
| Fresh seeds, same distribution | 200,000 | 2 / 99 | 2 / 102 |
| Taller barriers, about 40 to 3,981 | 200,000 | 30,001 / 30,005 | 30,008 / 30,012 |
| Leading cubic term of the penalty cancelled | 200,000 | 9,385 / 9,410 | 9,378 / 9,403 |

The development runs even include 59 newly correct sides on each platform where double precision disagrees. In the tall-barrier sample on each platform eight newly wrong sides have a correct double result. None of these trials changes an existing valid side or the parent solution. These families were designed to be difficult. The table cannot estimate their frequency in ordinary data.

## Replay

From the repository root, use the [standalone build instructions](../../validation-1231/README.md) through `check.sh base`. The C++ probes and the Python binding use separate builds of the same patch. Use a fresh output directory for the binding.

```sh
q=$PWD/patches/root/profile-precision
v=$PWD/patches/root/validation-1231
data=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}
build=$data/tasks/minuit2-validation
out=$data/tasks/profile-quartic-binding
(
    set -eu
    cd "$build"
    cp "$q/curvature/quartic.patch" patches/profile-quartic.patch
    bash "$v/check.sh" profile-quartic
    for name in base profile-quartic; do
        bash "$v/probe.sh" "$name" "$q/curvature/two-wells.cxx" "$PWD/$name-small"
        "./$name-small"
    done
    bash "$q/wells.sh" profile-quartic
    python3 -B "$q/curvature/holdout.py" profile-quartic
    python3 -B "$v/precise.py" profile-quartic
)
bash "$q/build.sh" "$HOME/code/oss/root" "$HOME/code/oss/iminuit" "$out" base quartic pre release642
(cd "$build" && "$out/env/bin/python" -B "$v/profile_levels.py" --all profile-quartic)
bash "$q/replay.sh" "$out" base quartic pre release642
for precision in float double; do
    "$out/env/bin/python" -B "$q/traces.py" "$out" quartic pre release642 --precision "$precision"
done
"$out/env/bin/python" -B "$q/curvature/compare.py" "$out" quartic pre release642 --levels
```

The binding uses iminuit `27c13b6c` for source builds and the separate release wheel for `release642`. Before #24774 is ROOT `aeb9e49268`. On both architectures the C++ experiment passes 31 standalone unit tests and 14 CTests, with the baseline Linux leak handled as in the build instructions. The numerical rejection is decisive. No integrated RooFit qualification was attempted for this experiment.

For actionable changes in a likelihood, try [stable objective calculations](../stable/README.md). For multiple plausible nuisance solutions, check independent starts along the profile and inspect the lower envelope before interpreting the interval.
