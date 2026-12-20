# MINUIT review queue

For review only. Each proposal includes its target revision, reproducer and checks. Several are alternatives. Applying every diff together would change unrelated algorithms.

## Start here

1. **ROOT [#24707](root/two-sided/).** Review the [1% formula switch and sine test](root/two-sided/band.md) first. Both affected RooFit test files pass unchanged on Linux. Some fits still change relative to the parent. The 1% sets the threshold for switching formulas. The starting rule stays the same.
2. **Small independent corrections.** [Restore the actual call count](root/boundary/calls.patch), [reapply limits in physical units](root/state/) and [preserve Rust covariance under unit changes](minuit2-rs/limits/). Each has a failing example and can be reviewed independently of the search algorithm.
3. **Intervals and wrappers.** Review [ROOT MINOS](root/minos/) with the [photon example](https://christophdeil.com/minuit-checks/scaling/photons.html), then [iminuit’s SciPy probes](iminuit/scipy/probes.md) and [Gammapy’s profile units](gammapy/). Keep model units explicit. [Automatic scaling can lose good fits](iminuit/scaling/).
4. **Hold search changes.** [Retrying and probing inwards](root/boundary/strategy.md) recovered many fits and lost some. [Changing HESSE steps](root/hesse/) also loses good fits. [Questioning the accuracy flag](root/hesse/resolution.md) preserves numerical results but changes downstream expectations.

[Why precision matters](https://christophdeil.com/minuit-checks/transforms/precision.html) · [Watch a wrong minimum](https://christophdeil.com/minuit-checks/transforms/turn.html) · [Compare solvers](https://christophdeil.com/minuit-checks/transforms/maps.html)

## All topics

| Project | Problem | Review |
|---|---|---|
| ROOT C++ | MIGRAD stops at 3 instead of 1.5. A separate last search reports 13 of 24 calls. | [Replay](https://christophdeil.com/minuit-checks/transforms/turn.html) · [Inward check and call count](root/boundary/) |
| ROOT C++ | Two Gaussian fits agree at −2.47. Both should find 0.0075. | [Distance estimate, recovery and stronger RooFit tests](root/edm/) |
| ROOT C++ | MINOS reports [0, 4] as valid for [1.4, 1.6] in small units. At the exact limit a zero step loses its direction. | [Two fixes and a photon-counting example](root/minos/) |
| ROOT C++ | HESSE moves the requested point. MIGRAD and HESSE need separate policies. | [What #24707 fixes](root/two-sided/) · [RooFit and Intel test fixes](root/two-sided/ci.md) |
| ROOT C++ | Is double enough? What about simpler curves or a bounded solver? | [WebAssembly, Mac and Linux comparison](../checks/maps/) |
| ROOT C++ | Error 0.55 instead of 1 after the centre fix. | [HESSE experiment · hold due to search regressions](root/hesse/) |
| ROOT C++ | Measuring the angle from one end helps there. What happens at the other end? | [15,920 fits per method · experimental](root/coordinates/) |
| ROOT C++ | In large units MIGRAD can declare success 12σ from the answer. | [Two changes and 2,160 comparison fits](root/scaling/) |
| ROOT C++ | Setting [0, 4] twice moves 1.5 to 0.01. Two direct HESSE calls can lose an error. | [Three small fixes](root/state/) |
| ROOT C++ | A test passes even with a tenfold covariance error. | [Covariance tests and fixes](root/covariance/) |
| ROOT C++ | 24 of 64 contour points miss on a circle. | [A correction with a wider comparison](root/contours/) |
| iminuit | Should iminuit choose the scale? | [FAQ and 1,440 correlated fits per choice](iminuit/scaling/) |
| iminuit | A documentation build can wait for an interactive Qt window. | [Display the example source](iminuit/docs/) |
| iminuit | An extra evaluation after Nelder-Mead can exceed a limit and go uncounted. | [Bound and count the derivative probes](iminuit/scipy/probes.md) |
| iminuit | The SciPy adapter can reverse tiny bounds or seed HESSE with an enormous step. | [Two changes and 2,016 trials per variant](iminuit/scipy/) |
| iminuit | Joining partial contours or smoothing past a bound can draw an invalid region. | [Two independent fixes](iminuit/contours/) |
| Gammapy | A constant cost gives an all-NaN covariance labelled successful. | [Check for a missing covariance](gammapy/#missing-covariance) |
| Gammapy | A signed scale can reverse bounds. A log fit reports success at 0.0016 instead of 1.5. | [Two proposals and 2,040 checks](gammapy/scaling.md) |
| Gammapy | Nonlinear parameters can produce intervals and contours in transformed units. | [Six regressions and a patch](gammapy/) · [when scaling helps](../checks/scaling/) |
| minuit2-rs | Changing units can erase a covariance even at the midpoint. | [Independent fix and separate angle experiments](minuit2-rs/limits/) |
| minuit2-rs | MINOS can call the model below its lower limit and report −2.28 when x ≥ −0.25. | [Bounded profile search and two grids](minuit2-rs/minos/) |
| minuit2-rs | The exact checker reports 0/15 on the released code. | [#67 · separate exact snapshots](minuit2-rs/baseline/) |
| minuit2-rs | A line in the astronomy example can miss a model prediction by 92.59 m/s. | [#64 · plot fitted predictions at observation times](minuit2-rs/astronomy/) |

## Check the patches

Run [`patches/check.sh`](check.sh) with the parent directory of local ROOT, iminuit, Gammapy and minuit2-rs clones (default `~/code/oss`). It needs the pinned commits, including [ROOT #24707](https://github.com/root-project/root/pull/24707) and [minuit2-rs #64](https://github.com/machine-made/minuit2-rs/pull/64). It verifies clean application to temporary archives and leaves the clones untouched. Follow the individual notes for builds, tests and patch ordering.

[Try the limits example](https://christophdeil.com/minuit-checks/transforms/) · [Issue demonstrations](https://christophdeil.com/minuit-checks/issues/) · [Architecture](https://christophdeil.com/minuit-checks/architecture/)
