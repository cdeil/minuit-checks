# Decision rule, written before the run (2 January 2027, 20:30)

Question: can MIGRAD see from its own steps that it stops too early? PORT compares the real with the predicted
decrease before it accepts a minimum. MIGRAD does not.

Fits: the main set of the run "FUMILI first, then MIGRAD" (5,087 fits), MIGRAD at strategy 1, same starts, same limits.
The states of the last MIGRAD call are recorded: function value F, estimated distance EDM, calls, for every iteration.

Classes, as in that run:
- right: valid and less than 0.01 above the best known minimum,
- early: valid, 0.01 or more above it, and a strict fit from the end point goes down by 0.01 or more,
- other minimum: valid, 0.01 or more above the best, and a strict fit from there does not go down by 0.01.
Only right against early is judged. A local test cannot see another minimum; it is reported.

Scores, fixed before the run. k is the last state, states with an unchanged F are joined:
- S1 = (F[k-1] - F[k]) / EDM[k-1]: the last step, real against predicted decrease.
- S2 = max over the last 5 states i < k of (F[i] - F[k]) / EDM[i]: how much more the fit went down than its EDM said.
- S3 = EDM[k] * max(S2, 1): the remaining decrease, if the EDM is as wrong as it was in the last steps.
- S4 = EDM[k] alone, as the baseline. A score is only of use if it is clearly better than S4.
- S5 = EDM[k] / (goal of the EDM): 1 means the fit just passed.

Problems are split in two halves by a hash of the problem name (crc32 of the name, even and odd). The threshold of each
score is chosen on the even half: the one that flags most early fits while it flags at most 2 % of the right fits.
It is then applied to the odd half without change.

A score "separates" if, on the odd half, it flags at least 50 % of the early fits and at most 3 % of the right fits,
and it flags at least 1.5 times as many early fits as S4 does at its own threshold.
If a score separates, the next step is a patch in Minuit2 that calls HESSE and goes on when the score is above the
threshold, with its own test on gained and lost fits. If none separates, the idea is dropped and that is the result.
Reported in any case: the area under the curve for each score, and how many fits of the class "other minimum" are flagged.
