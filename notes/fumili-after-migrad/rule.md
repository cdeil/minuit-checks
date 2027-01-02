# Decision rule, written before the run (2 January 2027, 20:46)

Question: MIGRAD reports a valid fit with a covariance that is not accurate. Two of three such fits are wrong, and
Gauss-Newton ends lower in most fits that MIGRAD stops early. Does it help to run FUMILI from the end point of such a
fit, and to keep its result only if it ends lower?

Fits: the main set of the run "FUMILI first, then MIGRAD" (5,087 fits), same starts, limits and call limits, no gradient,
Minuit2 with the four FUMILI fixes.

Candidates, both after MIGRAD at strategy 1 with the retries of iminuit:
 C. if MIGRAD is valid and its covariance is not accurate: FUMILI at strategy 1 from the values and errors of MIGRAD.
 D. the same, also if MIGRAD is not valid.
The result of FUMILI is kept if its function value is lower than that of MIGRAD, else the result of MIGRAD stays as it is.
Controls with the same two conditions: a second MIGRAD in place of FUMILI, kept by the same test.

Solved, gained and lost as in the first run. A candidate is an improvement only if, on all 5,087 fits,
 1. it loses none of the fits that MIGRAD solves (it keeps the lower value, so a loss would be an error of the harness),
 2. it gains at least twice as many fits as its control, and a two-sided sign test over problems has p < 0.01
    (a problem counts once, with the sign of gained minus lost over all its starts),
 3. the number of valid but not solved fits does not rise,
 4. the sum of all calls is at most 10 % above that of MIGRAD alone.
Reported in any case: how many of the fits that were right before get another valid flag, the errors against
MIGRAD plus HESSE, and the calls of the second stage.

# Second run, rule written at 21:23 after the first one, before it starts

The first run: candidate C gains 185 fits and loses none (control 4, a second MIGRAD on all fits 59), valid but not
solved 613 in place of 819. It fails condition 4: the calls are 16.3 % above MIGRAD alone. 56 % of the extra calls are
52 FUMILI runs that reach the call limit of the harness. And 6 fits that were right and valid are right and not valid
after it, because a lower result was kept from a FUMILI that is not valid.

Candidates C2 and D2, as C and D with two changes: FUMILI runs with its own default call limit (200 + 100 n + 5 n^2),
as a user gets it from fumili(), and its result is kept only if it is valid and lower.
The same four conditions, with the numbers of the first run for the controls. In addition:
 5. no fit that is valid after MIGRAD is not valid after the second stage.
No further variant will be judged on these fits.
