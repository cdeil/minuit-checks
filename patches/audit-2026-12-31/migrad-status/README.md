# MIGRAD stopping and acceptance diagnostics

[Standalone patch](migrad-status.patch) against ROOT `5a24534344`.

For the quadratic `1e4 + x²`, starting at `x=0.025` with precision `1e-7` and the default strategy and tolerance, the maximum improvement in the line search is below the objective resolution. The pass provisionally accepts the corrected EDM of `0.0025` under its machine-accuracy rule. Internal HESSE finds a raw EDM of `0.000625`, also below the machine limit, and MIGRAD ends without another pass. The final result is valid because the raw EDM is within ten times the goal of `0.0002`. The two objective callbacks and the retained point `x=0.025` are unchanged by the patch.

`FunctionMinimum::GetMigradInfo()` records the separate decisions.

| Field | What it describes |
|---|---|
| `fLastPassStop` | Why the final variable-metric pass exited. The loop can stop at the corrected EDM goal, at a zero gradient, after a stagnant line search, or on its call budget. Early returns also identify a NaN EDM or an unresolved non-positive-definite matrix. If a budget check coincides with the regular loop exit at its goal, the budget takes precedence. An explicit loop break can be followed by a separate budget rejection. |
| `fPassAcceptedAtMachineLimit` | The final pass provisionally accepted the corrected EDM on its machine-accuracy branch. This branch is reached after the pass's strict comparison with ten times the goal. |
| `fHesseStoppedAtMachineLimit` | Internal HESSE produced an EDM above the goal and below the machine limit, and MIGRAD ended its retry loop there. |
| `fEdmDecision` | The outer check accepted a valid minimum at the nominal goal, accepted it up to ten times the goal, or rejected it above ten times the goal. Early returns and invalid results without an EDM rejection can leave this field unavailable. |

The result describes the final variable-metric pass if MIGRAD made several attempts. A later explicit HESSE or state append preserves this search history, including when it updates the reported EDM or covariance status. The default information is unavailable for SIMPLEX, an all-fixed or seed-only result, and a combined minimizer that returns a SIMPLEX fallback. A combined minimizer that returns a MIGRAD result exposes the diagnostics for that result.

The EDM-goal getter is complementary. It reports the effective target numerically. A caller comparing the final EDM to that target would miss the internally corrected EDM, the provisional checks, a retry, and the original outcome after a subsequent HESSE. The machine-limit retry patch is also independent. When that change starts another pass, the last-pass information refers to the later pass.

The status fields are additive at the source level and are stored in the shared result data. Clients and the Minuit2 library need to build against the same header. A consumer such as iminuit can forward the existing result's information through a binding without parsing log messages. Results constructed from a user state or restored from old serialized data have the default unavailable information.

## Local validation

On macOS arm64 with Apple Clang 21, the test file fails to compile against the pinned baseline at the new type and getter. The standalone baseline probe compiles separately and captures the existing branch messages. The candidate passes 31 Release gtests, 31 Debug gtests with ASan, and 14 Release CTests.

The targeted probe compares 3,116 fits on offset quadratics, curved valleys with numerical and analytical derivatives, and explicit cases for a combined minimizer returning SIMPLEX and a NaN EDM returning the previous point. It also compares 1,558 subsequent HESSE results. Fit values, external parameters, errors, covariance, legacy flags, function counts, and hashes of the actual callback coordinates matched exactly. The baseline and candidate both returned 1,860 valid fits, with 1,850 no more than `0.002` above the known solution. Both retained the same ten valid fits outside that objective threshold.

The probe checked the recorded stop and machine-limit fields against the existing branch messages, including 12 runs with multiple variable-metric passes. It observed 743 final-pass line-search stops and 93 valid fits accepted by the relaxed EDM rule. In 23 fits, both machine-limit branches fired in addition to the line-search stop and relaxed acceptance. The NaN example retained `x=0.01` for `x²` even though the trial point at the analytic minimum produced a NaN gradient. Its information reports both the NaN stop and the final acceptance at the EDM goal. As on the baseline, that exceptional path makes two objective callbacks and reports one.

The separate `precise.py` run compared 252,000 fit runs with matched random inputs. Both builds returned 249,614 valid MIGRAD results. Every recorded MIGRAD, MINOS, contour and HESSE field matched, including actual callback counts. The candidate also applied after `edm-goal-info` at `92e78b75` and `edm-machine-limit` at `b2d4af593`. With all three patches applied, 33 Release gtests, 33 Debug ASan gtests and 14 Release CTests passed.

Full ROOT with RooFit and Linux are outside these local results.

## Reproduction

Prepare the pinned scratch build with [the standalone scripts](../../root/validation-1231/README.md). From that scratch directory, point `topic` at this directory and `scripts` at the validation scripts.

```sh
JOBS=2 bash "$scripts/check.sh" base
cp "$topic/migrad-status.patch" patches/migrad-status.patch
JOBS=2 bash "$scripts/check.sh" migrad-status
bash "$topic/run.sh"
PYTHONDONTWRITEBYTECODE=1 python3 "$scripts/precise.py" migrad-status --fits 12000 --jobs 2
```
