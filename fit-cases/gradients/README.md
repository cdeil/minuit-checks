# Eight objective calls to check a gradient

[Short example](../../skills/iminuit/references/gradients.md) · [Wrong-gradient fit](strategy-witness.py) · [Controlled experiment](study.py) · [Proposed documentation](strategy-gradient.patch)

A valid fit can accept an incorrect gradient. On a new model compare the gradient along two directions with a finite difference at two step sizes. Use **a feasible point with measurable slopes**. Starting at the correct answer hides many mistakes.

## A fit with zero EDM

Use `f(x,y) = (x−3)⁴ + 5(y+1)²`, start at `(1,1)` and run a single MIGRAD attempt at strategy 1. In iminuit 2.34.0 the following results agree on macOS arm64 and Linux x86-64. The attainable minimum is zero. The counts exclude the subsequent diagnostic.

| Gradient | Valid | Accurate covariance flag | FCN | EDM | FCN / gradient calls |
|---|---|---|---:|---:|---:|
| Analytic derivative | Yes | Yes | 0.0000943851 | 0.0000772656 | 48 / 6 |
| Always return (0,0) | Yes | Yes | 0.0121379 | 0 | 54 / 3 |

At the start the directional derivative along `(0.3,−0.5)` is −19.6. At the second result it is still about 0.00959. The [witness](strategy-witness.py) checks the derivatives at the start. It prints the optimizer result so future improvements can change it.

## Detection rates

Take all [141 classic](../classic/) and [69 bounded](../bounded/) starts, with 1 to 100 parameters. Draw two scaled independent normal directions under each of four seeds. The table counts trials with at least one discrepancy. The reference column uses a supplied feasible solution when available. The final column uses a feasible, valid single MIGRAD fit made with the correct gradient. Platform pairs give macOS then Linux. Some Mac fits land slightly [outside the box](../generalization/README.md#which-limits-fail) and are excluded from the final column. These correlated trials measure the behavior on this set.

| Gradient provided to the check | At the start | At a reference point | At a valid fit |
|---|---:|---:|---:|
| Correct | 0 / 840 | 0 / 696 | 1 / 808 · 2 / 816 |
| Multiply by two | 824 / 840 | 156 / 696 | 796 / 808 · 804 / 816 |
| Halve one selected component | 814 / 840 | 75 / 696 | 759 / 808 · 768 / 816 |
| Cycle free components | 692 / 720 | 132 / 600 | 668 / 688 · 675 / 696 |
| Omit log scale in Gaussian likelihood | 36 / 36 | 36 / 36 | 36 / 36 on each |
| Add 0.01 in one scaled coordinate | 694 / 840 | 692 / 696 | 802 / 808 · 810 / 816 |

All 16 undetected doubled gradients at the start were exactly unchanged. All 28 undetected permutations also left the gradient unchanged. **Two changed gradients escaped** the halved-component check at the start. For the correct derivative the result was inconclusive in 16 of 840 starts and 540 of 696 reference trials. The few false alarms at valid fits were all on the 100-dimensional Griewank problem near its minimum. Rechecking with 16 times the original scale removed these flags. Requiring confirmation at both scales also missed some real errors.

## Procedure and failure cases

- [Sample](probe.py) in the external coordinates passed to the FCN. Scale each component by the initial step, capped at a quarter of a finite interval width. Normalize the random draws by the largest free component before scaling. Keep fixed coordinates fixed. Near a limit, turn the affected components inward and use a three-point one-sided estimate. The objective must be defined along the entire stencil.
- Use `h = eps**(1/3)` and `h/2`, starting from the effective precision. Compare the projected derivative with the slope in the direction actually represented after rounding. The [test](probe.py) allows a relative discrepancy of `1e-4`, twice the change in residual across steps and an estimate of FCN roundoff or absolute noise. Report low signal as unresolved. These are heuristics.
- Two directions require up to eight FCN calls and one gradient, irrespective of dimension. The experiment reuses the same objective samples across gradient variants. A single-step relative-only comparison flags 14 correct starts and 450 correct reference points. Including the FCN-magnitude allowance reduces those counts to 0 and 291. Both step sizes together give 0 and 0.
- With a small additive bias at starts, one, two and four normal directions catch 636, 694 and 702 errors out of 840. A full axis sweep can cost 400 objective calls at 100 parameters. Check a suspicious coordinate directly. With equal and opposite errors at two lower limits, inward random signs always cancel the error. A continuous normal direction detects it on all 128 seeds.
- On a quadratic with scales from `1e-6` to `1e6`, adding a constant `1e4` before rounding the objective to float32 leaves all 48 correct start comparisons unresolved and hides 42 of 48 doubled gradients. [Additional examples](investigate.py) show cancellation *within* the FCN, where output magnitude alone underestimates roundoff. No derivative comparison can detect an omitted term shared by the objective and gradient.

## What strategy controls

At iminuit `27c13b6c` the strategy documentation says that level 1 checks a user gradient numerically. In the bundled Minuit2 `035820a7` the old numerical comparison in `MnSeedGenerator.cxx` is commented out. A numerical seed and the diagnostic printing in `MnHesse.cxx` do not guarantee that the supplied derivative agrees with the objective.

`VariableMetricBuilder.cxx` compares the covariance change estimate to `HessianRecomputeThreshold()` after a search pass. The standard levels skip this recomputation at 0, trigger it for `Dcovar > 0.05` at 1 and request it on completed passes at 2. At 2 an initial Hessian may also be computed. Automatic retries in `Minuit.migrad` use strategy 2. The [two-file change](strategy-gradient.patch) updates the property and FAQ and adds an executable example. There is no change to the optimizer.

## Reproduce

From the repository root with Python 3.14, NumPy 2.5.5, SciPy 1.18.1, iminuit 2.34.0 and pytest installed, run

```sh
python -m pytest -q fit-cases/gradients
python fit-cases/gradients/strategy-witness.py
out=${MINUIT_CHECKS_DATA:-$HOME/data/minuit-checks}/tasks/gradients
PYTHON=python bash fit-cases/gradients/run.sh "$out"
cat "$out"/{summary,witnesses}.txt
```

`results.csv` records each probe including unchanged mutations, point type, unresolved results, inward directions and true FCN call counts. `fits.csv` and `native.csv` contain the optimizer controls. [Tests](test_gradient_probe.py) cover counters, active limits, fixed coordinates, cancellation, resolution and infeasible inputs. The Mac CSV files reproduced byte for byte in a separate run. All ten probe tests passed on each platform.

The documentation patch matches local branch `strategy-gradient`, commit `0751e729` on `27c13b6c`. With its original Minuit2 submodule, build and install a fresh wheel as in the [iminuit checks](https://github.com/cdeil/minuit-checks/tree/8275e11/patches/iminuit/dec31). Check `python -m doctest -v doc/faq.rst` and build Sphinx with `FAST=1 python -m sphinx -W --keep-going -b html doc build/html` in the documentation environment. Verify that the rendered strategy property links back to `faq.html#check-analytic-gradient`.

On macOS the FAQ passed 10 examples under both Python 3.14 and 3.11. The fresh 3.14 wheel passed 1,055 tests, with two skips for JAX and float128. All pre-commit hooks passed. Sphinx 9.0.4 built with Python 3.11, with the notebook execution step disabled. An initial build picked up a separate editable install. In a clean environment the imported package files matched the patch byte for byte, and both the new property text and the link target were verified in the rendered HTML.
