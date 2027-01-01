# Wrong errors from HESSE if the first step is a guess

After a fit with a SciPy minimizer, iminuit calls HESSE for the errors. They are off by 0.5 to 5 %, for the Rosenbrock function by 39 %, and are called accurate. After MIGRAD they are right.

## Cause

HESSE chooses steps 32 times larger than those of MIGRAD's gradient. The mixed derivatives use a one-sided formula with an error proportional to the step. After MIGRAD this does not show: HESSE starts with the small steps of the gradient, sees no change of the second derivative, and keeps them. After SciPy the first step is a guess, and HESSE goes to its own step or stops even earlier.

## Change in Minuit2

Two lines, [patch with test](../../contributions/patches/root-hesse-first-step.patch) for ROOT `5a24534344`: steps two times those of the gradient, and a faster reduction of a first step that is too large.

| Largest error deviation | Now | HESSE twice | Change in Minuit2 |
|---|---:|---:|---:|
| exponential, 3 parameters | 0.9 % | 0.01 % | 0.03 % |
| peak on background, 5 parameters | 4.7 % | 0.01 % | 0.05 % |
| Rosenbrock function | 39 % | 0.07 % | 1.0 % |
| Calls for the peak, Nelder-Mead | 451 | 482 | 447 |

On 87,544 stress fits after SciPy, macOS arm64 (Linux x86-64 in brackets):

| | More fits right within 2 % | Fewer | Calls per fit |
|---|---:|---:|---:|
| HESSE twice | 18,270 (18,553) | 34 (34) | +14.6 |
| Change in Minuit2 | 16,862 (16,995) | 40 (40) | -1.2 |

- MIGRAD: 216,000 of 216,000 fits are identical, on both systems.
- One more HESSE after MIGRAD, against exact errors: 1,088 more fits right, 1 fewer (Linux 1,057 and 0).
- Large constant of 1e4 in the function: 199 of 200 fits right, before 15.
- **Worse:** single precision functions that do not set the precision. With noise of 1e-7, 61 of 200 second HESSE calls after MIGRAD are right, before 197. With the precision set nothing is lost.

## Tried and dropped

- Another first step or second derivative from the wrapper: gains up to 5,290 fits and loses at least 153. HESSE leaves a good step if the second derivative from SciPy is not within 5 %.
- No limit for the reduction of the step: gains more on these fits, but fails for exponential functions with a first step of 1000 standard deviations.
- Stopping rules alone: Rosenbrock stays at 39 %.

## Scripts

Run them with two builds of iminuit, without and with the patch. They were run with SciPy 1.18.1.

- `errors.py`: seven problems and eight methods, before and after one more `hesse()`. Uses `problems.py`.
- `peak.py`: extended likelihood with a peak, 300 to 300,000 events.
- `noise.py`: noise and large constants.
- `steps.py`: one HESSE at the exact minimum, first steps from 1e-6 to 1e8 standard deviations.
- `after_fit.py <validation folder> base hesse-first-step`: HESSE after MIGRAD and SIMPLEX. Run it in the scratch directory of `check.sh`.

## The central formula, as an alternative

Minuit2 already has an option to compute the mixed derivatives with a central formula (`MnStrategy::SetHessianCentralFDMixedDerivatives`, off by default, three more calls for each pair of parameters). Script: `central_formula.py`, run with a build of iminuit that exposes the option. 200 fits each, two parameters, number with errors right within 2 %, for a constant of 0, 10, 100 and 10,000 in the function.

| After Nelder-Mead | Noise 0 | Noise 1e-8 | Noise 1e-7 |
|---|---|---|---|
| today | 199, 199, 199, 15 | 199, 199, 199, 15 | 199, 199, 199, 6 |
| central formula | 200, 200, 200, 28 | 200, 200, 200, 28 | 200, 200, 200, 10 |
| smaller steps (the patch) | 188, 179, 176, 171 | 188, 179, 176, 171 | 39, 7, 14, 1 |

- The central formula repairs the Rosenbrock example (0.9997 for an exact 1) and keeps functions with single-precision noise right.
- It does not help if the function has a large constant, because then HESSE's steps are about one standard deviation and the diagonal elements are wrong too. Most likelihoods are of this kind.
- For 10 parameters it adds 135 calls to each HESSE.

So there is no choice that wins everywhere: small steps are right for functions in double precision and wrong for noisy ones, unless the precision is declared.
