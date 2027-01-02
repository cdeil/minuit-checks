# Decision rule, written before the run (2 January 2027, 20:53)

Question: a valid MIGRAD fit with a covariance that is not accurate is wrong in two of three cases. Is the reason a
negative direction of the second derivatives, which means that the end point is not a minimum, and does a step along
that direction help?

Fits: the main set of the run "FUMILI first, then MIGRAD" (5,087 fits), same starts, limits and call limits, no gradient.

Method E, a prototype in Python: after MIGRAD at strategy 1, if the fit is valid and not accurate, measure the second
derivatives with differences (steps of 0.3 errors). If the lowest eigenvalue of the scaled matrix is below -0.001,
search along that direction both ways with doubled steps, start MIGRAD again from the lowest point, and keep the new
result if it is lower. Variant "!": also if MIGRAD is not valid.

First, without a rule: how many of the not accurate fits have a negative direction, by class (right, early, other).

E is worth a patch in Minuit2 only if, on all 5,087 fits,
 1. it loses none of the fits that MIGRAD solves,
 2. it gains at least twice as many fits as a second MIGRAD under the same condition (32 for not accurate fits),
    and a two-sided sign test over problems has p < 0.01,
 3. the number of valid but not solved fits does not rise,
 4. the sum of all calls is at most 10 % above that of MIGRAD alone.
The steps of 0.3 errors, the threshold of -0.001 and the doubling are first guesses. They are not tuned on these fits.

Changed after a test of the harness with every 97th fit of the corpus (6 fits with a second stage), before the full run:
two fits had a negative direction and no gain along it, because the errors of such a fit can be far too large for a
difference. Each step is now divided by 10, up to 8 times, until the second difference is at most 1 in size.
