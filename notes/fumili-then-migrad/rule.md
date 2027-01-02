# Decision rule, written before any fit was run

Main set: all fits that are a sum of squares or a binned Poisson likelihood that `least_squares` can also do:
548 fits of the corpus (all its starts, with and without limits) and the published least-squares problems with up to
24 parameters (published start and the start moved by up to 20 % of the existing benchmark), no gradient given.
Plus 5 shifted starts for each corpus start and for each published start: every parameter moved by a uniform random
number in +-10 % of its start value, or of its start step (0.1) if the start value is 0, fixed seed, clipped to the limits.
Side set, reported apart: unbinned likelihoods and templates of the corpus.

Solved: |value - best known| < 0.01, whatever the method says. The best known value is lowered if any run finds less.
"Gained": the method solves the fit and MIGRAD (strategy 1) does not. "Lost": the reverse.

Two candidates are judged, both with the four FUMILI patches:
 A. always: FUMILI without HESSE (strategy 0), then MIGRAD strategy 1 from its state (values and covariance).
 B. if needed: FUMILI at strategy 1 (with HESSE if valid), MIGRAD strategy 1 only if FUMILI is not valid.
The control, MIGRAD twice, is judged by the same rule. Other variants (strategy of FUMILI, MIGRAD started without the
covariance) are reported but not judged.

A candidate is an improvement only if, on the pooled main set (benchmark starts and shifted starts),
 1. lost <= 1 % of the fits that MIGRAD solves,
 2. gained > lost, and a two-sided sign test over problems has p < 0.01. A problem counts once, with the sign of
    gained - lost over all its starts, with and without limits; zero is left out. The same problem in two collections
    is one problem.
 3. the number of valid but not solved fits is not larger than for MIGRAD,
 4. the median of calls / calls of MIGRAD over the fits that both solve is <= 1.
Calls are model evaluations counted by the harness, also those for derivatives and HESSE inside the method. All stages
of a sequence share one limit of 2000 + 1000 n calls and 20 s (10 s for the published problems).

Added after a test of the harness with every 97th fit, before the full run: in 3 of 39 test fits FUMILI used the whole
shared limit and left no calls for MIGRAD. The variants f0>M and f1?M give FUMILI its own default limit
(200 + 100 n + 5 n^2 calls) instead. They are reported next to A and B, the verdict is still on A and B.
