# MINUIT review queue

Candidate changes for review. Each link gives the upstream revision, a small example and verification instructions. No changes here have been sent upstream as part of this review.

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
| minuit2-rs | MINOS can call the model below its lower limit and report −2.28 when x ≥ −0.25. | [Bounded profile search and two grids](minuit2-rs/minos/) |
| minuit2-rs | The exact checker reports 0/15 on the released code. | [#67 · separate exact snapshots](minuit2-rs/baseline/) |
| minuit2-rs | A line in the astronomy example can miss a model prediction by 92.59 m/s. | [#64 · plot fitted predictions at observation times](minuit2-rs/astronomy/) |

[Try the limits example](https://christophdeil.com/minuit-checks/transforms/) · [Issue demonstrations](https://christophdeil.com/minuit-checks/issues/) · [Architecture](https://christophdeil.com/minuit-checks/architecture/)
