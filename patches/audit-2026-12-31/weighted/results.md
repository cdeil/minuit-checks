# FUMILI2 weighted unbinned likelihood at 5a24534344

For a unit-width Gaussian with observations 0 and 2, weights 25 and 1, and starting mean 1, the weighted objective derivative is 24. Baseline FUMILI2 uses a derivative of zero, declares the start valid, and stops 22.15385 `Up` above the exact minimum at 2/26. The repaired fit reaches 0.07685547 with a gap of 1.19e−7 `Up`. Using literal event replication gives the same fitted mean and call count at the reported precision. [Two-event Gaussian and exponential replay](../solvers/weighted-likelihood.cxx)

For log-PDF score `s_i` and effective event weight `w_i`, the negative log-likelihood gradient is `−Σ w_i s_i`. The FUMILI score-product approximation to curvature is `Σ w_i s_i s_iᵀ`. Each replica of an event adds one copy of its score and its score product. Taking the outer product of weighted scores would introduce `w_i²` in the curvature. At mean 1 the two-event example requires gradient 24 and approximate curvature 26. The squared-weight objective requires 624 and 626 respectively. Through `ROOT::Fit::Fitter`, the fitted covariance after the weight correction agrees with the Gaussian value `626/26²`.

## Patch set

1. [Skip zero-weight rows in the scalar likelihood](mathcore-zero-weight-events.patch). It skips the model callback for these rows, including when selecting an event for the IMT warm-up call. With an earlier adapter-only revision, the scalar objective could still become `NaN` from a zero-weight row while the corrected score skipped it. At the exact weighted Gaussian mean this produced a false-valid result. The revised Fitter regression uses a zero-weight event whose PDF returns `NaN`.
2. [Require a finite objective at a valid FUMILI result](fumili-finite-objective.patch). Direct FUMILI probes with finite, stationary derivatives and a `NaN` or infinite objective originally reported a valid minimum. The change retains the terminal point, objective and call count and reports failure. A two-event weighted Gaussian with weights of order 1e308 also returns failure when the weighted objective overflows.
3. [Apply effective event weights in FUMILI2](fumili-weighted-unbinned.patch). The adapter uses live weights in both sums, including the transition to squared weights during Fitter covariance correction. Mode zero ignores supplied weights, mode two squares them, and other positive modes use them directly, following the scalar MathCore objective. The patch keeps the existing per-event score convention and changes no virtual APIs or object layouts.

FUMILI2 accepts finite, nonnegative effective weights with at least one positive event. A signed mode-one sample can have positive true curvature and negative FUMILI curvature. A unit Gaussian with observations 0 and 1 and weights 2 and −1 has its exact minimum at −1, with true curvature 1 and score-product curvature −2. Squaring these original weights gives a supported mode-two objective.

Extended unbinned likelihoods require a derivative of the integrated intensity. A Gaussian intensity proportional to `exp(-x*x/2 + tilt*x)` at events −1 and 1 has cancelling event scores at every tilt, while the integral varies with the tilt. Baseline FUMILI2 declares the start at tilt 1 valid. The adapter now rejects extended unbinned likelihoods and vectorized unbinned likelihoods, whose pointwise MathCore evaluation is unavailable. The ordinary `Minuit2Minimizer` route reports a failed fit before calling the objective for these inputs. The extended-fit regression and a Linux SIMD probe observed zero objective calls.

## Comparisons

The deterministic [sweep](sweep.cxx) used a Gaussian mean, a positive exponential rate, and a correlated Gaussian with two fitted means. It varied starts, weight profiles, fractional and integer weights, zero weights, squared signed weights, and strategies zero to two. The [comparison script](compare.py) also checks the score vector and the packed score-product curvature against their closed forms.

| Measure | macOS arm64 | Linux x86-64 |
|---|---:|---:|
| Weighted fits valid within 1e−5 `Up` before and after | 1 → 1,296 | 1 → 1,296 |
| Previously good weighted fits lost | 0 | 0 |
| Largest repaired weighted gap in `Up` | 9.569e−7 | 9.572e−7 |
| Exactly identical mode-zero and replication controls | 1,512/1,512 | 1,512/1,512 |
| Patched weighted fits matching their paired replications in validity and calls | 648/648 | 648/648 |
| Largest absolute weighted-versus-replicated coordinate difference | 2.12e−5 | 2.01e−5 |
| Largest normalized score error after repair | 2.11e−7 | 2.10e−7 |
| Largest normalized approximate curvature error after repair | 1.79e−6 | 1.79e−6 |

RelWithDebInfo overlays used Apple clang 21 and GCC 16.2. The Minuit2 test file passed 35/35 on each host. Building that same file against the reference libraries made the five new tests fail. The new MathCore fitter test also failed against the reference library and passed with the changes. All 37 native Minuit2 and Fitter tests passed with the changed sources and tests compiled with assertions, AddressSanitizer and UndefinedBehaviorSanitizer on macOS. macOS standalone Debug with assertions and AddressSanitizer passed 31 unit tests and all 14 CTests. The nested CMake example used the same sanitizer link flags as the standalone library. Full RooFit and ROOT CTest validation uses the integrated build. The IMT warm-up branch was checked by inspection because the two native builds had IMT disabled.

## Adjacent MathCore behavior

Below `2*DBL_MIN`, `EvalLog` uses a linear continuation. On a piecewise-constant normalized density, the [edge replay](edges.cxx) measures a finite-difference objective derivative of −0.898847 but an adapter score of −2 after the weighted repair. The optional [protected-log score patch](mathcore-protected-log-score.patch) makes them agree and adds a failing-before regression. Apply it after the zero-weight patch for the test fixture dependencies.

The full `LogLikelihoodFCN::Gradient` path still omits non-unit weights, as shown by the analytic Gaussian in the two-event replay. The legacy `TFumili` derivative path is separate from FUMILI2. The scalar extended squared-weight objective still evaluates to `NaN` on the edge replay because its weight sums are accumulated only in the nonextended branch.

## Optional FUMILI curvature guard

A Gaussian of width 1e−4 with points at ±1e−4 and weights of 1e301 has a finite NLL at mean zero. The score-product matrix overflows and the fitted covariance is reported as zero, although the Gaussian variance is 5e−310. The optional [finite curvature patch](fumili-finite-curvature.patch) catches the overflow before inversion and checks the covariance returned after FUMILI’s HESSE pass. All three strategies then report failure for this sample. Its standalone regression fails before the guard and passes with it. All 2,808 Linux sweep records match exactly with and without the guard. Linux native Minuit2 passes 36 tests and macOS standalone Debug with AddressSanitizer passes 32 unit tests and 14 CTests. Apply the guard after the finite-objective patch.

## Replay

Apply the first three patches in the order listed and build ROOT with tests. Use the appropriate `root-config` from each build when compiling and running the sweep.

```bash
mkdir -p "$OUTPUT/pcm"
export CLING_MODULES_CACHE_PATH="$OUTPUT/pcm"
for revision in before after; do
   case "$revision" in
      before) root_config="$BASE_BUILD/bin/root-config" ;;
      after) root_config="$PATCHED_BUILD/bin/root-config" ;;
   esac
   c++ $("$root_config" --cflags) sweep.cxx $("$root_config" --libs) -lMinuit2 \
       -o "$OUTPUT/sweep-$revision"
   "$OUTPUT/sweep-$revision" > "$OUTPUT/sweep-$revision.csv"
done
python3 compare.py "$OUTPUT/sweep-before.csv" "$OUTPUT/sweep-after.csv"
ctest --test-dir "$PATCHED_BUILD" --output-on-failure \
   -R 'gtest-math-(minuit2-testMinuit2|mathcore-testFitter)$'
```
