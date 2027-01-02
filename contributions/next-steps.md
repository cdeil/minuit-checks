# Next steps

State on 2 January 2027, evening. This page says what waits, for what, and what to do when it moves. The [contribution log](README.md) has every single item. Nothing more is filed until reviews arrive.

## Waiting for review

| Project | Open | State of the checks |
|---|---|---|
| iminuit | 16 pull requests | all pass. On #1414, #1416 and #1419 one macOS job never got a machine and was cancelled, so macOS did not run there |
| ROOT | 10 pull requests, the limit for a contributor | see below |
| SciPy | 2 pull requests, 5 comments on other pull requests | all 58 checks pass on both |
| FitBenchmarking | 3 pull requests, 3 issues | documentation and format checks pass, their tests have not run |
| lmfit | 1 issue (#1106) | the maintainer answered on 2 January that he will fix it himself. No pull request from us |
| GALAHAD | 1 issue ([#886](https://github.com/ralna/GALAHAD/issues/886)) | `bnls` calls the residual function without end if it returns NaN |
| DFO-LS | 1 issue ([#42](https://github.com/numericalalgorithmsgroup/dfols/issues/42)) | `LinAlgError` for a residual whose square overflows |

**ROOT checks, read on 2 January.** No failed check comes from our changes, and no Minuit2, fit or RooFit test failed.

- Five pull requests wait for a maintainer to allow the run: #24880, #24881, #24890, #24895, #24898.
- On the other five, three jobs (two on Windows, one on AlmaLinux) stop in the build with a `NameError` in `makepchinput.py`. This is a defect on the main branch, on other people's pull requests too. Our #24890 fixes it. So the Minuit2 tests have not run on Windows for any of them.
- Four graphics tests fail on one macOS machine, on the main branch as well. One machine ran out of disk. One timing test of the Python bindings failed once on #24892.

## When something is merged

| Event | Then |
|---|---|
| iminuit #1410 | rebase #1412, which contains its commit |
| iminuit #1411 and #1416 | file the two remaining steps for FUMILI: cost functions of users, and the documentation. They pass on macOS, Linux was not run. [Notes](../notes/fumili.md) |
| iminuit #1415 or #1417 | rebase the other one, they touch the same tests |
| iminuit #1389 | file the fix for binned fits with 1e11 events or more (I105 in the log) |
| a free place at ROOT | [the queue](root-queue.md): `migrad-nan-guard` first. Before `call-counts-limits` is filed, one of its tests has to change, see below |
| ROOT #24877 | `negative-seed-edm` can follow |
| FitBenchmarking #1869 | the analytic gradient for MINUIT could follow (F7), after the question of the tolerance is discussed with them |

## Is the backlog ready?

Checked on 2 January 2027 against the main branches of that day.

| Project | Prepared | Ready as it is | Needs work before filing |
|---|---|---|---|
| ROOT | 37 patches in the queue | 33 apply to today's main branch | 4 conflict in the test file only, because merged changes added tests at the same place: `message-handler`, `minos-user-strategy`, `ports-invert-zero-diagonal`, `strategy-storage-level` |
| iminuit | 6 branches | all 6 merge with today's `develop` | I105 waits for #1389 |
| SciPy | 53 patches | 46 apply to today's main branch | 7 need a rebase: `copy-user-gradient`, `curve-fit-rank-warning`, `dogbox-scaled-cauchy`, `lbfgsb-nonfinite-line-search` (P2), `slsqp-gradient-layout`, `slsqp-ldp-scaling` (P7), and `slsqp-workspace`, which is filed |
| FitBenchmarking | 1 local branch | | the analytic gradient sits on top of two open pull requests |
| lmfit | 1 branch on the fork | not needed any more | the maintainer fixes #1106 himself. Four more [findings](../notes/scipy/least-squares/README.md#findings-in-lmfit) are not reported and have no patch |

Every patch has a test that fails without it and a note with numbers. The texts for the pull requests are drafts outside this repository and are written when a change is filed.

## Decisions that are open

The log lists them under "Waiting for a decision". The ones that block other work:

| What | Question |
|---|---|
| `migrad-nan-guard` (R32) with its two additions (R91, R92) | Accept that some fits are lost for the many that are gained? With the additions the losses are 35, 24 and 29 of 2,800 edge fits in place of 48, 25 and 58. File the three commits as one pull request? Where should the helper `IsUsableFcnValue` live? |
| `migrad-refused-seed` (R90) | It changes a test of RooFit that expects the error message. File it with that change, or ask the RooFit developers first? |
| A valid fit that is not accurate (I155, I156) | Say in the documentation that two of three such fits are wrong? Run FUMILI after such a fit inside `migrad()`, or only describe it? |
| FUMILI with degenerate parameters (R85, I150) | Is "valid, made positive definite" enough, or do degenerate parameters need their own status? Merge `Minuit.fumili` before the fix is in Minuit2? |
| `hesse-first-step` (R80) | Step factor 16 or 64 |
| `migrad-stuck-at-limit` (R81) | Accept 72 of 192,263 fits that become invalid |
| SciPy | Which of the nine prepared patches next (P1, P2 and P5 to P11), and whether fixes in bundled code go to their own projects first |
| iminuit | What a bin with events and a prediction of exactly 0 should cost (I145). Is the number of wheels a reason for nanobind (I147)? |
| iminuit, stacked pull requests | A pull request on top of another one needs both branches in the main repository, not in a fork. Push topic branches there? |

## Experiments from the literature

A [survey](../notes/literature/README.md#seventeen-experiments-ranked-by-expected-benefit) of 2 January 2027 ranks 17 experiments.

| Experiment | State |
|---|---|
| Trace the start next to a single limit (R89) | Done. A fit that never starts is returned as valid: fix prepared as [migrad-refused-seed](root-queue.md#migrad-refused-seed) (R90). With it and R81, 905 of 18,360 such fits stay wrong, in place of 2,388 |
| FUMILI first, MIGRAD after it | Done, [not an improvement](../notes/fumili-then-migrad/README.md) (I154): 85.0 against 80.1 % solved, but 5 % of the fits that MIGRAD solves are lost. Do not build it into iminuit |
| Newer packages in our benchmark (fides, DFO-LS, Py-BOBYQA, PDFO, Ceres, GALAHAD) | Done, [result](../notes/modern-packages/README.md). None beats MIGRAD as a general method; `least_squares` with `x_scale="jac"` stays best for sums of squares. Two defects are reported: GALAHAD #886 and DFO-LS #42 |
| Record the ratio of real to predicted decrease, to find fits that are valid and wrong | Done, [does not work](../notes/early-stops/README.md) (I155). The flag for a covariance that is not accurate does: two of three valid fits with it are wrong |
| FUMILI after a MIGRAD that is valid and not accurate, kept only if it is valid and lower | Done, [passes its rule](../notes/fumili-after-migrad/README.md) (I156): 125 fits gained, none lost, 6 % more calls. Nearly all gains are published test problems with a narrow valley. A step along a direction that curves downwards gains 2 fits: such fits sit in a flat valley, not on a saddle |
| Finish the repair of FUMILI | Two fixes prepared (R85, R87). The four fixes together gain 356 and lose 45 of 5,087 fits. 143 more results are valid and wrong, and these are [other minima](../notes/fumili-then-migrad/README.md#two-results-for-other-work) where FUMILI failed or ran to the call limit before, not early stops |

## Checks that are not done

**Queue for ROOT**

- The numbers for all changes together (252,000 fits) were made before `migrad-nan-guard` covered infinity and before `fumili-degenerate-parameters`. These fits use neither FUMILI nor values that are not finite, and the final guard alone changes none of 216,000 of them. The run of all changes together was not repeated.
- One test of `call-counts-limits` fails together with `migrad-nan-guard`. A first replacement was built and run and does not test the right path, see the [note](root-queue.md#migrad-nan-guard).
- The two additions to `migrad-nan-guard` (huge values, gap in the domain) and `migrad-refused-seed` were not run together with the other queued changes.
- [Memory sweep](../notes/memory-sweep/README.md#not-done): Valgrind, and ThreadSanitizer with all changes.

**FUMILI**

- On real fits with numerical derivatives, 13 of 40 ran to the call limit. Eight had converged and did not stop: [fumili-stop](root-queue.md#fumili-stop) repairs that. Five need more calls.
- `Minuit.fumili` runs HESSE at the end, and HESSE fails for a parameter without influence on the data. Four scattering fits are invalid for this reason. Not looked into.
- Not checked: limits on degenerate parameters, likelihoods, FUMILI through the fit classes of ROOT.

**Newer packages** ([page](https://christophdeil.com/minuit-checks/newer-methods/), [note](../notes/modern-packages/README.md))

- Two defects were reported on 2 January: GALAHAD [#886](https://github.com/ralna/GALAHAD/issues/886) ([program](../notes/modern-packages/galahad_bnls_nan.py)) and DFO-LS [#42](https://github.com/numericalalgorithmsgroup/dfols/issues/42) ([program](../notes/modern-packages/dfols_overflow.py)). The crash of GALAHAD `trb` was our mistake: we used a model that GALAHAD marks as not yet implemented.
- Not run: PRIMA (no wheel), the 93 published problems with more than 24 parameters, and the options of the packages for hard cases.

**SciPy and lmfit** ([notes](../notes/scipy/README.md))

- The benchmark did not run constraints, global methods and gradients for our own 87 problems.
- Leads without a patch: a second defect of `hess_inv` in L-BFGS-B, which starts from the identity. `Minuit.scipy` keeps a relative distance of 6e-8 from limits. Nelder-Mead through `Minuit.scipy` gives valid but wrong fits at limits. HESSE ignores the gradient of the user. The EDM of MIGRAD has a floor for `errordef` below 6e-7.
- 12 of the 79 open pull requests for `scipy.optimize` were neither read in full nor run.

**FitBenchmarking** ([notes](../notes/fitbenchmarking/README.md))

- Not run: CUTEst, the MATLAB sets, 16 slow scattering fits, and four sets that stop the tool.
- Not reported to them yet: `errordef` 0.5 for the Poisson cost, more than 64 kB of output hangs a run, the random starts of one set have no seed, and test cases we could contribute.
