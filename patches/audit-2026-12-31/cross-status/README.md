# MINOS crossing outcomes and per-side call counts

[The patch](cross-status.patch) is based on ROOT `5a24534344ecfc010308504c07caa97495aa58d6`. It exposes the result of `MnFunctionCross` through `MnCross::GetStatus()`. `MinosError` forwards the two crossing statuses and their existing FCN counters through `LowerStatus()`, `UpperStatus()`, `LowerNFcn()` and `UpperNFcn()`.

| Outcome | Search exit |
|---|---|
| `Converged` | Finds a crossing within tolerance. |
| `ParameterLimit` | Returns a limit as the endpoint. The existing validity flag is true. |
| `CallLimit` | An inner minimization reports the FCN call limit. |
| `NewMinimum` | Finds a lower minimum. |
| `MinimizationFailed` | An inner minimization returns an invalid minimum after the call-limit and new-minimum checks. There are five such exits. |
| `NoBracket` | All three sampled points are at or above the target and the latest point is farther from the target than an earlier one. |
| `InterpolationFailed` | The fitted parabola has a discriminant below the machine-precision threshold. |
| `IterationLimit` | The crossing search hits its iteration cap. There are three such exits. |
| `NotAvailable` | A result was constructed without a supplied outcome. |

Each exit uses the same state, crossing value and FCN counter as the original exit. The status encodes the four previously stored validity and reason flags. This changes the private representation of `MnCross`, so compile consumers and the library against the same headers.

## Results

Apple Clang 21.0.0 on macOS arm64, ROOT's pinned GoogleTest 1.17.0, and two build jobs.

| Configuration | Release unit tests | Debug unit tests with assertions and AddressSanitizer | Release CTests |
|---|---:|---:|---:|
| Baseline | 30/30 | 30/30 | 14/14 |
| Cross status | 31/31 | 31/31 | 14/14 |
| Cross status with contour status and nuisance-only covariance guard | 33/33 | 33/33 | 14/14 |
| Cross status with guarded-retry experiment after merge | 32/32 | 32/32 | 14/14 |

The patched test file failed to compile against the baseline headers because `GetStatus()`, `LowerStatus()`, `UpperStatus()` and the per-side counters are absent. Restoring the original generic result at the three iteration-limit exits then compiled and failed only `Minuit2.MinosCrossingStatus` at runtime. The test exercises the real upper-side failure, the converged lower side, independent callback counts, and copying and assigning both result types. The existing exact-limit test checks the status and zero count for a side that starts at its limit.

[The standalone probe](probe.cxx) checks the generic crossing failures independently with a sampled profile above the target, a bracket with small discriminant, an invalid nuisance fit and a flat-tailed profile. It also checks the pre-existing lower-minimum, call-limit and success outcomes. The baseline and patched probe print identical legacy results. In the flat-tailed case MINOS reports five lower and 155 upper evaluations. The invalid nuisance fit reports five evaluations against 20 observed on both builds, which illustrates that the new counters are the original reported counts.

The five-stage lossless replay covered 252,000 fit runs with 249,614 valid reference minima. All recorded MIGRAD, MINOS, contour and HESSE results matched, including legacy flags, coordinates, MINOS endpoint states and reported and observed FCN counts. The output was `cross-status {}`.

The contour-status patch and both covariance-guard variants accept the diff directly. With either guard a covariance rejection uses the existing constructor that has no supplied outcome. The guarded-retry experiment touches the success constructor, callable assignment and fields of `MnCross`. The tested combination keeps the status and the experiment's `IsRefined()` flag and labels its additional verification exits `VerificationFailed`. Full ROOT with RooFit and Linux x86-64 validation are tracked separately.

## Reproduce

Run from the notes checkout with `ROOT_CHECKOUT` pointing to the ROOT Git checkout. The scratch directory must be fresh. See the [standalone runner notes](../../root/validation-1231/README.md) for build dependencies and the optional local GoogleTest archive.

```sh
scripts=$PWD/patches/root/validation-1231
topic=$PWD/patches/audit-2026-12-31/cross-status
scratch=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/cross-status
bash "$scripts/prepare.sh" "${ROOT_CHECKOUT:?set ROOT_CHECKOUT}" "$scratch"
cp "$topic/cross-status.patch" "$scratch/patches/"
cd "$scratch"
JOBS=2 bash "$scripts/check.sh" base
JOBS=2 bash "$scripts/check.sh" cross-status

bash "$scripts/probe.sh" base "$topic/probe.cxx" probe-base
bash "$scripts/probe.sh" cross-status "$topic/probe.cxx" probe-cross -DCHECK_CROSS_STATUS
./probe-base > probe-base.log
./probe-cross > probe-cross.log
diff -u probe-base.log probe-cross.log

PYTHONDONTWRITEBYTECODE=1 python3 "$scripts/precise.py" cross-status --fits 12000 --jobs 2
```

To reproduce the runtime regression with the new API available, build the test with the original return at all iteration caps. This run exits at the Release unit test failure, recorded in `logs/untagged/Release.test`.

```sh
sed 's/return MnCross(fState, nfcn, Status::IterationLimit);/return MnCross(fState, nfcn);/' \
  patches/cross-status.patch > patches/untagged.patch
JOBS=2 bash "$scripts/check.sh" untagged
```

## Profile FCN count follow-up

The separate `nan-edm-calls` patch makes the invalid nuisance fit in the standalone probe report all 20 callbacks, compared with five on the original baseline. The other fields in that row match. The unbracketed and interpolation-failure rows each report three calls, and the crossing-iteration failure reports 155 calls, all matching their callback counts before and after the patch.

A second replay with the [independent correlated profile grid](../../root/profile-precision/independent/correlated-grid.cxx) used single- and double-precision objectives at explicit budgets of 16 and 32 and at the default budget. Across 43,200 model/configuration pairs, 33,243 reached MINOS and 11,931 had at least one invalid side. The original build undercounted calls on 16 of those failed intervals. Ten missed 23 callbacks each, and six missed 38 each. The `nan-edm-calls` build counted every MINOS callback in the grid, with all other recorded MINOS fields matching. The grid also runs contours at default budgets, where 12 additional counting discrepancies were resolved by `nan-edm-calls`.

To replay this count check, build `base` and `nan-edm-calls` with the standalone runner in the scratch directory. From there, run the following with the same `scripts` and `topic` variables used above.

```sh
grid="$topic/../../root/profile-precision/independent/correlated-grid.cxx"
for variant in base nan-edm-calls; do
    bash "$scripts/probe.sh" "$variant" "$grid" "count-$variant"
    for mode in 0 1; do
        for budget in 0 16 32; do
            "./count-$variant" "$mode" 7200 -1 "$budget" > "count-$variant-$mode-$budget.tsv"
        done
    done
done
```

Compare the `count_minos` (reported) and `calls_minos` (observed) columns.
