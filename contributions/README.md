# Contribution log

<!-- Written by build.py from log.json. Do not edit. -->

Every change to ROOT Minuit2, iminuit and related projects that came out of this work, with one row each. The [Issues page](https://christophdeil.com/minuit-checks/issues/) shows the same list.

The ID never changes. **R** is ROOT, **I** iminuit, **S** minuit2-rs, **G** Gammapy, **P** SciPy. Once a pull request is filed, it holds the patch, and the row here links to it.

| State | ROOT | iminuit | minuit2-rs | Gammapy | SciPy | FitBenchmarking |
|---|---:|---:|---:|---:|---:|---:|
| [Waiting for a decision](#waiting-for-a-decision) | 25 | 16 |  | 3 |  | 1 |
| [Open pull requests](#open-pull-requests) | 10 | 19 | 1 |  | 2 | 6 |
| [Prepared](#prepared) | 28 | 6 |  |  | 9 |  |
| [Fixed and merged](#fixed-and-merged) | 22 | 99 | 12 |  |  |  |
| [Not pursued, replaced or on hold](#not-pursued-replaced-or-on-hold) | 7 | 16 |  |  |  |  |

Details of the prepared changes: [ROOT](root-queue.md), [iminuit](iminuit-prepared.md). To change a row, edit [log.json](log.json) and run `python3 contributions/build.py`.

## Waiting for a decision

A person has to decide before this can go on.

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| R32 | ROOT | MIGRAD cannot step back from a point where the function is NaN or infinite, and goes on with NaN as parameters. With the change 9,397 of 11,967 artificial fits work at strategy 1, before 4,095 with NaN and 9,008 with infinity, and no fit is called with NaN parameters. Of 2,800 fits of models with an edge 2,665 work, before 1,327 and 2,394. **At strategy 1, 197 and 277 of the fits that worked are lost. At strategy 0, 571 more fits that return NaN end valid at a wrong point. Accept? One test of the queued call counts needs a change.** | `migrad-nan-guard` · [note](root-queue.md#migrad-nan-guard) · [patch](patches/root-migrad-nan-guard.patch) · [additions](root-queue.md#two-additions-huge-values-and-a-gap-in-the-domain) |
| R80 | ROOT | HESSE uses steps that are too large if it does not follow MIGRAD, for example after Minuit.scipy or SIMPLEX: errors off by up to 39 % and called accurate. Two changed lines fix it, and no MIGRAD fit changes. **Functions with undeclared single-precision noise get worse. Factor 16 or 64? Carry the patch in iminuit before a ROOT release? No test of ROOT with RooFit changes.** | `hesse-first-step` · [note](root-queue.md#hesse-first-step) · [patch](patches/root-hesse-first-step.patch) · [numbers](../notes/hesse-first-step/README.md) |
| R81 | ROOT | MIGRAD reports a valid minimum at a limit although the function falls inwards. A fit that starts on a limit can stay there: a signal yield started at 0 stays at 0 in 15 % of realistic fits. **72 of 192,263 right fits become invalid, because they end lower and miss the EDM goal. Accept? File it first? No test of ROOT with RooFit changes.** | `migrad-stuck-at-limit` · [note](root-queue.md#migrad-stuck-at-limit) · [patch](patches/root-migrad-stuck-at-limit.patch) · [numbers](../notes/migrad-box/README.md) |
| I108 | iminuit | After a failed HESSE all errors are 0, also those of parameters that are well measured. **NaN in iminuit, an estimate in Minuit2, or both?** | `nan-error-without-covariance` · [note](iminuit-prepared.md#nan-error-without-covariance) |
| I150 | iminuit | FUMILI never leaves the start if two parameters are exactly degenerate, as a scale and a contrast that only enter as a product: 26 of 28 such scattering fits fail, MIGRAD and Levenberg-Marquardt solve them. **A fix in Minuit2 is prepared (R85). Merge Minuit.fumili (#1416) and document this until the fix arrives, or wait for it?** | [note](../notes/fitbenchmarking/README.md#minuit) · [example](../notes/fitbenchmarking/fumili_degenerate.py) |
| R34 | ROOT | HESSE fails if MIGRAD has used most of the call limit, because both share it. **A minimization can then use up to twice the call limit. Accept?** | `hesse-own-budget` · [note](root-queue.md#hesse-own-budget) · [patch](patches/root-hesse-own-budget.patch) |
| R36 | ROOT | The RooFit status is −1 or 0 for failed fits and does not say why they failed. **The status changes from −1 to 2, 3 or 4, and from 0 to −1 if no value was valid. Accept?** | `roofit-fit-status` · [note](root-queue.md#roofit-fit-status) · [patch](patches/root-roofit-fit-status.patch) |
| R38 | ROOT | Why MIGRAD, MINOS or a contour stopped is only printed. The change returns it as data. **It adds to the interface of Minuit2. File it at all?** | `search-status` · [note](root-queue.md#search-status) · [patch](patches/root-search-status.patch) |
| R41 | ROOT | FUMILI ignores event weights in unbinned fits: the start point is returned as valid, 22 error definitions above the minimum. **File it? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/weighted) |
| R42 | ROOT | Binned FUMILI fits with weights, bin volumes or integrals use wrong derivatives, and a fit of two bins can stop at its start. **File it? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/binned) |
| R43 | ROOT | The gradient of weighted unbinned likelihoods ignores the weights, and extended weighted fits never succeed. **File it? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/likelihood) |
| R49 | ROOT | Restore a complete parameter state, build a minimum from external values, and compare results with ==. This would replace code in iminuit. **Waits for feedback in iminuit #1351. The second one still fails in four corner cases.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/root/interface) |
| R89 | ROOT | With one lower limit at 0 and a start 1e-9 above it, MIGRAD returns 3e-6 for a minimum at 0.5 and calls it valid, with an error of NaN. Two causes: the fit never starts (R90), or rounding hides that the start is next to a maximum (R81). With both changes 905 of 18,360 such fits stay wrong, in place of 2,388. **The rest has a start step of 1 % of a start that is very close to the limit. Should iminuit choose a larger first step there?** | [example](../notes/literature/one_sided_limit.py) · [note](root-queue.md#migrad-refused-seed) |
| I107 | iminuit | With two templates and a start at 0, events in bins without prediction are ignored. **A yield fixed at 0 makes some fits invalid (184 of 300). Accept?** | `template-impossible-bins` · [note](iminuit-prepared.md#template-impossible-bins) · [patch](patches/iminuit-template-impossible-bins.patch) |
| I110 | iminuit | migrad(ncall=300) can use several times 300 calls, because every retry gets the full limit. **Make it a total (21 of 792 valid fits become invalid), or document "per attempt"?** | `migrad-call-limit` · [note](iminuit-prepared.md#migrad-call-limit) · [patch](patches/iminuit-migrad-call-limit.patch) |
| I112 | iminuit | minos() does not warn if one side fails. **Should it warn by default?** | `minos-warnings` · [note](iminuit-prepared.md#minos-warnings) · [patch](patches/iminuit-minos-warnings.patch) |
| I125 | iminuit | After a second migrad() with 18 calls, FMin.nfcn says 234, because it counts all calls of the object. Minuit2 counts the calls for one minimum. **Change the meaning in iminuit 3? Prototype only.** | `nfcn-per-minimum` · [note](iminuit-prepared.md#nfcn-per-minimum) · [background](../notes/iminuit-and-minuit2/README.md) |
| I134 | iminuit | FUMILI for cost functions that are not from iminuit, for example those of Gammapy: half the calls and half the time. Fourth step. **The methods predict and derivatives become public names.** | `fumili-user-costs` · [note](../notes/fumili.md#does-it-need-the-cost-functions-of-iminuit) |
| I136 | iminuit | If the prediction is negative in a bin with counts, the cost of a binned fit is too low. 5 of 160 fits ended there. ROOT, Sherpa and Gammapy use a tiny positive number. **An idea without a branch. It changes documented behavior.** | [note](../notes/fumili.md#are-the-cost-functions-robust-enough) |
| I145 | iminuit | In ExtendedBinnedNLL a prediction of exactly 0 costs far less than a tiny one (6,620 against 1.4 million in one example), so a fit with all yields at 0 sits in a false minimum. **No patch yet. Same question as for templates: what should a bin with events and no prediction cost?** | [note](../notes/migrad-box/README.md) |
| I156 | iminuit | Run FUMILI after a MIGRAD fit that is valid with a covariance that is not accurate, and keep its result only if it is valid and lower. On 5,087 fits this gains 125 and loses none, for 6 % more calls, and passes a rule written before the run. 115 of the gained fits are published test problems with a narrow valley, 10 are among 3,288 typical fits. **Needs Minuit.fumili (#1416) and its four fixes in Minuit2. A recipe in the documentation, or a step inside migrad() for cost functions that FUMILI can use? Is the gain on typical fits worth a new behaviour?** | [note](../notes/fumili-after-migrad/README.md) |
| G1 | Gammapy | With a log or square-root scale, profile errors and contours are returned in transformed units. **File it?** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/gammapy) |
| G2 | Gammapy | A negative scale swaps the limits, and a log scale can start with a step that is far too large. **File it?** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/gammapy/scaling.md) |
| R37 | ROOT | A fit in one thread can hide the messages of another one, and lines of threads mix. **Messages of the user function become visible at level 0. Accept?** | `message-output` · [note](root-queue.md#message-output) · [patch](patches/root-message-output.patch) |
| R40 | ROOT | FUMILI with the option "trs" mixes scaled and unscaled lengths. It fails in most fits and can diverge on 200 x². **Worth it? The default option is nearly as good.** | `fumili-scaled-region` · [note](root-queue.md#fumili-scaled-region) · [patch](patches/root-fumili-scaled-region.patch) |
| R44 | ROOT | Three rare seed and gradient errors with analytical derivatives and very wide limits. **File it? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/derivatives) |
| R45 | ROOT | The line search returns its start if the function value there is exactly 0. A second part, SIMPLEX on a flat function, is now in R88. **File the line search part? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/solvers) |
| R46 | ROOT | The optional MPI build aborts for few parameters and can hang at the call limit. **File it? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/mpi) |
| R47 | ROOT | Eigenvalues are wrong for covariances with very small or large units, and errors overflow for a huge error definition. **File it? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/scale-check) |
| R48 | ROOT | The Minuit2 tests notice 24 of 67 errors put in on purpose. Six more tests raise this to 42. **File it? Not in the queue yet.** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/audit-2026-12-31/mutations) |
| R58 | ROOT | The storage level of the strategy has no effect. With the fix, a fit with 1,000 parameters needs 31 instead of 250 MB. **Make it work, or remove the setting?** | `strategy-storage-level` · [note](root-queue.md#strategy-storage-level) · [patch](patches/root-strategy-storage-level.patch) |
| R59 | ROOT | MINOS in the ROOT interface always uses strategy 1, whatever the user has set. **Numbers change slightly at strategy 2, for 6 % more calls. Accept?** | `minos-user-strategy` · [note](root-queue.md#minos-user-strategy) · [patch](patches/root-minos-user-strategy.patch) |
| R61 | ROOT | A program that uses a finished build of Minuit2 cannot receive its messages. MnPrint::SetHandler would allow it. **iminuit does not need it. File it at all?** | `message-handler` · [note](root-queue.md#message-handler) · [patch](patches/root-message-handler.patch) · [background](../notes/messages/README.md#from-minuit2-to-python) |
| R76 | ROOT | The vectors and matrices of Minuit2 manage their memory by hand, which had a leak and has a double free if an allocation fails. With std::vector storage both are gone: 137 lines added, 429 removed, identical fits. For a trivial function it costs nothing on macOS and 2 to 8 % on Linux, because the memory comes through operator new. Together with R78 it is faster than today. **Propose it after #24879 and R78?** | `matrix-vector-storage` · [note](root-queue.md#matrix-vector-storage) · [patch](patches/root-matrix-vector-storage.patch) · [background](../notes/modernisation/README.md) |
| R83 | ROOT | MIGRAD learns the second derivatives step by step, so in a narrow valley it stops up to 2e-4 above a minimum that Levenberg-Marquardt reaches: 9 of 217 least-squares fits of FitBenchmarking. For a sum of squares it could start from the Gauss-Newton matrix. **Tested in three forms. FUMILI first loses 5 % of the other fits (I154). A test of real against predicted decrease does not find the early stops (I155). FUMILI after a MIGRAD that is not accurate works (I156), and belongs to iminuit, because MIGRAD does not have the single terms of the sum. Nothing left for Minuit2 here.** | [note](../notes/fitbenchmarking/README.md#minuit) · [test](../notes/fumili-then-migrad/README.md) · [second test](../notes/early-stops/README.md) · [third test](../notes/fumili-after-migrad/README.md) |
| R84 | ROOT | The first MIGRAD step has no limit on its length. In NIST Rat43 one parameter goes from 10 to -76 within 36 calls, onto a plateau from which the fit cannot return. **One fit of 225, and a limit can lose other fits. Probably not worth it.** | [note](../notes/fitbenchmarking/README.md#minuit) |
| R86 | ROOT | For two exactly degenerate parameters MIGRAD at strategy 0 calls its covariance accurate and reports an error of 0.72, where the true error is infinite. At strategy 1 and 2 it marks the matrix as made positive definite. **A lead from the work on FUMILI, not looked into. Does the accuracy flag need a check for a singular matrix?** | [note](root-queue.md#fumili-degenerate-parameters) |
| I111 | iminuit | You cannot see how often the function returned NaN. **Add a counter, and under which name? The prototype has to be adapted to I127 first.** | `count-nan-evaluations` · [note](iminuit-prepared.md#count-nan-evaluations) · [patch](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-count-nan-evaluations.patch) |
| I124 | iminuit | A limit in a string annotation is ignored if it uses a name from the module of the user. Eight changed lines with the standard library fix it. **File it, or leave the feature as it is?** | `annotations-eval-str` · [note](iminuit-prepared.md#annotations-eval-str) · [patch](patches/iminuit-annotations-eval-str.patch) · [background](../notes/iminuit-and-minuit2/README.md) |
| I138 | iminuit | Get the messages of one fit as a list, for a bug report or a test: with capture_messages("INFO") as messages. **Now, or only when somebody asks?** | `minuit2-message-capture` · [note](iminuit-prepared.md#minuit2-message-capture) · [background](../notes/messages/README.md#proposal-for-iminuit) |
| G3 | Gammapy | A constant function gives a covariance of NaN that is called successful. **File it?** | [evidence and patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/gammapy) |
| F7 | FitBenchmarking | The Minuit controller does not pass the analytic Jacobian. With it MIGRAD needs 122 in place of 227 function calls on NIST (median), but only 10 % less time, and it ends within 1 % of the better of the two results in 43 fits in place of 47. **The tool does not count Jacobian calls, so MINUIT would look cheaper than it is. Wait until the tolerance question is settled with them?** | [note](../notes/fitbenchmarking/README.md#the-setup-of-minuit) |

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| I155 | iminuit | A valid MIGRAD fit whose covariance is not accurate is wrong in two of three cases: of 466 such fits 159 are at the best minimum, 224 stopped early and 83 are in another minimum. Of 4,416 valid fits with an accurate covariance 88 % are right. A test of real against predicted decrease, as PORT has it, does not find the early stops. **Say it in the documentation with these numbers, as a follow-up to #1423? What to do with such a fit is tested in I156.** | [note](../notes/early-stops/README.md) |
| I135 | iminuit | A page in the documentation: which minimizer to use. Fifth step. | `docs-minimizers` · [note](../notes/fumili.md#the-changes-for-iminuit) |
| I147 | iminuit | The bindings work with nanobind in place of pybind11: all tests pass, the module is a third smaller, and one stable-ABI wheel could serve Python 3.12 to 3.15. **We would not switch now: it fixes no reported problem and changes every binding file. Is the number of wheels a burden?** | [note](../notes/nanobind.md) |

## Open pull requests

Filed upstream, waiting for review.

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| R78 | ROOT | Expressions of Minuit2's vectors and matrices copy every operand two or three times. With references a fit of a cheap function is 5 to 38 % faster and makes a third to two thirds fewer allocations, with identical results. | [#24895](https://github.com/root-project/root/pull/24895) · [note](root-queue.md#expression-operand-references) |
| R62 | ROOT | MINOS and contours read past an array of three if a function value is exactly minimum + up. 4,832 of 4,917 such MINOS sides failed, now all are found. | [#24892](https://github.com/root-project/root/pull/24892) · [note](root-queue.md#minos-exact-hit) · [background](../notes/memory-sweep/README.md) |
| R29 | ROOT | If the function has a large constant such as 1e10, HESSE reports an error of 9e-9 for an exact 0.2 and calls it valid. The steps of the numerical derivatives are now limited to a change of 0.5 error definitions. | [#24898](https://github.com/root-project/root/pull/24898) · [note](root-queue.md#derivative-steps-large-fcn) |
| R28 | ROOT | MIGRAD can run forever, and the combined minimizer can read out of bounds. Both only with analytical second derivatives. | [#24888](https://github.com/root-project/root/pull/24888) · [reproducer](../notes/function-calls/endless-loop.py) |
| I133 | iminuit | iminuit does not offer FUMILI, which needs 0.58 times the calls of MIGRAD in 620 fits, and 0.33 times without HESSE. Minuit.fumili() is ready. Third step. | [#1416](https://github.com/scikit-hep/iminuit/pull/1416) · [note](../notes/fumili.md) |
| I129 | iminuit | Ctrl-C during a fit with print_level=2 can end Python: 43 of 300 interrupted runs on macOS and 40 on Linux, none with the fix. | [#1410](https://github.com/scikit-hep/iminuit/pull/1410) · [background](../notes/messages/README.md#from-minuit2-to-python) |
| I96 | iminuit | Template fits with method="asy" and very many entries are invalid or have wrong errors. | [#1400](https://github.com/scikit-hep/iminuit/pull/1400) · [evidence](../patches/iminuit/jan02-finish) · [speed](../patches/iminuit/speed-1231) |
| I85 | iminuit | A bin with 1e12 events: the fit stays at its start value and is valid. | [#1389](https://github.com/scikit-hep/iminuit/pull/1389) · [evidence](../patches/review-1231) · [speed](../patches/iminuit/speed-1231) |
| P4 | SciPy | curve_fit with bounds returns errors that are too small by many orders of magnitude if parameter scales differ by about 1e13 or more, without a warning. | [#27560](https://github.com/scipy/scipy/pull/27560) · [note](../notes/scipy/least-squares/README.md) · [patch](../notes/scipy/checklist/patches/curve-fit-pcov-scale.patch) · [checklist](../notes/scipy/checklist/README.md) |
| P3 | SciPy | SLSQP writes past its workspace and crashes with about 20 more equality constraints than variables. | [#27559](https://github.com/scipy/scipy/pull/27559) · [note](../notes/scipy/compiled-code/README.md) · [patch](../notes/scipy/checklist/patches/slsqp-workspace.patch) · [checklist](../notes/scipy/checklist/README.md) |
| F3 | FitBenchmarking | Models in the Mantid format are evaluated with parameters rounded to 6 digits, so numerical derivatives are zero for solvers outside Mantid: SciPy's Levenberg-Marquardt solves 0 of 16 synthetic Gaussian fits, Mantid's own 13. | [#1871](https://github.com/fitbenchmarking/fitbenchmarking/issues/1871) · [note](../notes/fitbenchmarking/README.md#the-mantid-sets-as-the-tool-runs-them) · [patch](../notes/fitbenchmarking/patches/mantid-precision.patch) · [example](../notes/fitbenchmarking/mantid_digits.py) |
| F1 | FitBenchmarking | With the default of five runs the Minuit controller continues each run from the result of the one before: on NIST 36 fits within 1 % of the best cost, 28 with one run. The calls reported are the sum of all runs. | [#1870](https://github.com/fitbenchmarking/fitbenchmarking/pull/1870) · [note](../notes/fitbenchmarking/README.md#the-setup-of-minuit) |
| R23 | ROOT | If MINOS finds a lower minimum twice, the ROOT minimizer is left in a state that does not fit together. | [#24882](https://github.com/root-project/root/pull/24882) |
| R22 | ROOT | MINOS after SIMPLEX calls the function with NaN parameters, because there is no covariance yet. | [#24881](https://github.com/root-project/root/pull/24881) |
| R21 | ROOT | Five places in Minuit2 leave function calls out of the reported number. | [#24880](https://github.com/root-project/root/pull/24880) · [call matrix](../notes/function-calls/README.md) |
| R18 | ROOT | With all parameters fixed, the distance to the minimum (EDM) is reported as the function value, for example 125 instead of 0. | [#24877](https://github.com/root-project/root/pull/24877) · [evidence](../patches/root/edm) |
| I146 | iminuit | A fit object is never freed if its cost function refers back to it, for example as a method of a class that stores the Minuit object: 0 of 20 such models are freed, 20 of 20 with the fix. | [#1419](https://github.com/scikit-hep/iminuit/pull/1419) · [note](../notes/nanobind.md#modernising-the-current-bindings) |
| I137 | iminuit | The messages of Minuit2 are printed and cannot be filtered or stored. With the change they go to the Python logger "iminuit", and print_level shows the same as before. | [#1412](https://github.com/scikit-hep/iminuit/pull/1412) · [background](../notes/messages/README.md#proposal-for-iminuit) |
| I123 | iminuit | A new fit cannot start from the covariance of a similar one. With it, studies with simulated data need 45 to 47 % fewer calls. | [#1415](https://github.com/scikit-hep/iminuit/pull/1415) · [background](../notes/iminuit-and-minuit2/README.md) |
| I122 | iminuit | You cannot see what a fit did. m.fmin.iterations gives the accepted points at no cost, and with m.record_calls = True, m.calls gives every call of the function, also trial points and derivative steps. | [#1417](https://github.com/scikit-hep/iminuit/pull/1417) · [background](../notes/iminuit-and-minuit2/README.md) |
| I118 | iminuit | iminuit does not show how strongly a parameter is tied to all others together. It was removed in 2020 for a reason that does not hold: limits do not change this number. | [#1414](https://github.com/scikit-hep/iminuit/pull/1414) · [background](../notes/iminuit-and-minuit2/README.md) |
| I89 | iminuit | Histograms read from FITS files fail if Numba is installed. | [#1393](https://github.com/scikit-hep/iminuit/pull/1393) |
| F6 | FitBenchmarking | The Bumps controller continues each of the five runs from the result of the one before, as the Minuit controller did: Levenberg-Marquardt of Bumps on NIST MGH10 ends at 52068 after one run and at 370 after five. | [#1874](https://github.com/fitbenchmarking/fitbenchmarking/pull/1874) · [note](../notes/fitbenchmarking/README.md#the-setup-of-minuit) |
| F4 | FitBenchmarking | The Jacobian that the tool takes from Mantid has the wrong sign and size for the width of a Gaussian, and the default setting hands it to every solver that takes one. | [#1872](https://github.com/fitbenchmarking/fitbenchmarking/issues/1872) · [note](../notes/fitbenchmarking/README.md#the-mantid-sets-as-the-tool-runs-them) |
| F2 | FitBenchmarking | The Minuit controller gives every negative or zero start value a first step of 1e-12. With 10 % of the absolute value MIGRAD needs 82 in place of 162 calls on the tool's cubic test, and 70 in place of 161 on its fit of two data sets. | [#1869](https://github.com/fitbenchmarking/fitbenchmarking/pull/1869) · [note](../notes/fitbenchmarking/README.md#the-setup-of-minuit) |
| R24 | ROOT | A failed HESSE has status 300 where the documentation says 100. | [#24883](https://github.com/root-project/root/pull/24883) |
| I148 | iminuit | Since 2.34.0 the unbinned likelihoods print a NumPy warning whenever a minimizer tries a point with a negative density: 32 of 200 Migrad fits and 15 of 200 constrained SciPy fits in a tutorial, none before and none with the fix. Results are the same. | [#1420](https://github.com/scikit-hep/iminuit/pull/1420) |
| I128 | iminuit | In free-threaded Python, calls from several threads can be lost from the counter: 25,704 of 800,000 with eight threads. Fixed together with the record of all calls. | [#1417](https://github.com/scikit-hep/iminuit/pull/1417) · [numbers](../notes/scipy-calls/README.md) |
| S13 | minuit2-rs | The exact check of the released version reports 0 of 15 equal. | [#67](https://github.com/machine-made/minuit2-rs/issues/67) · [patch](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/minuit2-rs/baseline) |

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| I151 | iminuit | The tolerance of MIGRAD assumes a cost in units of standard errors. For a sum of squares without errors it stops too early: in FitBenchmarking 146 of 225 fits are within 1 % of the best cost, and 166 if errordef is set to cost / (points - parameters) before a second run. A new entry in the FAQ explains it, with a recipe. | [#1423](https://github.com/scikit-hep/iminuit/pull/1423) · [note](../notes/fitbenchmarking/README.md#the-setup-of-minuit) |
| I132 | iminuit | Separate the prediction from the cost in the cost functions. No change for users: the cost is identical in every bit for 56 combinations, the speed is the same within 5 %. First step to FUMILI, independent of #1389. | [#1411](https://github.com/scikit-hep/iminuit/pull/1411) · [note](../notes/fumili.md#the-changes-for-iminuit) |
| R39 | ROOT | A ROOT build stops with a NameError in makepchinput.py if an earlier build left files behind. | [#24890](https://github.com/root-project/root/pull/24890) |
| I153 | iminuit | When MIGRAD reaches its call limit, the documentation did not say what the limit is or how to go on. Of 9 FitBenchmarking fits that stop at the limit, 3 are solved with 20000 calls. | [#1423](https://github.com/scikit-hep/iminuit/pull/1423) · [note](../notes/fitbenchmarking/README.md#minuit) |
| I152 | iminuit | A fit can be valid while the covariance is not accurate, and then the minimum is often wrong: on 50 NIST fits all 12 such fits end more than 1 % above the best cost, and HESSE followed by MIGRAD repairs none. The documentation of valid now says so. | [#1423](https://github.com/scikit-hep/iminuit/pull/1423) · [note](../notes/fitbenchmarking/README.md#minuit) |
| I113 | iminuit | Run the hooks with prek instead of pre-commit. | [#1413](https://github.com/scikit-hep/iminuit/pull/1413) |
| I78 | iminuit | Stop uploading the coverage to Coveralls. | [#1380](https://github.com/scikit-hep/iminuit/pull/1380) |
| I63 | iminuit | Compare iminuit and RooFit on the same data and refresh benchmarks. **Draft. One timing has to be measured again on an idle machine.** | [#1328](https://github.com/scikit-hep/iminuit/pull/1328) · [numbers](../notes/benchmarks.md) |
| F5 | FitBenchmarking | The reflectivity problems store their models as Python pickle files, which run code when loaded and depend on the versions of refnx and NumPy. The models are 2 to 5 layers with a few numbers each and fit into a text file. | [#1873](https://github.com/fitbenchmarking/fitbenchmarking/issues/1873) · [note](../notes/fitbenchmarking/README.md#limits-of-this-study) |

## Prepared

Tested here and not filed yet.

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| R56 | ROOT | FUMILI does not converge if a parameter ends at its limit, for example a yield at zero: 3 of 50 fits are valid, with the fix all 50. | `fumili-limit-curvature` · [note](root-queue.md#fumili-limit-curvature) · [patch](patches/root-fumili-limit-curvature.patch) · [background](../notes/fumili.md) |
| R85 | ROOT | FUMILI does not leave the start if two parameters are exactly degenerate: the matrix inversion fails and the code goes on with a matrix that has an infinite element. Of 300 generated fits 78 are right at strategy 0, and all 300 with the patch. 1,200 fits without degeneracy do not change in any bit. The 40 scattering fits of FitBenchmarking: 12 within 1 % of the best cost before, 35 after. On 5,087 other fits it gains 78 and loses 6; 79 fits that failed before now end valid in another minimum, none of them stopped early. | `fumili-degenerate-parameters` · [note](root-queue.md#fumili-degenerate-parameters) · [patch](patches/root-fumili-degenerate-parameters.patch) · [5,087 fits](../notes/fumili-then-migrad/README.md#two-results-for-other-work) |
| R90 | ROOT | A MIGRAD fit that never starts, because the second derivative at the start is negative and the steps are tiny, is returned as a valid minimum with an error of NaN. The number shown as estimated distance is the function value. ROOT's own tests expect the error message for a Gaussian fit with an offset. Of 144,000 generated fits 2,614 never started; 2,029 of them are right with the patch, and no other fit changes. | `one-sided-limit` · [note](root-queue.md#migrad-refused-seed) · [patch](patches/root-migrad-refused-seed.patch) |
| P1 | SciPy | L-BFGS-B, the default method with bounds, reports success at a point that is not a minimum: 18 of 1,000 convex problems in a box at a condition number of 1e3, none with the patch. | `lbfgsb-projection-descent` · [note](../notes/scipy/docs-coverage/README.md) · [patch](../notes/scipy/checklist/patches/lbfgsb-projection-descent.patch) · [checklist](../notes/scipy/checklist/README.md) |
| P2 | SciPy | L-BFGS-B reports success far from the minimum if the function returns infinity outside its domain: 11 of 20 likelihood fits, none with the patch. | `lbfgsb-nonfinite-line-search` · [note](../notes/scipy/minimize/README.md) · [patch](../notes/scipy/checklist/patches/lbfgsb-nonfinite-line-search.patch) · [checklist](../notes/scipy/checklist/README.md) |
| R30 | ROOT | A second fit can call the errors of the first one accurate although they are wrong (0.87 for an exact 2.29). | `covariance-accuracy` · [note](root-queue.md#covariance-accuracy) · [patch](patches/root-covariance-accuracy.patch) |
| R31 | ROOT | For 5 − x² the start point is returned as a valid minimum, without a fit. File after R18 is merged. | `negative-seed-edm` · [note](root-queue.md#negative-seed-edm) · [patch](patches/root-negative-seed-edm.patch) |
| R60 | ROOT | Minuit2 prints run times from a destructor. If printing fails there, the program ends. This is the cause of I129. | `timing-messages` · [note](root-queue.md#timing-messages) · [patch](patches/root-timing-messages.patch) · [background](../notes/messages/README.md#from-minuit2-to-python) |
| R63 | ROOT | A second fit with Minuit2Minimizer uses a deleted trace object and crashes, after a fit at print level 100. | `trace-object-lifetime` · [note](root-queue.md#trace-object-lifetime) · [patch](patches/root-trace-object-lifetime.patch) · [background](../notes/memory-sweep/README.md) |
| R64 | ROOT | FUMILI at print level 3 or higher uses two destroyed temporaries and can crash. | `fumili-debug-temporaries` · [note](root-queue.md#fumili-debug-temporaries) · [patch](patches/root-fumili-debug-temporaries.patch) · [background](../notes/memory-sweep/README.md) |
| R67 | ROOT | A gradient or Hessian of the wrong length from the user is read past its end. A fit was valid with error 26.8 in place of 1. | `check-derivative-sizes` · [note](root-queue.md#check-derivative-sizes) · [patch](patches/root-check-derivative-sizes.patch) · [background](../notes/memory-sweep/README.md) |
| R87 | ROOT | FUMILI reaches the minimum and then runs to the call limit, if numerical derivatives keep the estimated distance just above the goal: its trust region repeats a rejected step. With an exit for steps that change the function only by rounding errors, and the fix for degenerate parameters, 31 of 40 scattering fits of FitBenchmarking are valid in place of 22. 1,200 ordinary fits do not change. On 5,087 other fits it changes no result and saves 3 % of the calls. | `fumili-degenerate-valid` · [note](root-queue.md#fumili-stop) · [patch](patches/root-fumili-stop.patch) · [all four fixes](../notes/fumili-then-migrad/README.md#two-results-for-other-work) |
| R88 | ROOT | SIMPLEX calls the function with NaN parameters after a value of infinity or NaN, and can return a valid minimum at the start if a vertex is NaN. Of 7,000 fits with an edge that return NaN, 1,353 are right and 2,776 with the patch, with no call with NaN parameters in place of 482,207. 8,000 ordinary fits do not change. | `simplex-nan-guard` · [note](root-queue.md#simplex-nan-guard) · [patch](patches/root-simplex-nan-guard.patch) |
| R91 | ROOT | A function that returns the largest number or 1e300 where it is not defined leads MIGRAD to NaN parameters, as infinity does: differences of such values overflow. The guard for NaN and infinity (R32) does not see them. With a limit at the square root of the largest number, 2,800 edge fits give the same result for NaN, infinity and 1.8e308: 2,666 right at strategy 1 in place of 2,391. With all guards the third Poisson fit of FitBenchmarking, whose cost returns 1.8e308, runs through in the tool: 315.03 for a best value of 315.01. | `migrad-huge-penalty` · [note](root-queue.md#two-additions-huge-values-and-a-gap-in-the-domain) · [patch](patches/root-migrad-guard-additions.patch) |
| R92 | ROOT | The guard for NaN and infinity (R32) gives up if the function is not defined at a point inside a step whose end is defined, for example when a decay time changes its sign. MIGRAD then ends at the start, where the reference often recovered. With a search along the part of the step before that point, the guard loses 35, 24 and 29 of 2,800 edge fits at strategy 0, 1 and 2 in place of 48, 25 and 58, and no ordinary fit. | `migrad-huge-penalty` · [note](root-queue.md#two-additions-huge-values-and-a-gap-in-the-domain) · [example](migrad-nan-guard/gap.cxx) |
| I105 | iminuit | BinnedNLL fits with 1e11 events or more are invalid. File after #1389 is merged. | `multinomial-deviance-small` · [note](iminuit-prepared.md#multinomial-deviance-small) · [patch](patches/iminuit-multinomial-deviance-small.patch) |
| I140 | iminuit | Minuit.scipy does not report a reached call limit, and ignores ncall for lower-case method names and COBYQA. | `scipy-call-limit` · [note](../notes/scipy/wrapper/README.md) |
| P5 | SciPy | leastsq and fsolve hand their own workspace to the user function: a kept array turns to garbage, and a reused output array gives the start point back as a success. | `minpack-copies` · [note](../notes/scipy/compiled-code/README.md) · [patch](../notes/scipy/checklist/patches/minpack-copies.patch) · [checklist](../notes/scipy/checklist/README.md) |
| P6 | SciPy | BFGS and CG step into NaN and stay there: 7 of 20 likelihood fits right, 20 with the patch. | `line-search-nonfinite` · [note](../notes/scipy/minimize/README.md) · [patch](../notes/scipy/checklist/patches/line-search-nonfinite.patch) · [checklist](../notes/scipy/checklist/README.md) |
| P7 | SciPy | SLSQP with bounds takes a wrong step if the gradient is above about 1e4 and reports success: likelihood fits with 1e7 events end far from the minimum. | `slsqp-ldp-scaling` · [note](../notes/scipy/core-methods/README.md) · [patch](../notes/scipy/checklist/patches/slsqp-ldp-scaling.patch) · [checklist](../notes/scipy/checklist/README.md) |
| P8 | SciPy | hess_inv of L-BFGS-B uses its updates in the wrong order after more than maxcor iterations: 177 of 200 fits. | `lbfgsb-hess-inv-order` · [note](../notes/scipy/minimize/README.md) · [patch](../notes/scipy/checklist/patches/lbfgsb-hess-inv-order.patch) · [checklist](../notes/scipy/checklist/README.md) |
| P9 | SciPy | least_squares with dogbox reports success at a point that is not a minimum in 1 to 2 % of problems with limits, none of 24,000 with the patch. | `dogbox-blocked-step` · [note](../notes/scipy/least-squares/README.md) · [patch](../notes/scipy/checklist/patches/dogbox-blocked-step.patch) · [checklist](../notes/scipy/checklist/README.md) |
| P10 | SciPy | Powell with bounds fails for parameters of size 1e-5 or smaller: 174 of 200 wrong. | `powell-bounds-scale` · [note](../notes/scipy/core-methods/README.md) · [patch](../notes/scipy/checklist/patches/powell-bounds-scale.patch) · [checklist](../notes/scipy/checklist/README.md) |
| R33 | ROOT | MINOS fails if the function rises exactly linearly to the target. | `minos-linear-profile` · [note](root-queue.md#minos-linear-profile) · [patch](patches/root-minos-linear-profile.patch) |
| R35 | ROOT | The last wrong call counts, the call limit of the combined minimizer, a safe counter with OpenMP, and documentation. | `call-counts-limits` · [note](root-queue.md#call-counts-limits) · [patch](patches/root-call-counts-limits.patch) |
| R57 | ROOT | FUMILI repeats the same step until the call limit if the function is NaN there. | `fumili-nan-step` · [note](root-queue.md#fumili-nan-step) · [patch](patches/root-fumili-nan-step.patch) |
| R65 | ROOT | MnEigen of an empty covariance writes to address 0, for example after SIMPLEX. | `eigen-empty-covariance` · [note](root-queue.md#eigen-empty-covariance) · [patch](patches/root-eigen-empty-covariance.patch) · [background](../notes/memory-sweep/README.md) |
| R66 | ROOT | MnMinos(fcn, migrad()) and MnContours keep a reference to a temporary minimum and crash on use. | `minos-copy-minimum` · [note](root-queue.md#minos-copy-minimum) · [patch](patches/root-minos-copy-minimum.patch) · [background](../notes/memory-sweep/README.md) |
| R68 | ROOT | The text plot writes outside its line buffer and crashes for values far from zero, NaN or infinity. | `plot-outside-buffer` · [note](root-queue.md#plot-outside-buffer) · [patch](patches/root-plot-outside-buffer.patch) · [background](../notes/memory-sweep/README.md) |
| R69 | ROOT | GetMinosError and Contour read out of bounds for a parameter that was not free in the last fit, and can return errors as valid. | `minos-parameter-check` · [note](root-queue.md#minos-parameter-check) · [patch](patches/root-minos-parameter-check.patch) · [background](../notes/memory-sweep/README.md) |
| R70 | ROOT | Minuit2Minimizer::Scan accepts the index after the last one, and with 0 points starts about 4 billion function calls. | `scan-arguments` · [note](root-queue.md#scan-arguments) · [patch](patches/root-scan-arguments.patch) · [background](../notes/memory-sweep/README.md) |
| R71 | ROOT | DefaultMinimizerAlgo() called first returns an empty name and removes the default Migrad for the whole program. The getters also wrote global strings without a lock. | `minimizer-options-getters` · [note](root-queue.md#minimizer-options-getters) · [patch](patches/root-minimizer-options-getters.patch) · [background](../notes/memory-sweep/README.md) |
| R72 | ROOT | With fewer variables than the function has dimensions, for example two with one name, the function reads behind the vector and the fit can be valid. Afterwards Errors() and the covariance accessors read past the end, and ROOT's fitter calls them. | `missing-variables` · [note](root-queue.md#missing-variables) · [patch](patches/root-missing-variables.patch) · [background](../notes/memory-sweep/README.md) |
| R73 | ROOT | SetCovariance and SetCovarianceDiag read past an input that is too small. | `covariance-size-check` · [note](root-queue.md#covariance-size-check) · [patch](patches/root-covariance-size-check.patch) · [background](../notes/memory-sweep/README.md) |
| R74 | ROOT | SetHessianFunction after SetFCN with an own class writes outside the object, because the cast is not checked. | `checked-fcn-cast` · [note](root-queue.md#checked-fcn-cast) · [patch](patches/root-checked-fcn-cast.patch) · [background](../notes/memory-sweep/README.md) |
| R75 | ROOT | FUMILI with an FCN of the wrong type says "try to use default minimizer" and then crashes. | `fumili-wrong-fcn` · [note](root-queue.md#fumili-wrong-fcn) · [patch](patches/root-fumili-wrong-fcn.patch) · [background](../notes/memory-sweep/README.md) |
| R79 | ROOT | Invert of a matrix with a zero on the diagonal returns NaN and reports success. | `ports-invert-zero-diagonal` · [note](root-queue.md#ports-invert-zero-diagonal) · [patch](patches/root-ports-invert-zero-diagonal.patch) |
| I141 | iminuit | A Hessian given to a SciPy method that ignores it gives errors up to 24 times too large, called accurate; a singular Hessian loses the fit. | `scipy-user-hessian` · [note](../notes/scipy/wrapper/README.md) |
| I142 | iminuit | Minuit.scipy raises an exception for narrow limits, and does not reach a large one-sided limit. | `scipy-limit-margin` · [note](../notes/scipy/wrapper/README.md) |
| I143 | iminuit | jac and hess of a constraint are called with the wrong arguments in Minuit.scipy. | `scipy-constraint-jac` · [note](../notes/scipy/wrapper/README.md) |
| I144 | iminuit | With strategy 0 the step sizes grow by 1.41 with each call of Minuit.scipy for least squares. | `scipy-step-errors` · [note](../notes/scipy/wrapper/README.md) |
| P11 | SciPy | The formula for finite_diff_rel_step is wrong on five pages of the documentation: for a value of 1e-3 the step is 1,000 times smaller than stated. | `doc-finite-diff-rel-step` · [note](../notes/scipy/docs-coverage/README.md) · [patch](../notes/scipy/checklist/patches/doc-finite-diff-rel-step.patch) · [checklist](../notes/scipy/checklist/README.md) |

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| R77 | ROOT | MnLineSearch carries 523 lines of line searches behind a macro that no build sets, and that cannot be set: they include a header that does not exist in ROOT. | `remove-unused-line-searches` · [note](root-queue.md#remove-unused-line-searches) · [patch](patches/root-remove-unused-line-searches.patch) · [background](../notes/modernisation/README.md) |

## Fixed and merged

Newest first in each project.

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| R20 | ROOT | SIMPLEX loses memory in every step: 350 MB in one run with 200 parameters and 200,000 calls. | [#24879](https://github.com/root-project/root/pull/24879) |
| R17 | ROOT | HESSE turned a minimum that had not converged into a valid one. | [#24791](https://github.com/root-project/root/pull/24791) |
| R16 | ROOT | MINOS failed in RooFit if the gradient was computed in parallel. | [#24789](https://github.com/root-project/root/pull/24789) |
| R7 | ROOT | Setting the same limits again moved the start value from 1.5 to 0.01. | [#24773](https://github.com/root-project/root/pull/24773) |
| R5 | ROOT | After a change of units, MINOS returned the full allowed range [0, 4] as a valid interval for [1.4, 1.6]. | [#24753](https://github.com/root-project/root/pull/24753) · [try it](../docs/scaling/photons.html) |
| R4 | ROOT | With limits (0, 1e9) a start value of 1.5 became 953.67. Reported for iminuit in #1106. | [#24707](https://github.com/root-project/root/pull/24707) · [try it](../docs/limits/index.html) |
| R2 | ROOT | A small amplitude next to a one-sided limit was rounded away, and some fits ended valid at a wrong value. | [#24613](https://github.com/root-project/root/pull/24613) · [try it](../docs/transforms/precision.html) |
| I100 | iminuit | Minuit.scipy with all parameters fixed returned a function value of 0, raised, or ended Python on macOS. | [#1404](https://github.com/scikit-hep/iminuit/pull/1404) · [evidence](../patches/iminuit/scipy-all-fixed) |
| I99 | iminuit | has_accurate_covar can be true although the errors are off by up to 41 %. The documentation now says when to call hesse(). | [#1403](https://github.com/scikit-hep/iminuit/pull/1403) · [evidence](../patches/iminuit/jan02-leads) |
| I98 | iminuit | mncontour returns 5 of 17 requested points without a message. | [#1402](https://github.com/scikit-hep/iminuit/pull/1402) · [evidence](../patches/iminuit/jan02-finish) |
| I95 | iminuit | A template fit started with all yields at 0 stays there and is valid. | [#1399](https://github.com/scikit-hep/iminuit/pull/1399) · [evidence](../patches/iminuit/jan02-finish) |
| I87 | iminuit | One outlier far from the peak makes the gradient of an unbinned fit NaN, and the fit fails. | [#1391](https://github.com/scikit-hep/iminuit/pull/1391) · [evidence](../patches/iminuit/jan01-review) |
| I83 | iminuit | copy.copy(m) shared its values with the original, so a fit of the copy showed old numbers. | [#1387](https://github.com/scikit-hep/iminuit/pull/1387) |
| I82 | iminuit | An interpolated contour that touches a limit raised an error because of rounding. | [#1385](https://github.com/scikit-hep/iminuit/pull/1385) |
| I75 | iminuit | minos() right after simplex() called the function with NaN. It now runs hesse() first. | [#1350](https://github.com/scikit-hep/iminuit/pull/1350) |
| I73 | iminuit | After a change of errordef, MINOS errors of the old definition were still shown. | [#1348](https://github.com/scikit-hep/iminuit/pull/1348) |
| I49 | iminuit | An interpolated contour could leave the limits of a parameter. | [#1312](https://github.com/scikit-hep/iminuit/pull/1312) · [try it](../docs/issues/index.html#smoothing) |
| I45 | iminuit | Fits with Template use analytical gradients for the yields and need fewer calls. | [#1307](https://github.com/scikit-hep/iminuit/pull/1307) |
| I29 | iminuit | hesse() used the old tolerance and error definition to decide whether a fit is valid. | [#1289](https://github.com/scikit-hep/iminuit/pull/1289) |
| I20 | iminuit | hesse() could turn a valid minimum into an invalid one without a message. It now warns. | [#1280](https://github.com/scikit-hep/iminuit/pull/1280) |
| I14 | iminuit | hesse() ignored Minuit.precision if migrad() had not run, and marked wrong errors as valid. | [#1271](https://github.com/scikit-hep/iminuit/pull/1271) |
| S12 | minuit2-rs | A change of units could erase the covariance of a parameter with two limits. | [#70](https://github.com/machine-made/minuit2-rs/pull/70) |
| S7 | minuit2-rs | MINOS called the function outside the limits. | [#59](https://github.com/machine-made/minuit2-rs/pull/59) |
| S4 | minuit2-rs | Second derivatives of parameters with limits left out one term. | [#53](https://github.com/machine-made/minuit2-rs/pull/53) |
| S1 | minuit2-rs | A start value near a two-sided limit was moved. | [#50](https://github.com/machine-made/minuit2-rs/pull/50) |
| R27 | ROOT | RooFit keeps the first MINOS errors of a parameter and ignores later, corrected ones. | [#24886](https://github.com/root-project/root/pull/24886) |
| R26 | ROOT | Weighted one-dimensional unbinned data aborted in programs compiled with assertions. | [#24885](https://github.com/root-project/root/pull/24885) |
| R19 | ROOT | A fixed parameter set outside its limits is shown at the limit, but the function is called with the value outside. | [#24878](https://github.com/root-project/root/pull/24878) |
| R15 | ROOT | HESSE ignored a changed error definition in the ROOT interface, for example after a contour. | [#24784](https://github.com/root-project/root/pull/24784) |
| R14 | ROOT | HESSE returned no errors for a function with a gradient but no second derivatives. | [#24781](https://github.com/root-project/root/pull/24781) |
| R13 | ROOT | MIGRAD left out the calls of its last line search: 13 reported, 24 made. | [#24780](https://github.com/root-project/root/pull/24780) |
| R12 | ROOT | An initial covariance was transformed with the wrong values if a fixed parameter came first. | [#24779](https://github.com/root-project/root/pull/24779) |
| R10 | ROOT | Creating a parameter state from values and a covariance crashed. | [#24776](https://github.com/root-project/root/pull/24776) |
| R9 | ROOT | HESSE read out of bounds if all parameters were fixed. | [#24775](https://github.com/root-project/root/pull/24775) |
| R8 | ROOT | A precision set by the user was lost after the fit, so MINOS and HESSE did not use it. | [#24774](https://github.com/root-project/root/pull/24774) · [side effect on MINOS](../notes/precision.md) |
| R6 | ROOT | The HESSE error of a free parameter depended on a fixed parameter before it in the list. | [#24754](https://github.com/root-project/root/pull/24754) |
| R1 | ROOT | MnScan made 83 function calls and reported one. | [#24612](https://github.com/root-project/root/pull/24612) |
| I127 | iminuit | After Minuit.scipy the counters for gradient and Hessian calls can be wrong: 8 and 80 of 280 fits. After an exception nothing is counted. | [#1407](https://github.com/scikit-hep/iminuit/pull/1407) · [SciPy counts](../notes/scipy-calls/README.md) |
| I121 | iminuit | np.diag(m.covariance)[:2] raises an IndexError. | [#1408](https://github.com/scikit-hep/iminuit/pull/1408) |
| I101 | iminuit | The documentation does not say what the call counters and the call limit of minos() include. | [#1405](https://github.com/scikit-hep/iminuit/pull/1405) · [numbers](../notes/function-calls/README.md) |
| I97 | iminuit | The documentation does not say what errors mean near limits, after a failed MINOS, or after a change of a value. | [#1401](https://github.com/scikit-hep/iminuit/pull/1401) · [evidence](../patches/iminuit/jan02-leads) |
| I94 | iminuit | pdg_format shows wrong rounding or loses signs for unusual errors, for example NaN on one side. | [#1398](https://github.com/scikit-hep/iminuit/pull/1398) · [specification](../patches/iminuit/pdg-format) |
| I93 | iminuit | Templates with a wrong last axis were accepted or gave an IndexError. | [#1397](https://github.com/scikit-hep/iminuit/pull/1397) |
| I92 | iminuit | The gradient of a masked BinnedNLL was wrong or NaN far from the data. | [#1396](https://github.com/scikit-hep/iminuit/pull/1396) |
| I90 | iminuit | A mask that was changed later broke the cost function. | [#1394](https://github.com/scikit-hep/iminuit/pull/1394) |
| I86 | iminuit | On Python 3.14, a type annotation that exists only for type checkers made Minuit fail. | [#1390](https://github.com/scikit-hep/iminuit/pull/1390) |
| I84 | iminuit | A test that keeps MINOS working for functions in single precision. | [#1388](https://github.com/scikit-hep/iminuit/pull/1388) · [background](../notes/precision.md) |
| I80 | iminuit | mncontour(cl=9) failed, and the level for 8 sigma was slightly wrong. | [#1383](https://github.com/scikit-hep/iminuit/pull/1383) |
| I74 | iminuit | An invalid new limit removed the old limits. | [#1349](https://github.com/scikit-hep/iminuit/pull/1349) |
| I70 | iminuit | Three wrong inputs gave errors that did not explain the problem. | [#1345](https://github.com/scikit-hep/iminuit/pull/1345) |
| I58 | iminuit | Importing the notebook widget hid all warnings. | [#1323](https://github.com/scikit-hep/iminuit/pull/1323) |
| I57 | iminuit | Four mistakes of the user ended in a bare AssertionError. They now have clear messages. | [#1322](https://github.com/scikit-hep/iminuit/pull/1322) |
| I50 | iminuit | After a SciPy fit, iminuit called the function outside the limits and did not count the calls. | [#1313](https://github.com/scikit-hep/iminuit/pull/1313) |
| I42 | iminuit | The first slider move after a fit was lost, and range boxes were rounded. | [#1304](https://github.com/scikit-hep/iminuit/pull/1304) |
| I41 | iminuit | Every Qt widget left an open figure behind. | [#1303](https://github.com/scikit-hep/iminuit/pull/1303) |
| I40 | iminuit | minos() with all parameters fixed stopped with an AssertionError. | [#1302](https://github.com/scikit-hep/iminuit/pull/1302) |
| I39 | iminuit | An empty weighted histogram gave NaN, and visualize() ignored the mask. | [#1301](https://github.com/scikit-hep/iminuit/pull/1301) |
| I38 | iminuit | Unknown parameter names and masks of the wrong length gave unclear errors or were ignored. | [#1300](https://github.com/scikit-hep/iminuit/pull/1300) |
| I37 | iminuit | minimize() returned a matrix of ones as inverse Hessian if there was no covariance. | [#1299](https://github.com/scikit-hep/iminuit/pull/1299) |
| I34 | iminuit | nox did not start without a network. | [#1294](https://github.com/scikit-hep/iminuit/pull/1294) |
| I33 | iminuit | pdg_format rounded twice, so the last digit could be wrong. | [#1293](https://github.com/scikit-hep/iminuit/pull/1293) |
| I31 | iminuit | Second derivatives were lost when a minimum was pickled. | [#1291](https://github.com/scikit-hep/iminuit/pull/1291) |
| I30 | iminuit | The sliders of the widgets had a range of ±1 whatever the size of the value. | [#1290](https://github.com/scikit-hep/iminuit/pull/1290) |
| I28 | iminuit | A mistyped attribute on four cost functions was accepted silently. | [#1288](https://github.com/scikit-hep/iminuit/pull/1288) |
| I27 | iminuit | A parameter name such as a<b broke the table in a notebook. | [#1287](https://github.com/scikit-hep/iminuit/pull/1287) |
| I26 | iminuit | **kwargs in a docstring was reported as a parameter. | [#1286](https://github.com/scikit-hep/iminuit/pull/1286) |
| I25 | iminuit | A rejected error of 0 was replaced by a value that ignored the size of the parameter. | [#1285](https://github.com/scikit-hep/iminuit/pull/1285) |
| I24 | iminuit | m.limits = None raised a TypeError. | [#1284](https://github.com/scikit-hep/iminuit/pull/1284) |
| I17 | iminuit | The gradient of ExtendedUnbinnedNLL was zero if the mask selected no events. | [#1277](https://github.com/scikit-hep/iminuit/pull/1277) |
| I16 | iminuit | A mask changed the memory layout of multidimensional data, so models compiled with Numba failed. | [#1276](https://github.com/scikit-hep/iminuit/pull/1276) |
| I15 | iminuit | The Qt widget fitted with the old limits after a limit was changed. | [#1275](https://github.com/scikit-hep/iminuit/pull/1275) |
| I7 | iminuit | Type checkers now see the type hints of iminuit. | [#1264](https://github.com/scikit-hep/iminuit/pull/1264) |
| I5 | iminuit | minimize(..., disp=True) left the print level on for all later fits. | [#1262](https://github.com/scikit-hep/iminuit/pull/1262) |
| I1 | iminuit | A fit with both G2 and a Hessian from the user gave a warning without a reason. | [#1252](https://github.com/scikit-hep/iminuit/pull/1252) |
| S9 | minuit2-rs | Contours changed if a constant was added to the function. | [#61](https://github.com/machine-made/minuit2-rs/pull/61) |
| S8 | minuit2-rs | MINOS failed if the function rises steeply in the first step. | [#60](https://github.com/machine-made/minuit2-rs/pull/60) |
| S6 | minuit2-rs | A small start value at a one-sided limit was lost. | [#58](https://github.com/machine-made/minuit2-rs/pull/58) |
| S5 | minuit2-rs | Gradients in internal coordinates were accepted and used wrongly. | [#54](https://github.com/machine-made/minuit2-rs/pull/54) |
| S2 | minuit2-rs | The numerical gradient used steps below its own minimum. | [#51](https://github.com/machine-made/minuit2-rs/pull/51) |
| R25 | ROOT | The MINOS status of an earlier call is returned if a later call stops early. | [#24884](https://github.com/root-project/root/pull/24884) |
| I103 | iminuit | pdg_format ignored the chosen uncertainty after a lower error of zero. A pull request by a contributor, reviewed here with a follow-up commit. | [#1386](https://github.com/scikit-hep/iminuit/pull/1386) |

<details><summary>Maintenance: tests, documentation, types and tools (52)</summary>

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| R11 | ROOT | The covariance test passed even with a covariance that was wrong by a factor of 10. | [#24778](https://github.com/root-project/root/pull/24778) |
| R3 | ROOT | The standalone example failed to link if it used another C++ standard than the library. | [#24614](https://github.com/root-project/root/pull/24614) |
| I149 | iminuit | The import order in a tutorial notebook makes the formatting service add a commit to every new pull request, or fail. | [#1421](https://github.com/scikit-hep/iminuit/pull/1421) |
| I102 | iminuit | Tell coding agents not to support pickles of older versions. | [#1406](https://github.com/scikit-hep/iminuit/pull/1406) |
| I91 | iminuit | Correct what the strategy does with a user-provided gradient. | [#1395](https://github.com/scikit-hep/iminuit/pull/1395) |
| I88 | iminuit | Add a short AGENTS.md with instructions for coding agents. | [#1392](https://github.com/scikit-hep/iminuit/pull/1392) |
| I81 | iminuit | Cite the version-independent DOI in CITATION.cff. | [#1384](https://github.com/scikit-hep/iminuit/pull/1384) |
| I79 | iminuit | Remove the license headers of pdg_format. | [#1381](https://github.com/scikit-hep/iminuit/pull/1381) |
| I77 | iminuit | Explain the submodule and simplify the setup in the contributor guide. | [#1357](https://github.com/scikit-hep/iminuit/pull/1357) |
| I72 | iminuit | Add return types to the public Python API. | [#1347](https://github.com/scikit-hep/iminuit/pull/1347) |
| I71 | iminuit | Use dict instead of OrderedDict for MErrors. | [#1346](https://github.com/scikit-hep/iminuit/pull/1346) |
| I69 | iminuit | Simplify scan and hesse_failed. | [#1341](https://github.com/scikit-hep/iminuit/pull/1341) |
| I68 | iminuit | Unpickle with public constructors of Minuit2. | [#1340](https://github.com/scikit-hep/iminuit/pull/1340) |
| I67 | iminuit | Remove deprecated names from iminuit.cost. | [#1333](https://github.com/scikit-hep/iminuit/pull/1333) |
| I66 | iminuit | Add type information for the C++ module. | [#1331](https://github.com/scikit-hep/iminuit/pull/1331) |
| I65 | iminuit | Remove outdated information. | [#1330](https://github.com/scikit-hep/iminuit/pull/1330) |
| I64 | iminuit | Fix links, a DOI and typos. | [#1329](https://github.com/scikit-hep/iminuit/pull/1329) |
| I62 | iminuit | Enable the remaining ruff rules except import sorting. | [#1327](https://github.com/scikit-hep/iminuit/pull/1327) |
| I61 | iminuit | Pass ty and Pyrefly, and run both in pre-commit. | [#1326](https://github.com/scikit-hep/iminuit/pull/1326) |
| I60 | iminuit | Use the scoped QFrame enum and pass the figure size as two numbers. | [#1325](https://github.com/scikit-hep/iminuit/pull/1325) |
| I59 | iminuit | Enable the ruff SIM rules. | [#1324](https://github.com/scikit-hep/iminuit/pull/1324) |
| I56 | iminuit | Fix the two errors reported by mypy 2.5. | [#1321](https://github.com/scikit-hep/iminuit/pull/1321) |
| I55 | iminuit | Sort __all__ and __slots__, explain two ruff rules left out. | [#1320](https://github.com/scikit-hep/iminuit/pull/1320) |
| I54 | iminuit | Correct two annotations that ty reports. | [#1319](https://github.com/scikit-hep/iminuit/pull/1319) |
| I53 | iminuit | Remove 39 type: ignore comments that mypy no longer needs. | [#1318](https://github.com/scikit-hep/iminuit/pull/1318) |
| I52 | iminuit | Remove code for matplotlib < 3.5 and a commented-out MnScan call. | [#1317](https://github.com/scikit-hep/iminuit/pull/1317) |
| I51 | iminuit | Fail on Sphinx warnings and use a smaller build environment. | [#1316](https://github.com/scikit-hep/iminuit/pull/1316) |
| I48 | iminuit | Expand the list of projects using iminuit. | [#1310](https://github.com/scikit-hep/iminuit/pull/1310) |
| I47 | iminuit | Fit a JAX pytree with a flat parameter vector. | [#1309](https://github.com/scikit-hep/iminuit/pull/1309) |
| I46 | iminuit | Draft the changelog for the next iminuit release. | [#1308](https://github.com/scikit-hep/iminuit/pull/1308) |
| I44 | iminuit | Reach and enforce 100% Python statement coverage. | [#1306](https://github.com/scikit-hep/iminuit/pull/1306) |
| I43 | iminuit | Remove deprecated util.propagate, util.make_func_code and nbins. | [#1305](https://github.com/scikit-hep/iminuit/pull/1305) |
| I36 | iminuit | Build without isolation so that editors find the C++ headers. | [#1298](https://github.com/scikit-hep/iminuit/pull/1298) |
| I35 | iminuit | Move the coverage settings into pyproject.toml. | [#1295](https://github.com/scikit-hep/iminuit/pull/1295) |
| I32 | iminuit | Move module hiding from the package into the tests. | [#1292](https://github.com/scikit-hep/iminuit/pull/1292) |
| I23 | iminuit | Show how to use an own integration rule in a binned fit. | [#1283](https://github.com/scikit-hep/iminuit/pull/1283) |
| I22 | iminuit | Count only the gradient calls made by MINOS. | [#1282](https://github.com/scikit-hep/iminuit/pull/1282) |
| I21 | iminuit | Repair four tests that could not fail. | [#1281](https://github.com/scikit-hep/iminuit/pull/1281) |
| I19 | iminuit | Say that migrad searches locally and how it retries. | [#1279](https://github.com/scikit-hep/iminuit/pull/1279) |
| I18 | iminuit | Avoid a directory race and restore patched modules. | [#1278](https://github.com/scikit-hep/iminuit/pull/1278) |
| I13 | iminuit | Hessian without G2 at negative curvature. | [#1270](https://github.com/scikit-hep/iminuit/pull/1270) |
| I12 | iminuit | Delete leftovers of the ROOT submodule. | [#1269](https://github.com/scikit-hep/iminuit/pull/1269) |
| I11 | iminuit | Remove mold and let uv install Python. | [#1268](https://github.com/scikit-hep/iminuit/pull/1268) |
| I9 | iminuit | Remove unused code and redundant asserts. | [#1266](https://github.com/scikit-hep/iminuit/pull/1266) |
| I8 | iminuit | Remove outdated TODO in FCN::Hessian. | [#1265](https://github.com/scikit-hep/iminuit/pull/1265) |
| I6 | iminuit | Enable more ruff rules. | [#1263](https://github.com/scikit-hep/iminuit/pull/1263) |
| I4 | iminuit | Drop Python 3.10, require 3.11+. | [#1261](https://github.com/scikit-hep/iminuit/pull/1261) |
| I3 | iminuit | Use the same likelihood for the JAX fit and derivatives. | [#1254](https://github.com/scikit-hep/iminuit/pull/1254) |
| I2 | iminuit | Include the Minuit2 license files in wheels. | [#1253](https://github.com/scikit-hep/iminuit/pull/1253) |
| S11 | minuit2-rs | Allow the comparison reports with ROOT in another folder. | [#69](https://github.com/machine-made/minuit2-rs/pull/69) |
| S10 | minuit2-rs | Update PyO3 and rust-numpy to 0.30. | [#68](https://github.com/machine-made/minuit2-rs/pull/68) |
| S3 | minuit2-rs | Say what the tolerance of MnMinos covers. | [#52](https://github.com/machine-made/minuit2-rs/pull/52) |

</details>

## Not pursued, replaced or on hold

Dropped or waiting, for the reason given.

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| R82 | ROOT | If the function returns infinity outside the range of the model, MIGRAD calls it with NaN parameters: 548 calls in place of 159 in an example, and a lost fit if the model raises an error for NaN. Now part of R32, as one change for NaN and infinity. | [note](root-queue.md#migrad-nan-guard) · [example](../notes/fitbenchmarking/inf_cost.py) |
| I114 | iminuit | Give Minuit2 infinity instead of NaN. The step back in Minuit2 (R32) finds more minima with fewer calls. | [why](../notes/experiments.md#nan) |
| I116 | iminuit | Reset the HESSE step after a SciPy fit. It gains 216 fits and loses 186. | [why](../notes/experiments.md#scipy) |
| I154 | iminuit | Run FUMILI first and MIGRAD after it for sums over data points. Tested on 5,087 fits against a rule written before the run: 85.0 % solved in place of 80.1 %, with 0.43 times the calls, but 207 of the 4,077 fits that MIGRAD solves are lost, and 164 of them end valid at a wrong place. Most of the gain are early stops of MIGRAD, which a second call of MIGRAD also cures without a loss. | [note](../notes/fumili-then-migrad/README.md) |
| R50 | ROOT | Retry MIGRAD or MINOS at the limit of the machine precision. It accepts points 50 error definitions above the minimum. | [why](../notes/experiments.md#machine-limit) |
| R51 | ROOT | Check inwards or retry when a fit stops at a limit. It rescues some fits and loses others. | [why](../notes/experiments.md#limits) |
| R52 | ROOT | Other step sizes for HESSE and another angle for limits. Good fits are lost. | [why](../notes/experiments.md#hesse-steps) |
| R53 | ROOT | Restart or correct two-parameter contours. New contours can follow the wrong minimum. | [why](../notes/experiments.md#contours) |
| R54 | ROOT | Keep any small positive curvature in one-parameter fits. Two other smooth functions then fail. | [why](../notes/experiments.md#units) |
| R55 | ROOT | Let HESSE decide again whether the minimum is valid. Half of the promotions were wrong. | [why](../notes/experiments.md#hesse-status) |
| I104 | iminuit | Count the calls of Minuit.scipy in wrappers with a lock. Replaced by the simpler I127. | `scipy-call-counts` · [patch](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-scipy-call-counts.patch) |
| I106 | iminuit | Look up names of string annotations in the module of the user. On hold: I124 does nearly the same with the standard library. | `string-annotations-namespace` · [patch](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-string-annotations-namespace.patch) |
| I109 | iminuit | Pass on Ctrl-C and errors that happen while Minuit2 prints. Replaced by the simpler I129. | `print-errors-raise` · [patch](https://github.com/cdeil/minuit-checks/blob/6b2c091/contributions/patches/iminuit-print-errors-raise.patch) |
| I115 | iminuit | Keep NormalConstraint finite for errors below 1e-19 or above 1e19 in single precision. Too rare. | [why](../notes/experiments.md#cost-functions) |
| I117 | iminuit | Return partial contours as open lines. This would stop 94 drawings that are mostly right. | [why](../notes/experiments.md#contours) |
| I119 | iminuit | Hide the NumPy warning for a negative density. The warning is useful. | [why](../notes/experiments.md#cost-functions) |
| I120 | iminuit | Six more changes of cost functions for extreme scales and empty input. | [why](../notes/experiments.md#cost-functions) |
| I126 | iminuit | First prototype of FUMILI for iminuit. Replaced by the five steps I131 to I135. | `fumili` · [note](../notes/fumili.md) |
| I130 | iminuit | Print the messages and also send them to the logger. Replaced by I137, which has one path for both. | `minuit2-logging` · [background](../notes/messages/README.md#proposal-for-iminuit) |
| I131 | iminuit | All Poisson costs use one accurate function, tested against 60 digits. Not pursued: #1389 fixes the accuracy at a third of the cost, and the steps to FUMILI no longer need it. | `poisson-kernel` · [note](../notes/fumili.md#are-the-cost-functions-robust-enough) |
| I139 | iminuit | A callback for messages on the Minuit object. A lambda makes the object impossible to pickle, and a copy calls the callback of the original. | `minuit2-message-callback` · [background](../notes/messages/README.md#proposal-for-iminuit) |

| ID | Project | What goes wrong for a user, or what changes | Link |
|---|---|---|---|
| I10 | iminuit | Let editors find the pybind11 headers. | [#1267](https://github.com/scikit-hep/iminuit/pull/1267) |
| I76 | iminuit | Use absolute imports, so that ty accepts the lazy import lists. | [#1356](https://github.com/scikit-hep/iminuit/pull/1356) |
