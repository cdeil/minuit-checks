# Minuit2 mutation audit

At ROOT `5a24534344ecfc010308504c07caa97495aa58d6`, the 30 standalone GoogleTests and 14 CTests detected **24 of 67** deliberately injected changes in the Apple Clang Release build. GoogleTest detected all 24. CTest caught one of those 24 through `demoMinimizer`. The two suites passed on the other 43 changes.

Six test-only additions check G2, EDM, HESSE, MINOS, contours and SIMPLEX. They raise detection to **42 of 67**. A further 19 focused checks and 48 fits raise the total to **59 of 67**. Two high-EDM tests detect another two when run on the eight remaining mutations, reaching **61 of 67**. [Test patch](testMinuit2.patch), [focused checks](contracts.cxx), [fit grid](synthetic.cxx), [status checks](status.cxx), [per-mutation results](results.tsv), [exact edits](mutants.json)

| Area | Edits | Existing tests | With test patch | With all main probes |
|---|---:|---:|---:|---:|
| Derivatives | 15 | 5 | 8 | 15 |
| EDM and MIGRAD | 11 | 4 | 7 | 8 |
| HESSE and covariance | 8 | 5 | 8 | 8 |
| MINOS | 10 | 4 | 5 | 8 |
| Contours | 5 | 1 | 5 | 5 |
| Limits | 4 | 3 | 4 | 4 |
| Evaluator and wrapper | 6 | 2 | 2 | 5 |
| SIMPLEX | 4 | 0 | 3 | 3 |
| FUMILI | 4 | 0 | 0 | 3 |

## Cases the existing tests missed

| Change | Numerical or observable result |
|---|---|
| Skip restoring a coordinate after each central gradient difference | The 30-dimensional case `n30_s2_numeric` still reported a valid minimum. The objective gap rose from `4.91e-6` to 159.98, even though reported EDM was `2.72e-8`. Actual calls rose from 682 to 4,028. |
| Loosen the MINOS profile objective tolerance | The one-dimensional objective `3 + x² + 10x⁶`, with `Up=2.3`, still returned two valid endpoints. The positive endpoint moved from 0.74730 to 0.75719. The objective increase at both endpoints rose from 1.00007 times `Up` to 1.06868 times `Up`. Call count fell from eight to four. |
| Omit the factor 1/2 in the EDM estimate | On known quadratics, the scalar estimate rose from two to four and the two-dimensional estimate rose from six to twelve. Dropping cross-correlation yielded 7.8 for the same two-dimensional case. |
| Halve the central-difference mixed curvature or ignore `Up` in the external covariance | The first change shifted an expected covariance entry from −0.0101626 to −0.00502008. The second returned −0.00406504 for the same entry. The test compares the full matrix with `2 × Up × H⁻¹`. |
| Drop contour refinement calls | The contour completed but reported 56 calls where the callback counted 98. The test also checks the contour size, objective level and angular coverage. |
| Drop the FUMILI call-limit status | A trust-region linear least-squares fit with a budget of three stopped with the call-limit status after three calls on the baseline. The mutated fit ran to ten calls and reported success. |

The fit grid covers six dimensions from 1 to 100, four starts per dimension and both numerical and analytical gradients. Each objective is a sum of nonnegative terms plus a constant. This gives a known minimum and a way to check both the reported objective and the fitted coordinates. All 48 baseline fits passed. The largest objective gap was `1.75e-5`, and all 41,212 instrumented objective calls appeared in the fits' reported counts. For the omitted gradient reset, 44 fits reported valid and 14 of those failed the grid's objective or coordinate threshold. The 48-case grid uses a requested MIGRAD tolerance of 0.01 and fixed fit-quality bounds of `3e-4` on objective gap and 0.015 on standardized displacement. [Fit measurements](fits.tsv)

## Reproduce

Use Python 3.12 or newer, CMake 3.21 or newer, Ninja, a C++17 compiler and an unpacked GoogleTest 1.17.0 source tree. Run these commands from this directory. The ROOT checkout must contain the pinned commit. Supply the paths to the ROOT and GoogleTest source directories in `ROOT_CHECKOUT` and `GOOGLETEST_SOURCE`. The runner reads the commit with `git archive` and works on its own scratch copy.

```sh
work="$HOME/data/minuit-checks/tasks/minuit2-mutation-replay"
mkdir -p "$(dirname "$work")"
python3 sweep.py --work "$work" prepare --root "$ROOT_CHECKOUT" --gtest "$GOOGLETEST_SOURCE"
cp "$work/source/math/minuit2/test/testMinuit2.cxx" "$work/proposed.cxx"
patch -s "$work/proposed.cxx" < testMinuit2.patch
python3 sweep.py --work "$work" run --probe "$PWD/contracts.cxx" \
    --probe "$PWD/synthetic.cxx" --probe "$work/proposed.cxx" > "$work/primary.jsonl"
python3 sweep.py --work "$work" run --label reverse --reverse > "$work/reverse.jsonl"
python3 summarize.py "$work/primary.jsonl" --replay "$work/reverse.jsonl" \
    --fit-logs "$work/run" --fit-table "$work/fits.tsv" > "$work/results.tsv"
```

Add `--id <mutation-id>` to replay a single change and its controls. Set `CXX` when preparing a separate scratch build to use another compiler. Pass its run log as `--second-compiler` to include those outcomes. In the results table, a passing suite is marked `passed` and a dash means the status check was outside that replay. The JSONL records test counts and failures. The scratch directories retain the per-test XML and build logs. Fit measurements also appear as GoogleTest XML properties in `run/<mutation-id>/synthetic.xml`, with valid flag, objective gap, maximum standardized displacement, EDM, reported calls and observed calls in that order.

The rounded quadratic has indistinguishable objective values at the start and at zero, with a starting EDM of `2.5e-7`. The baseline reports an invalid minimum above the EDM goal at both interfaces. Dropping MIGRAD's final EDM flag produces a valid minimum. Remapping the wrapper's high-EDM code produces status 4. The expected wrapper status is 3. [Status checks](status.cxx)

```sh
python3 sweep.py --work "$work" run --label status --probe "$PWD/status.cxx" \
    --id migrad-discard-edm-status --id migrad-accept-high-edm --id line-search-reverse-improvement \
    --id minos-nuisance-correlation-sign --id minos-zero-nuisance-shift --id wrapper-edm-status \
    --id simplex-early-stop --id fumili-loose-goal > "$work/status.jsonl"
```

Pass `--status-run "$work/status.jsonl"` to the summary command to include the status column. A second compiler's status log can also be compared with `--status-replay`.

## Method and scope

Each run uses one mutation at a time, recompiles the edited source, relinks the tests, and checks the baseline before the first change, after an unchanged rebuild and after restoring the last edited source. The replay reverses the order. The runner compares compiled objects to establish that edits reach the build and verifies that the standard suites execute 30 and 14 tests on the baseline. A build or test-report failure stops the run. Behavioral failures come from the GoogleTest and CTest XML reports.

The standalone serial Release sweeps ran on macOS arm64. The original-suite results matched in forward and reverse order using Apple Clang 21.0.0. An independent build from the pinned archive with GCC 16.2.0 reproduced the individual failing tests for all 67 mutations. Each edit produced a different compiled object with both compilers. A fresh Apple Clang Debug build with assertions and AddressSanitizer passed the 36 patched GoogleTests, 19 focused checks, 48 synthetic fits, two high-EDM checks and 14 CTests on pristine source. A separate Linux x86-64 replay with GCC 16.2.1 detected exactly the same mutations, including the two additional status cases. It reproduced 682 versus 4,028 calls and the objective gaps in the 30-parameter example. Two edits changed which tests failed. For the one-sided cancellation edit, only `OneSidedTransformationNearLimit` failed on Linux. For the two-sided edit the failure was limited to `TwoSidedTransformationNearLimit`. The additional Mac failures were `MigradNearOneSidedLimit` and `HesseNearTwoSidedLimit`, respectively.

The test-only patch passed 36/36 unit tests in Release and Debug with assertions and AddressSanitizer, and 14/14 Release CTests on both architectures. Linux leak detection reported 2,136 bytes across 151 allocations when the six tests were added, versus 1,424 bytes across 100 allocations with the 30 original tests. Combining the tests with the matrix move-assignment correction passed 38/38 with leak detection enabled. The fault injection itself uses the standalone serial Release library. It does not mutate RooFit, OpenMP or MPI builds.

The edits are deliberately chosen faults. The counts apply to these mutations and inputs. Some surviving edits may require a different input or may be masked by a later stage.
