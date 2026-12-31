# iminuit and Minuit2: what differs, and what could be better

Where iminuit and Minuit2 differ, why, and what could be better in both. Nothing here is decided. The [first table](https://christophdeil.com/minuit-checks/implementations/#differences) is also on the website. Compared: iminuit `19c95f37` with Minuit2 from ROOT 6.42.00, and ROOT master at [`5a24534344`](https://github.com/root-project/root/tree/5a24534344ecfc010308504c07caa97495aa58d6/math/minuit2).

## In short

- Most differences are deliberate and sound. The grid search in `Minuit.scan` is one of them.
- Others are accidents or misunderstandings. The most useful finds: the removed global correlations, a storage setting without effect, MINOS in ROOT ignoring the strategy, and `Minuit.errors` having two meanings.
- The call counters of a minimum are easy to align with Minuit2. In a prototype, 500 of 500 fits report the same number.
- Reusing the covariance of a similar fit halves the function calls in a study with simulated data. ROOT can do this, iminuit cannot.

## Defaults and features

| Feature | iminuit | plain Minuit2 | ROOT `Minuit2Minimizer` |
|---|---|---|---|
| Tolerance | 0.1 | 0.1 | 0.01 |
| EDM goal of MIGRAD | 0.002 · tol · Up, shown as `edm_goal` | same, not stored | same, not stored |
| Strategy | 0, 1, 2 (default 1) | 0 to 3 (default 1) | 0 to 3 (default 1) |
| Retry of a failed MIGRAD | up to 4 times, strategy 2, SIMPLEX in between | no. `MnMinimize` tries SIMPLEX once | no. Algorithm `Minimize` tries SIMPLEX once |
| HESSE after MIGRAD | only if MIGRAD does it | only if MIGRAD does it | also on request (`SetValidError`) |
| Calls of the result | total since the last `reset` | calls for this minimum | calls for this minimum |
| MINOS | uses the strategy | strategy is an argument | always strategy 1, tolerance at least 0.01 |
| MINOS finds a lower minimum | flag, result unchanged | flag | minimizes again, result changes |
| Failed MINOS side | HESSE error and a flag | same | same |
| Scan | grid in all parameters | one parameter after the other | one parameter after the other |
| Contour level | joint probability, 68 % by default | Up, which is 39 % for two parameters | Up |
| Contour | closed, can be interpolated | open | open |
| Error of a fixed parameter | step size | step size | 0 |
| Covariance with fixed parameters | full size, zeros | free parameters only | full size, zeros |
| Covariance status | five booleans | −1 to 3, plus booleans | −1 to 3 |
| Global correlation | no | yes | yes |
| Covariance as start | only on the same object | yes | yes |
| Iterations | not public | yes | printed |
| Trace callback | no | yes, cannot stop the fit | by print level |
| Analytical G2 and Hessian | yes | yes | Hessian |
| SciPy minimizers, cost functions | yes | no | other minimizers, RooFit |

## Differences and their history

**D**: deliberate and sound. **O**: deliberate, outdated. **A**: accident or misunderstanding. **W**: works around Minuit2.

| | Topic | What happens | History |
|---|---|---|---|
| D | `scan` | `MnScan` scans one parameter after the other. With two correlated parameters it stops at 14.5, a grid with as many calls reaches 1.0, the minimum is 0 | A user asked in 2013 for the grid of PyMinuit ([#104](https://github.com/scikit-hep/iminuit/issues/104)). Added in 2020 in [#542](https://github.com/scikit-hep/iminuit/pull/542), after trying `MnScan`. Same name, different idea |
| A | `MnScan` in Minuit2 | Every result is valid with EDM 0, also the 14.5 above. The call limit is ignored: 83 calls with a limit of 5 | In the code since at least 2006 |
| D | `profile`, `mnprofile` | `profile` is `MnParameterScan` with a free grid. `mnprofile` has no counterpart in Minuit2 | 2012 and 2013 |
| A | Global correlation | Removed because it belongs to the internal covariance, which "is possibly misleading when parameters are limited" ([#551](https://github.com/scikit-hep/iminuit/pull/551)). It is not: limits only rescale rows and columns, and the coefficient does not change. Both ways give the same number with limits | 2020 |
| A | `MnStrategy::SetStorageLevel` | No effect. Minuit2 reads another setting with the same name, in the builder. iminuit exposes the one without effect | Both added in one commit in 2012 |
| A | MINOS in `Minuit2Minimizer` | Ignores the strategy of the user, so strategy 2 acts like 1 | The argument is not passed |
| A | `errors` | Result and step size in one. As a step size it hardly matters: 216 calls with the default, 216 and 215 with 0.001 and 10. As a result it can be off near a limit: 6.7 in an example where 1 is right and the covariance gives 0.998 | From Minuit. The step size of fixed parameters confused users in [#762](https://github.com/scikit-hep/iminuit/issues/762) |
| O | `FMin.nfcn` | A second `migrad` with 18 calls reports 234. `minos` updates it, `mncontour` does not | Until 2020 there were `ncalls` and `ncalls_total`. [#514](https://github.com/scikit-hep/iminuit/pull/514) kept only the total |
| O | Status booleans | `has_valid_parameters` is the same as `is_valid`. Minuit2 has one status number | Grown since 2012 |
| A | After changing a value | `valid` stays true and `fval` is the old one, next to the new value | Results and start values share one object |
| O | `ncall` | Limits each attempt, not the total. Default `None` or 0, depending on the method. In `mncontour` it has no effect without `experimental=True` | Added one by one |
| O | `mncontour` | Ignores `tol`. The default level is 68 %, that of `minos` is 1 σ (68.27 %). Two algorithms | 2020, 2023 |
| O | Strategy 3 | Rejected, although Minuit2 has it since 2023. In a polynomial fit with a constant of 10⁶ in the cost, the errors are right to 4·10⁻⁸ instead of 4·10⁻³ at strategy 1, for 612 instead of 376 calls | The check is from 2020 |
| D | Retries of `migrad` | See the table above | Configurable since 2020, SIMPLEX since 2024 |
| D | Full covariance, closed contours, joint contour levels | See the table above | 2020 to 2022 |
| A | Covariance diagonal | `np.diag(m.covariance)[:2]` raises `IndexError`, a bug in iminuit | Since 2022 |
| W | `hesse` resets the call counter, precision set again, level of `MnStrategy` stored twice | Internal | Can go when Minuit2 offers it |

Reproduce with [differences.py](differences.py) and [differences.cxx](differences.cxx).

## Prototypes

Numbers and open decisions are in the notes for [iminuit](../../contributions/iminuit-prepared.md) and [ROOT](../../contributions/root-queue.md).

| | What | Who sees it |
|---|---|---|
| iminuit | [Start from a given covariance](../../contributions/iminuit-prepared.md#start-covariance) | Studies with many similar fits |
| iminuit | [Global correlation](../../contributions/iminuit-prepared.md#global-correlation) | Any fit with correlated parameters |
| iminuit | [Steps of a fit](../../contributions/iminuit-prepared.md#fit-history) | Fits that are slow or fail |
| iminuit 3 | [Calls per minimum](../../contributions/iminuit-prepared.md#nfcn-per-minimum) | 4 of 245 repositories read this number |
| Minuit2 | [Storage level](../../contributions/root-queue.md#strategy-storage-level) | Rare: hundreds of parameters |
| Minuit2 | [Strategy for MINOS](../../contributions/root-queue.md#minos-user-strategy) | Rare: ROOT users with strategy 2 |

**MIGRAD trusts a start covariance completely.** This happens today whenever somebody changes the data and calls `migrad()` again on the same object. In three kinds of simulated fits the errors were then off by 2 to 6 % (median) and by up to 16 % for one fit in 20, and still called accurate. Call `hesse()` afterwards. Idea 3 for Minuit2 below would fix it.

## Ideas for iminuit 3

Usage was counted in the Python files of 245 public repositories, most of them found because they use `iminuit.cost`. This undercounts notebooks and private code.

| | Change | Benefit | Affected | Path | Size |
|---|---|---|---|---|---|
| 1 | `FMin.nfcn` per minimum | Same meaning as Minuit2, SciPy and `MError.nfcn` | 4 read it | Clean break, no warning possible | S, built |
| 2 | Separate step sizes from errors: `Minuit.steps`, and `errors` as the result only, 0 for fixed parameters | Removes the main source of confusion, right errors near limits | 165 use `errors`, most only read it | Add `steps` and warn on assignment in 2.x | M |
| 3 | A number that was not computed is NaN: failed MINOS side, errors without covariance | No wrong number without a mark | 19 read `merrors`, 3 check the sides | Warn in 2.x | S |
| 4 | Changing a parameter ends the result: `valid` is false | No mix of old and new | Few, it is a mistake today | Warn in 2.x | M |
| 5 | One covariance status with the meaning of Minuit2, and one reason why the fit stopped | One field to read | 3 to 23 per boolean | Add in 2.x, keep the booleans, drop `has_valid_parameters` | S |
| 6 | `ncall` is a total, `None` everywhere | Predictable run time | Fits with an explicit limit | Clean break | S |
| 7 | One contour algorithm that respects `tol`, reports why it stopped, and has 1 σ as default like `minos` | Consistent | 8 call `mncontour` | After the Minuit2 work on contours | M |

Can come in 2.x: strategy 3, start covariance, global correlation, iterations.

**Should not change:** names and views (`values`, `limits`, `fixed`), the grid in `scan`, retries in `migrad`, tolerance 0.1, joint contour levels, full-size covariance, closed contours, `errordef` from the cost function, method chaining, no dependency besides NumPy.

## Ideas for Minuit2

| | Change | Benefit | Compatible |
|---|---|---|---|
| 1 | Storage level of the strategy | See above | yes, built |
| 2 | Strategy for MINOS in `Minuit2Minimizer` | See above | yes, built |
| 3 | Treat a start covariance as approximate, so that HESSE checks it at strategy 1 | Right errors. Today they are "accurate" and up to 16 % off | More calls, needs a switch |
| 4 | Status, stop reason and EDM goal in the result | No printed messages, no copies of the rule in iminuit | yes, additive |
| 5 | A trace object that can stop the fit | Progress and cancel | yes, with a new virtual function |
| 6 | `MnScan` with a call limit and without a false EDM | Honest result | `Minimize()` with `Scan` would return false |
| 7 | MINOS and contours keep custom strategy settings, tolerance as an argument of `MnContours` | Settings are used where they are set | Changes numbers for those who set them |
| 8 | Use a given Hessian for the seed, not only its diagonal | Fewer iterations with strong correlations | Needs a check for positive definite matrices. Not measured |

A search for the global minimum and an N-dimensional grid do not belong into Minuit2.

## Limits from type annotations

`Annotated[float, Gt(0)]` was added in 2023 ([#839](https://github.com/scikit-hep/iminuit/pull/839)). Eight merged pull requests extended, documented or fixed it since.

- **Use:** one of the 245 repositories, `sweights`, reads such limits. A GitHub search found no public analysis script that declares them. Notebooks could not be searched.
- **What works:** everything in Python 3.11 to 3.14 without `from __future__ import annotations`. With it, an alias defined by the user is lost, such as `Positive = Annotated[float, Gt(0)]`.
- **Python 3.14 does not remove the problem by itself.** The future import still turns annotations into strings there, and it stays at least until Python 3.13 reaches its end of life in 2029.
- **Proposal:** keep the feature and call it finished. The rule is: iminuit uses what Python's `inspect.signature` returns. A prototype with `eval_str=True` finds the aliases and changes 8 lines. If one annotation cannot be evaluated, it falls back to the behavior of today. It is [annotations-eval-str](../../contributions/iminuit-prepared.md#annotations-eval-str). [annotations.py](annotations.py) tests all ways to write a limit.
