# Minuit2 messages and caller visibility

ROOT baseline `5a24534344ecfc010308504c07caa97495aa58d6`. The current inventory has 117 direct `MnPrint` sites, 77 warnings and 40 errors. It reconciles all but one of the 118 older rows by file, severity and message. The two sweeps emitted 27,799 warning or error records. All matched inventory entries, and 36 sites have an observed or shared count. [Inventory](sites.tsv) · [Site review](sites.md)

## Decisions

- Fix contour logging scope. `Minuit2Minimizer::Contour` restores the ambient ROOT and Minuit2 print levels before it calls the contour algorithm. With a clipped contour and requested level −1, ambient level 1 produced four inner warnings. With requested level 2, ambient level 0 hid those four warnings. The patch restores the levels after the operation, including when a callback throws. Both calls still return false, leave the requested count at 16, and restore the caller's ambient level. [Patch](contour-print-level.patch)
- Separate the HESSE gradient dump from the line-search decision. Moving the unconditional vectors to Debug is a focused logging change. Keep those vectors accessible, and consider a separate validated mismatch check. On a deliberately bad gradient, the warning was the only level-1 diagnostic on a fit marked valid despite a known objective excess of 74.6352. This was an unconditional dump and supplied no pass/fail criterion. Correct analytical gradients in the sweep also produced a vector difference on rounded objectives. [HESSE-only patch](hesse-gradient-debug.patch)
- Hold the line-search downgrade. It substantially reduces noise during successful profiles, but the only warning on nine valid sweep minima above the audit threshold of 0.002 would disappear. A numerical-gradient flat-tailed example has EDM `5.70e-8` with objective excess 809.899. A different curved-basin example uses the correct analytical gradient and has EDM `1.11e-4` with excess 0.006469. An incomplete contour goes from two nuisance warnings to silence at level 1 and still returns eight of twelve requested points. Preserve the condition in a result field and expose it in the wrappers before considering quieter default logging. The line-search-only diff is retained as a tested comparison, with the dependent diagnostic expectations adjusted. [Line-search-only patch](migrad-line-search-debug.patch)

Each patch's regression test failed at runtime with the baseline library and passed with the corresponding changed implementation. Each separately linked executable passed 31/31 standalone Release tests on macOS arm64 with Apple Clang. A prior full ROOT replay of the combined severity change also showed that `TFractionFitter.FitExample` expected the line-search warning explicitly; its numerical fit summary matched. With that expectation updated, the test passed. The two isolated severity patches and contour-scope patch need their own integrated and Linux checks.

## Two attempts to refute the severity change

Round 1 varied scale, offset, starting point, curvature correlation, strategy, hard limits, callback budget and analytical versus numerical gradients over 5,832 MIGRAD fits. It included smooth bowls, curved valleys and float32-rounded objective values. Round 2 ran 3,456 MIGRAD fits with larger offsets, flat directions, one- and two-sided limits, small or zero supplied gradients, trial-point NaNs and deliberate mismatches. The loss is evaluated without the artificial offset and compared with the known attainable minimum. The grid targets branch behavior. Application incidence is outside this measurement.

At both print levels 1 and 3, the base, each edit alone, and both edits together produced identical result rows, including coordinates, errors, covariance, relevant flags, reported and observed callback counts, and hashes of callback coordinates. The replay links each changed object over the same base archive. At level 1 each edit removed only its own records, and at level 3 each record reappeared with severity Debug. The targeted third run repeats representative good and misleadingly valid fits and the incomplete contour in a short standalone replay.

The following table counts operations with at least one error or warning at level 1, including diagnostics from calls made inside the operation. MIGRAD and HESSE validity, MINOS interval validity and requested contour point count define the outcome column.

| Operation | Outcome | Total | Baseline | HESSE only | Line search only | Both |
|---|---|---:|---:|---:|---:|---:|
| MIGRAD | Valid | 5,997 | 2,641 | 1,105 | 2,292 | 748 |
| MIGRAD | Invalid | 3,291 | 3,291 | 3,291 | 3,291 | 3,291 |
| HESSE | Valid | 4,932 | 1,315 | 218 | 1,315 | 218 |
| HESSE | Invalid | 1,065 | 1,065 | 1,065 | 1,065 | 1,065 |
| MINOS | Valid | 4,228 | 2,380 | 2,333 | 1,226 | 1,171 |
| MINOS | Invalid | 380 | 380 | 380 | 380 | 380 |
| Contour | Complete | 251 | 159 | 158 | 13 | 12 |
| Contour | Incomplete | 105 | 103 | 103 | 102 | 102 |

## Solver cross-check

A baseline replay at level −1 and level 1 left all output fields identical for 15,120 combined solver cases and 8,100 FUMILI cases. In the combined corpus, 3,632 attempts emitted the initial MIGRAD fallback message, the SIMPLEX budget warning and the final two-method failure message. In the targeted cusp case the first and second MIGRAD attempts failed but the combined minimizer returned a valid SIMPLEX minimum. Its two fallback warnings accompany a successful top-level result. FUMILI emitted 779 call-limit records, 696 invalid-pass records and 24 post-HESSE stagnation records. The targeted stationary FUMILI run also emitted the stagnation message and returned valid with a reported EDM of `1e10` and one reported call against nine observed. It exercises a separate solver issue. [Solver probes](../solvers/)

## Consumer observations

| Consumer | Observed |
|---|---|
| Minuit2 C++ | The sweep reads success, covariance flags, EDM and calls. These fields lack a line-search stop reason. For a direct correction of a diagonal matrix with entries −1 and 1, warnings accompany a returned diagonal of about 0.5 and 2.5. The returned error still reports accurate covariance and no positive-definite repair. |
| `Minuit2Minimizer` | A near-limit numerical MIGRAD reports true and status zero at print levels 0, 1 and 3. Two clipped MINOS runs each succeed with `MinosStatus()==16` while the aggregate status grows from 0 to 160 to 320. A partial contour returns false and keeps the requested count at 16. The scope change affects where inner warnings appear and leaves these results intact. |
| `RooMinimizer` | With a valid operation followed by a five-evaluation all-invalid operation at strategy 0, the second run, saved result and `lastMinuitFit()` all report status zero. The saved invalid-evaluation count is five and the status history has two entries. Reproduced at print levels −1 and 1. This is the existing operation-local invalid-evaluation issue. |
| iminuit | With one MIGRAD try, an exhausted budget gives an invalid `FMin` with its call-limit flag. A clipped MINOS interval reports valid and exposes both limit flags. The clipped contour returns five rows, including closure, for a request of 16 points. At print level 1 native messages reach Python stdout. At level 0 these cases produce no native output. Neither setting emitted a Python warning in the two tested 2.34.0 builds, one using the bundled Minuit2 and the other the ROOT baseline. |

The earlier Python warning prototype changes the sink and aggregates messages after an operation. The measured message reductions apply to the source events it would collect. Counts from the Python warning prototype require its own replay. Per-result outcomes are more stable than matching message text.

## Small follow-ups

1. Land the print-scope correction independently after integrated validation.
2. Keep the line-search decision accessible through the existing MIGRAD status experiment. The final-pass label describes the selected pass. Earlier retries and phases still need scoped call counts when a consumer wants a complete explanation. [MIGRAD status](../migrad-status/)
3. Expose incomplete-contour and MINOS reasons through the existing contour and crossing results before adding wrapper warnings. Clipped MINOS endpoints should remain available with their limit flags. [Crossing status](../cross-status/) · [Contour status](../diagnostics/contour-status.patch)
4. Use the evaluated start from the seed proposal, preserve the pre-evaluation transformation information where needed, and keep the displayed source of a covariance correction separate from its final quality. The existing `Dcovar()` is a relative covariance-update estimate. The diagonal shift needs its own numeric field. [Start and other observability probes](../diagnostics/)

## Replay

The [validation runner](../../root/validation-1231/README.md) prepares ROOT `5a24534344` and the standalone base archive. Set `ROOT_CHECKOUT` to the ROOT Git checkout. Run these commands from the notes checkout.

```sh
topic=$PWD/patches/audit-2026-12-31/messages
scripts=$PWD/patches/root/validation-1231
scratch=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/messages-replay
bash "$scripts/prepare.sh" "${ROOT_CHECKOUT:?set ROOT_CHECKOUT}" "$scratch"
(
    cd "$scratch"
    JOBS=2 bash "$scripts/check.sh" base
    for variant in contour-print-level hesse-gradient-debug migrad-line-search-debug; do
        cp "$topic/$variant.patch" patches/
        JOBS=2 bash "$scripts/check.sh" "$variant"
    done
    bash "$topic/run.sh" "$scratch/base" "$scratch/bin/base" "$scratch/messages"
    python3 -B "$topic/inventory.py" "$scratch/base" --logs "$scratch/messages" > "$scratch/current-sites.tsv"
    bash "$scripts/probe.sh" base "$topic/consumers.cxx" "$scratch/consumer-base"
    bash "$scripts/probe.sh" contour-print-level "$topic/consumers.cxx" "$scratch/consumer-contour"
    "$scratch/consumer-base"
    "$scratch/consumer-contour"
)
```

For the RooFit checks, use a full build of the same ROOT revision. Compile `consumers.cxx` with `-DCHECK_ROOFIT`, `root-config --cflags --libs`, `-lMinuit2`, `-lRooFitCore` and `-lRooFit`. For Python, run `python -B "$topic/iminuit-probe.py"` in the desired iminuit environment and compare the stdout and Python-warning rows.

To reproduce the additional solver captures, copy the existing solver probes to scratch with the setup level changed. Run `campaign.cxx` with `combined` and `fumili`, each with campaign arguments 0 and 1, and run `observations.cxx` once. Compare results with the unmodified probes.

```sh
cd "$scratch"
for probe in campaign observations; do
    original="$topic/../solvers/$probe.cxx"
    sed 's/MnPrint::SetGlobalLevel(-1);/MnPrint::SetGlobalLevel(1);/' "$original" > "$probe-messages.cxx"
    bash "$scripts/probe.sh" base "$original" "$probe-quiet"
    bash "$scripts/probe.sh" base "$probe-messages.cxx" "$probe-messages"
done
for solver in combined fumili; do
    for campaign in 0 1; do
        ./campaign-quiet "$solver" "$campaign" > "$solver-$campaign-quiet.csv"
        ./campaign-messages "$solver" "$campaign" > "$solver-$campaign.csv" 2> "$solver-$campaign.log"
        cmp "$solver-$campaign-quiet.csv" "$solver-$campaign.csv"
    done
done
./observations-messages
```
